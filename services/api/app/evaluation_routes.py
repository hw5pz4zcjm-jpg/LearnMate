import csv
import io
import json
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.evaluation import SEED, TOKEN_LIMIT, Variant, execute, metrics, samples
from app.identity import CurrentUser, Database, require_role, verify_origin
from app.model_gateway import ModelGateway, ModelMode
from app.question_bank import Slug
from app.teaching_evaluation import OUTPUT_LIMIT, teaching_metrics

router = APIRouter(prefix="/api/teacher/evaluations")


class EvaluationRequest(BaseModel):
    dataset_version: Slug
    mode: Literal["A", "B", "C", "ABC"] = "ABC"
    per_label: Annotated[int, Field(ge=1, le=6)] = 1
    demo: bool = False
    sample_count: Annotated[int, Field(ge=1, le=36)] = 6


class Dataset(BaseModel):
    name: str
    task: Literal["classification", "teaching"] = "classification"
    annotation_source: Literal["synthetic", "human"] | None = None
    annotation_records: dict[str, list[dict[str, str]]] = {}
    version: str
    revision: str
    license: str
    source_url: str
    digest: str
    counts: dict[str, int]
    labels: list[str]


class RunConfig(BaseModel):
    task: Literal["classification", "teaching"] = "classification"
    model_mode: ModelMode
    model: str
    model_revision: str
    temperature: int
    output_limit: int
    seed: int
    variants: list[Variant]
    output_constraint: str = "json-object"
    per_label: int


class RunSummary(BaseModel):
    id: UUID
    version: str
    status: Literal["queued", "running", "completed", "partial", "failed"]
    created_at: datetime
    sample_count: int
    config: RunConfig
    error: str | None


class Metric(BaseModel):
    variant: Variant
    total: int
    processed: int
    valid: int
    correct: int | None
    accuracy: float | None
    reference_matches: int | None = None
    diagnosis_macro_f1: float | None = None
    score_mae: float | None = None
    action_accuracy: float | None = None


class Record(BaseModel):
    variant: Variant
    item_number: int
    text: str
    gold: str
    prediction: str | None
    prompt_sha256: str
    prompt: list[dict[str, str]]
    training_ids: list[int]
    trace: list[str]
    evidence_ids: list[str] = []
    actual_mode: ModelMode | None = None
    degraded: bool = False
    question_kind: Literal["mcq", "short_answer"] | None = None


class RunDetail(RunSummary):
    dataset: Dataset
    sample_ids: list[int]
    metrics: list[Metric]
    records: list[Record]
    short_answer_mae: None = None
    short_answer_qwk: None = None
    diagnosis_macro_f1: None = None
    action_accuracy: None = None


class Overview(BaseModel):
    datasets: list[Dataset]
    runs: list[RunSummary]
    model: str
    real_model_configured: bool


class RunCreated(BaseModel):
    id: UUID


def summary(row) -> RunSummary:
    return RunSummary(id=row["id"], version=row["version"], status=row["status"], error=row["error"],
                      created_at=row["created_at"], sample_count=len(row["sample_ids"]), config=row["settings"])


def dataset(db: Database, version: str):
    row = db.scalar(text("SELECT metadata FROM evaluation_datasets WHERE version = :version"),
                    {"version": version})
    if row is None:
        raise HTTPException(404, "Evaluation dataset not found")
    return row


def configured(settings) -> bool:
    if settings.model_mode == "API" and not settings.allow_api_evaluation:
        return False
    return ModelGateway(settings).connection() is not None


@router.get("", response_model=Overview)
def overview(db: Database, user: CurrentUser, request: Request):
    require_role(user, "teacher")
    settings = request.app.state.settings
    datasets = db.scalars(text("SELECT metadata FROM evaluation_datasets ORDER BY version")).all()
    runs = db.execute(text("""
        SELECT * FROM experiment_runs WHERE teacher_id = :teacher ORDER BY created_at DESC, id DESC LIMIT 20
    """), {"teacher": user.id}).mappings()
    return Overview(datasets=datasets, runs=[summary(row) for row in runs],
                    model=settings.model_name or "DEMO", real_model_configured=configured(settings))


@router.post("", status_code=202, response_model=RunCreated, dependencies=[Depends(verify_origin)])
def start_run(payload: EvaluationRequest, db: Database, user: CurrentUser,
              request: Request, background: BackgroundTasks):
    require_role(user, "teacher")
    settings = request.app.state.settings
    if payload.demo:
        settings = settings.model_copy(update={"model_mode": "DEMO"})
    elif not configured(settings):
        raise HTTPException(422, "A real evaluation model is not configured")
    metadata = dataset(db, payload.dataset_version)
    task = metadata.get("task", "classification")
    if task == "teaching":
        ids = list(db.scalars(text("""
            SELECT number FROM evaluation_items WHERE version = :version AND split = 'test'
            ORDER BY number LIMIT :limit
        """), {"version": payload.dataset_version, "limit": payload.sample_count}))
    else:
        ids = [row["number"] for row in samples(db, payload.dataset_version, payload.per_label)]
    if not ids:
        raise HTTPException(422, "Evaluation dataset has no test items")
    config = RunConfig(
        task=task, model_mode=settings.model_mode, model="DEMO" if payload.demo else settings.model_name,
        model_revision="" if payload.demo else settings.model_revision, temperature=0, output_limit=OUTPUT_LIMIT if task == "teaching" else TOKEN_LIMIT,
        seed=SEED, variants=list(payload.mode), per_label=payload.per_label,
        output_constraint="none" if payload.demo else "json-schema" if settings.model_mode == "LOCAL" else "json-object",
    )
    run_id = uuid4()
    try:
        db.execute(text("""
            INSERT INTO experiment_runs (id, teacher_id, version, status, settings, sample_ids)
            VALUES (:id, :teacher, :version, 'queued', CAST(:settings AS jsonb), CAST(:ids AS jsonb))
        """), {"id": run_id, "teacher": user.id, "version": payload.dataset_version,
               "settings": config.model_dump_json(), "ids": json.dumps(ids)})
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "An evaluation is already running") from exc
    background.add_task(execute, request.app.state.engine, run_id, settings)
    return RunCreated(id=run_id)


def load_run(db: Database, teacher: UUID, run_id: UUID) -> RunDetail:
    run = db.execute(text("""
        SELECT * FROM experiment_runs WHERE id = :id AND teacher_id = :teacher
    """), {"id": run_id, "teacher": teacher}).mappings().first()
    if run is None:
        raise HTTPException(404, "Evaluation run not found")
    rows = db.execute(text("""
        SELECT variant, item_number, record FROM experiment_predictions
        WHERE run_id = :id ORDER BY variant, item_number
    """), {"id": run_id}).mappings()
    records = [{"variant": row["variant"], "item_number": row["item_number"], **row["record"]} for row in rows]
    metadata = dataset(db, run["version"])
    calculated = (teaching_metrics(records, run["settings"], len(run["sample_ids"]), metadata.get("annotation_source"))
                  if run["settings"].get("task") == "teaching"
                  else metrics(records, run["settings"], len(run["sample_ids"])))
    return RunDetail(
        **summary(run).model_dump(), dataset=metadata, sample_ids=run["sample_ids"],
        metrics=calculated, records=records,
    )


@router.get("/{run_id}", response_model=RunDetail)
def evaluation(run_id: UUID, db: Database, user: CurrentUser):
    require_role(user, "teacher")
    return load_run(db, user.id, run_id)


def safe_cell(value: str) -> str:
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")) else value


@router.get("/{run_id}/export")
def export(run_id: UUID, db: Database, user: CurrentUser, format: Literal["csv", "json"] = "json"):
    require_role(user, "teacher")
    detail = load_run(db, user.id, run_id)
    headers = {"Content-Disposition": f'attachment; filename="learnmate-evaluation-{run_id}.{format}"'}
    if format == "json":
        return JSONResponse(detail.model_dump(mode="json"), headers=headers)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(("variant", "sample", "text", "prediction", "gold", "model", "dataset", "dataset_sha256",
                     "training_ids", "trace", "prompt_sha256", "source", "license", "task", "annotation_source",
                     "evidence_ids", "degraded", "actual_mode"))
    for record in detail.records:
        writer.writerow((
            record.variant, record.item_number, safe_cell(record.text), record.prediction or "", record.gold,
            safe_cell(detail.config.model), detail.version, detail.dataset.digest,
            " ".join(map(str, record.training_ids)), " ".join(record.trace), record.prompt_sha256,
            detail.dataset.source_url, detail.dataset.license, detail.config.task, detail.dataset.annotation_source,
            " ".join(record.evidence_ids), record.degraded, record.actual_mode,
        ))
    return Response(buffer.getvalue(), media_type="text/csv; charset=utf-8", headers=headers)
