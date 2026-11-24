from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy import text

from app.course import TOPICS, Evidence, retrieve
from app.identity import CurrentUser, Database, require_role, verify_origin
from app.question_bank import Locale, Question, StudentQuestion, Topic, student_question
from app.uploads import TextUpload, add_text_source, read_upload

router = APIRouter(prefix="/api")


class TopicStatus(BaseModel):
    id: str
    evidence_count: int


class MaterialSummary(BaseModel):
    id: str
    title: str
    topic: str
    locale: str
    source_url: str
    revision: str
    license: str
    evidence_count: int


class TeacherQuestion(BaseModel):
    id: str
    version: str
    title: str
    kind: Literal["mcq", "short_answer"]
    difficulty: Literal["foundation", "standard", "advanced"]
    evidence_id: str
    source_url: str


@router.get("/topics", response_model=list[TopicStatus])
def topics(db: Database, _user: CurrentUser):
    counts = dict(db.execute(text("""
        SELECT m.topic, count(c.id) FROM materials m JOIN chunks c ON c.material_id = m.id
        GROUP BY m.topic
    """)).all())
    return [TopicStatus(id=topic, evidence_count=counts.get(topic, 0)) for topic in TOPICS]


@router.get("/topics/{topic}/evidence", response_model=list[Evidence])
def evidence(
    db: Database, _user: CurrentUser, topic: Topic,
    q: Annotated[str, Query(min_length=1, max_length=240)], locale: Locale = "zh",
):
    return retrieve(db, topic, locale, q)


@router.get("/teacher/materials", response_model=list[MaterialSummary])
def materials(db: Database, user: CurrentUser):
    require_role(user, "teacher")
    rows = db.execute(text("""
        SELECT m.*, count(c.id) AS evidence_count
        FROM materials m LEFT JOIN chunks c ON c.material_id = m.id
        GROUP BY m.id ORDER BY m.topic, m.locale, m.id
    """)).mappings()
    return [MaterialSummary.model_validate(row) for row in rows]


@router.get("/teacher/questions", response_model=list[TeacherQuestion])
def questions(
    db: Database, user: CurrentUser, locale: Locale = "zh",
    offset: Annotated[int, Query(ge=0)] = 0, limit: Annotated[int, Query(ge=1, le=100)] = 50,
):
    require_role(user, "teacher")
    rows = db.execute(text("""
        SELECT q.version, q.id, q.evidence_id, q.payload,
               CASE WHEN m.raw_content IS NULL THEN m.source_url || '#L' || c.line_start || '-L' || c.line_end
                    ELSE m.source_url || '?start=' || c.line_start || '&end=' || c.line_end END AS source_url
        FROM questions q
        JOIN question_banks b ON b.version = q.version
        JOIN chunks c ON q.evidence_id = c.id JOIN materials m ON c.material_id = m.id
        ORDER BY b.publication_order DESC, q.id LIMIT :limit OFFSET :offset
    """), {"limit": limit, "offset": offset}).mappings()
    return [
        TeacherQuestion(
            id=row["id"], version=row["version"], evidence_id=row["evidence_id"],
            title=row["payload"]["prompt"][locale], kind=row["payload"]["kind"],
            difficulty=row["payload"]["difficulty"], source_url=row["source_url"],
        )
        for row in rows
    ]


@router.get("/topics/{topic}/questions", response_model=list[StudentQuestion])
def student_questions(
    db: Database, user: CurrentUser, topic: Topic, locale: Locale = "zh",
    limit: Annotated[int, Query(ge=1, le=30)] = 10,
):
    require_role(user, "student")
    rows = db.execute(text("""
        SELECT q.version, q.payload FROM questions q
        WHERE q.topic = :topic AND q.version = (
            SELECT version FROM question_banks ORDER BY publication_order DESC LIMIT 1
        )
        ORDER BY q.id LIMIT :limit
    """), {"topic": topic, "limit": limit}).mappings()
    return [student_question(Question.model_validate(row["payload"]), row["version"], locale) for row in rows]


class ImportStatus(BaseModel):
    material_id: str
    status: Literal["indexed"] = "indexed"
    evidence_count: int


def teacher_required(user: CurrentUser):
    require_role(user, "teacher")


@router.post(
    "/teacher/materials",
    status_code=201,
    response_model=ImportStatus,
    dependencies=[Depends(teacher_required), Depends(verify_origin)],
    openapi_extra={"requestBody": {"required": True, "content": {
        "application/json": {"schema": TextUpload.model_json_schema()}
    }}},
)
def upload_material(db: Database, upload: Annotated[TextUpload, Depends(read_upload)]):
    material_id, count = add_text_source(db, upload)
    return ImportStatus(material_id=material_id, evidence_count=count)


@router.get("/materials/{material_id}/source", response_class=PlainTextResponse)
def uploaded_source(
    material_id: str, db: Database, _user: CurrentUser,
    start: Annotated[int, Query(ge=1)] = 1, end: Annotated[int | None, Query(ge=1)] = None,
):
    source = db.scalar(text("SELECT raw_content FROM materials WHERE id = :id"), {"id": material_id})
    if source is None:
        raise HTTPException(404, "Source not found")
    lines = source.splitlines()
    last = end if end is not None else len(lines)
    if last < start or last > len(lines):
        raise HTTPException(404, "Source lines not found")
    return PlainTextResponse("\n".join(lines[start - 1:last]), headers={"X-Content-Type-Options": "nosniff"})


class PassagePage(BaseModel):
    total: int
    items: list[Evidence]


@router.get("/topics/{topic}/materials", response_model=list[MaterialSummary])
def course_materials(db: Database, _user: CurrentUser, topic: Topic, locale: Locale = "zh"):
    rows = db.execute(text("""
        SELECT m.*, count(c.id) AS evidence_count
        FROM materials m JOIN chunks c ON c.material_id = m.id
        WHERE m.topic = :topic AND m.locale = :locale
        GROUP BY m.id ORDER BY m.source_path, m.id
    """), {"topic": topic, "locale": locale}).mappings()
    return [MaterialSummary.model_validate(row) for row in rows]


@router.get("/topics/{topic}/materials/{material_id}/passages", response_model=PassagePage)
def course_passages(
    material_id: str, db: Database, _user: CurrentUser, topic: Topic, locale: Locale = "zh",
    offset: Annotated[int, Query(ge=0)] = 0, limit: Annotated[int, Query(ge=1, le=20)] = 6,
):
    params = {"id": material_id, "topic": topic, "locale": locale, "offset": offset, "limit": limit}
    material = db.scalar(text("""
        SELECT id FROM materials WHERE id = :id AND topic = :topic AND locale = :locale
    """), params)
    if material is None:
        raise HTTPException(404, "Course material not found")
    total = db.scalar(text("SELECT count(*) FROM chunks WHERE material_id = :id"), params)
    rows = db.execute(text("""
        SELECT c.id, m.title, c.heading, c.body, c.line_start, c.line_end, m.locale,
               CASE WHEN m.raw_content IS NULL THEN m.source_url || '#L' || c.line_start || '-L' || c.line_end
                    ELSE m.source_url || '?start=' || c.line_start || '&end=' || c.line_end END AS source_url
        FROM chunks c JOIN materials m ON c.material_id = m.id
        WHERE c.material_id = :id
        ORDER BY c.line_start, c.line_end, c.id LIMIT :limit OFFSET :offset
    """), params).mappings()
    return PassagePage(total=total, items=[Evidence.model_validate(row) for row in rows])
