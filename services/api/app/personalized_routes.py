"""Explicit, private, persisted learning plans; GET routes never run inference."""

import json
from datetime import datetime, timezone
from hashlib import sha256
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

from app.ai_settings import selected_advice_gateway
from app.identity import CurrentUser, Database, require_role, verify_origin
from app.knowledge import (
    PARAMETER_VERSION,
    KnowledgeState,
    Preferences,
    backfill,
    preferences,
)
from app.model_gateway import ModelGateway, ModelMode
from app.personalized_context import learner_context, retrieve_context
from app.personalized_graph import PLAN_VERSION, Candidate, PlanRun, run_plan
from app.practice import bank_questions, check_student, get_session, session_questions
from app.practice_fixtures import TEST_VERSION
from app.question_bank import Locale

router = APIRouter(prefix="/api", tags=["personalized learning"])


class KnowledgeProfile(BaseModel):
    states: list[KnowledgeState]
    preferences: Preferences
    parameter_version: str = PARAMETER_VERSION
    calibrated: bool = False


class PlanModel(BaseModel):
    mode: ModelMode
    model: str


class PlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question_id: str
    student_reason: str = Field(default="", max_length=400)
    locale: Locale = "zh"
    retry_model: bool = False
    expected_model: PlanModel | None = None


class SavedPlan(BaseModel):
    id: UUID
    source_session_id: UUID
    question_id: str
    created_at: datetime
    run: PlanRun
    target: Candidate | None = None
    retry_requested: bool = False
    executed_at: datetime | None = None


class PlanState(BaseModel):
    next_model: PlanModel
    saved_plan: SavedPlan | None


class Execution(BaseModel):
    url: str | None
    session_id: UUID | None = None


@router.get("/students/me/knowledge", response_model=KnowledgeProfile)
def knowledge_profile(db: Database, user: CurrentUser):
    require_role(user, "student")
    rows = db.execute(text("SELECT * FROM knowledge_states WHERE user_id=:u ORDER BY skill"), {"u": user.id}).mappings()
    return KnowledgeProfile(states=[KnowledgeState.model_validate(r) for r in rows],
                            preferences=preferences(db, user.id))


@router.post("/students/me/preferences", response_model=Preferences, dependencies=[Depends(verify_origin)])
def save_preferences(payload: Preferences, db: Database, user: CurrentUser):
    check_student(db, user)
    db.execute(text("""
        INSERT INTO learner_preferences(user_id,payload) VALUES (:u,CAST(:p AS jsonb))
        ON CONFLICT(user_id) DO UPDATE SET payload=excluded.payload
    """), {"u": user.id, "p": payload.model_dump_json()})
    db.commit()
    return payload


def owned_plan(db: Database, user: CurrentUser, plan_id: UUID, *, lock: bool = False):
    require_role(user, "student")
    row = db.execute(text("SELECT * FROM learning_plans WHERE id=:id AND user_id=:u" + (" FOR UPDATE" if lock else "")),
                     {"id": plan_id, "u": user.id}).mappings().first()
    if row is None:
        raise HTTPException(404, "Learning plan not found")
    return row


@router.get("/learning-plans/{plan_id}", response_model=SavedPlan)
def read_plan(plan_id: UUID, db: Database, user: CurrentUser):
    return SavedPlan.model_validate(owned_plan(db, user, plan_id)["payload"])


def saved_plan(db: Database, user_id: UUID, session_id: UUID) -> SavedPlan | None:
    payload = db.scalar(text("""
        SELECT payload FROM learning_plans WHERE user_id=:u AND source_session_id=:s
        ORDER BY created_at DESC,id DESC LIMIT 1
    """), {"u": user_id, "s": session_id})
    return SavedPlan.model_validate(payload) if payload else None


def plan_model(gateway: ModelGateway) -> PlanModel:
    mode = gateway.settings.model_mode
    return PlanModel(mode=mode, model="" if mode == "DEMO" else gateway.settings.model_name)


@router.get("/sessions/{session_id}/learning-plan", response_model=SavedPlan | None)
def latest_plan(session_id: UUID, db: Database, user: CurrentUser, request: Request):
    require_role(user, "student")
    get_session(db, user.id, session_id, request.app.state.settings)
    return saved_plan(db, user.id, session_id)


@router.get("/sessions/{session_id}/learning-plan/state", response_model=PlanState)
def learning_plan_state(session_id: UUID, db: Database, user: CurrentUser, request: Request, response: Response):
    require_role(user, "student")
    session = get_session(db, user.id, session_id, request.app.state.settings)
    gateway = selected_advice_gateway(request, is_test=session["bank_version"] == TEST_VERSION)
    response.headers["Cache-Control"] = "no-store"
    return PlanState(next_model=plan_model(gateway), saved_plan=saved_plan(db, user.id, session_id))


@router.post("/sessions/{session_id}/learning-plan", response_model=SavedPlan, status_code=201,
             dependencies=[Depends(verify_origin)])
def generate_plan(session_id: UUID, payload: PlanRequest, db: Database, user: CurrentUser, request: Request):
    check_student(db, user)
    settings = request.app.state.settings
    source = get_session(db, user.id, session_id, settings)
    if source["question_id"] is not None:
        raise HTTPException(409, "Finish the round before generating a plan")
    gateway = selected_advice_gateway(request, is_test=source["bank_version"] == TEST_VERSION)
    if payload.expected_model is not None and payload.expected_model != plan_model(gateway):
        raise HTTPException(409, "PLAN_MODEL_CHANGED")
    backfill(db, user_id=user.id)
    db.execute(text("SELECT id FROM learning_sessions WHERE id=:s AND user_id=:u FOR UPDATE"), {"s": session_id, "u": user.id})
    original = next((q for q in session_questions(db, source) if q.id == payload.question_id), None)
    record = db.execute(text("""
        SELECT answer,result FROM attempts WHERE session_id=:s AND question_id=:q
        ORDER BY created_at DESC,id DESC LIMIT 1
    """), {"s": session_id, "q": payload.question_id}).mappings().first()
    if original is None or record is None:
        raise HTTPException(422, "Choose a saved question from this round")
    prefs = preferences(db, user.id)
    activity = list(db.scalars(text("SELECT id FROM attempts WHERE user_id=:u ORDER BY created_at,id"), {"u": user.id}))
    active = db.execute(text("SELECT id,question_id FROM learning_sessions WHERE user_id=:u AND question_id IS NOT NULL ORDER BY id"), {"u": user.id}).mappings().all()
    states = db.execute(text("SELECT * FROM knowledge_states WHERE user_id=:u ORDER BY skill"), {"u": user.id}).mappings().all()
    key = json.dumps({
        "session": str(session_id), "question": payload.question_id, "reason": payload.student_reason,
        "locale": payload.locale, "retry": payload.retry_model, "preferences": prefs.model_dump(),
        "attempts": [str(i) for i in activity], "parameters": PARAMETER_VERSION, "plan_version": PLAN_VERSION,
        "active": [[str(r["id"]), r["question_id"]] for r in active],
        "knowledge": [KnowledgeState.model_validate(r).model_dump(mode="json") for r in states],
        "model": [gateway.settings.model_mode, gateway.settings.model_name, gateway.settings.model_revision],
    }, sort_keys=True, ensure_ascii=False)
    fingerprint = sha256(key.encode()).hexdigest()
    existing = db.scalar(text("SELECT payload FROM learning_plans WHERE user_id=:u AND fingerprint=:fp"),
                         {"u": user.id, "fp": fingerprint})
    if existing:
        return SavedPlan.model_validate(existing)
    run = run_plan(
        lambda: learner_context(db, user.id, original, record["answer"], record["result"]["correct"], prefs, payload.student_reason, score=record["result"]["score"], hints=record["result"].get("hints", 0)),
        lambda context: retrieve_context(db, user.id, original, context, payload.locale,
                                         answer_review_url=f"/practice/{session_id}/results#review-{original.id}"), gateway,
    )
    target = next((c for c in run.retrieval.candidates if c.id == run.decision.candidate_id), None)
    plan = SavedPlan(id=uuid4(), source_session_id=session_id, question_id=payload.question_id,
                     created_at=datetime.now(timezone.utc), run=run, target=target, retry_requested=payload.retry_model)
    db.execute(text("""
        INSERT INTO learning_plans(id,user_id,source_session_id,question_id,fingerprint,payload)
        VALUES (:id,:u,:s,:q,:fp,CAST(:p AS jsonb))
    """), {"id": plan.id, "u": user.id, "s": session_id, "q": payload.question_id, "fp": fingerprint, "p": plan.model_dump_json()})
    db.commit()
    return plan


@router.post("/learning-plans/{plan_id}/execute", response_model=Execution, dependencies=[Depends(verify_origin)])
def execute_plan(plan_id: UUID, db: Database, user: CurrentUser, request: Request):
    # Same learner lock as submissions and all other question allocations.
    check_student(db, user)
    row = owned_plan(db, user, plan_id, lock=True)
    plan = SavedPlan.model_validate(row["payload"])
    existing = db.execute(text("SELECT id,question_id FROM learning_sessions WHERE user_id=:u AND learning_plan_id=:p"),
                          {"u": user.id, "p": plan_id}).mappings().first()
    if existing:
        suffix = "" if existing["question_id"] else "/results"
        return Execution(url=f"/practice/{existing['id']}{suffix}", session_id=existing["id"])
    if plan.target is None:
        url = (plan.run.retrieval.foundation_url or plan.run.retrieval.lesson_url) if plan.run.decision.action == "foundation" else (plan.run.retrieval.lesson_url or plan.run.retrieval.answer_review_url)
        if plan.run.decision.action == "clarify":
            url = None
        plan.executed_at = plan.executed_at or datetime.now(timezone.utc)
        db.execute(text("UPDATE learning_plans SET payload=CAST(:p AS jsonb) WHERE id=:id"),
                   {"p": plan.model_dump_json(), "id": plan_id})
        db.commit()
        return Execution(url=url)
    target = plan.target
    question = next((q for q in bank_questions(db, target.version, target.topic, target.kind) if q.id == target.id), None)
    if question is None:
        raise HTTPException(409, "The planned question is unavailable; generate a new plan")
    from app.open_bank import stem_key
    done = db.execute(text("""
        SELECT a.question_id,a.result->'question_prompt'->>'en' AS prompt
        FROM attempts a JOIN learning_sessions s ON s.id=a.session_id WHERE s.user_id=:u
    """), {"u": user.id}).mappings()
    if any(r["question_id"] == target.id or r["prompt"] and stem_key(r["prompt"]) == stem_key(question.prompt.en) for r in done):
        raise HTTPException(409, "This candidate has already been answered; generate a new plan")
    active = db.scalar(text("SELECT id FROM learning_sessions WHERE user_id=:u AND question_id=:q LIMIT 1"),
                       {"u": user.id, "q": target.id})
    if active:
        raise HTTPException(409, "This candidate is already active; continue it or generate a new plan")
    source = get_session(db, user.id, plan.source_session_id, request.app.state.settings)
    child = uuid4()
    db.execute(text("""
        INSERT INTO learning_sessions
          (id,user_id,topic,bank_version,locale,question_id,kind,question_ids,source_session_id,
           module_id,curriculum_version,learning_plan_id)
        VALUES (:id,:u,:topic,:v,:locale,:q,:kind,CAST(:ids AS jsonb),:source,:module,:curriculum,:plan)
    """), {"id": child, "u": user.id, "topic": target.topic, "v": target.version, "locale": source["locale"],
           "q": target.id, "kind": target.kind, "ids": json.dumps([target.id]), "source": source["id"],
           "module": source["module_id"], "curriculum": source["curriculum_version"], "plan": plan_id})
    plan.executed_at = datetime.now(timezone.utc)
    db.execute(text("UPDATE learning_plans SET payload=CAST(:p AS jsonb) WHERE id=:id"),
               {"p": plan.model_dump_json(), "id": plan_id})
    db.commit()
    return Execution(url=f"/practice/{child}", session_id=child)
