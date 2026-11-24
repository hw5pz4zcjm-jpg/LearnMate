"""Module learning APIs distinguish self-reported reading from complete quizzes."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import text

from app.curriculum import (
    CURRENT_CURRICULUM,
    Curriculum,
    LearningModule,
    bank_for,
    get_module,
    module_lesson,
    module_url,
    registered_catalog,
)
from app.identity import CurrentUser, Database, require_role, verify_origin
from app.question_bank import Locale, Slug, Topic

router = APIRouter(prefix="/api")


class ModuleProgress(BaseModel):
    reading_done: bool = False
    read_at: datetime | None = None
    assessment_score: float | None = None
    assessment_correct: int = 0
    assessment_total: int = 0
    passed: bool = False
    complete: bool = False
    active_session_id: UUID | None = None


class ModuleLink(BaseModel):
    id: str
    topic: str
    title: str
    url: str


class ModuleCard(ModuleLink):
    version: str
    summary: str
    order: int
    minutes: int
    counts: dict[str, int]
    prerequisites: list[ModuleLink]
    progress: ModuleProgress | None


class ModuleList(BaseModel):
    version: str
    pass_score: int
    modules: list[ModuleCard]


class LessonSource(BaseModel):
    id: str
    note: str
    markdown: str
    source_url: str
    line_start: int
    line_end: int
    locale: Locale


class ModuleDetail(ModuleCard):
    objectives: list[str]
    markdown: str
    sources: list[LessonSource]
    next_module: ModuleLink | None = None


class ReadModule(BaseModel):
    curriculum_version: Slug


def safe_catalog(db: Database, version: str) -> Curriculum:
    try:
        return registered_catalog(db, version)
    except FileNotFoundError as exc:
        raise HTTPException(404, "Curriculum version not found") from exc
    except ValueError as exc:
        raise HTTPException(503, "Course content verification failed") from exc


def progress_for(db: Database, user_id: UUID, catalog: Curriculum, module: LearningModule) -> ModuleProgress:
    params = {"user": user_id, "version": catalog.version, "module": module.id}
    read_at = db.scalar(text("""
        SELECT read_at FROM module_readings
        WHERE user_id = :user AND curriculum_version = :version AND module_id = :module
    """), params)
    active = db.scalar(text("""
        SELECT id FROM learning_sessions
        WHERE user_id = :user AND curriculum_version = :version AND module_id = :module
          AND question_id IS NOT NULL AND source_session_id IS NULL AND kind = 'mcq'
        ORDER BY updated_at DESC LIMIT 1
    """), params)
    # A focused retry is valuable practice, but is not a complete module assessment.
    completed = db.execute(text("""
        SELECT id, question_ids FROM learning_sessions
        WHERE user_id = :user AND curriculum_version = :version AND module_id = :module
          AND question_id IS NULL AND source_session_id IS NULL AND kind = 'mcq'
        ORDER BY updated_at DESC, id DESC
    """), params).mappings().all()
    expected = {q.id for q in bank_for(catalog).questions if q.id in module.question_ids and q.kind == "mcq"}
    full = next((s for s in completed if set(s["question_ids"] or []) == expected), None)
    score, correct, total = None, 0, 0
    if full:
        records = db.execute(text("""
            SELECT DISTINCT ON (question_id) question_id, result
            FROM attempts WHERE session_id = :id
            ORDER BY question_id, created_at DESC, id DESC
        """), {"id": full["id"]}).mappings().all()
        if {r["question_id"] for r in records} == expected:
            total = len(records)
            correct = sum(bool(r["result"]["correct"]) for r in records)
            score = round(sum(r["result"]["score"] for r in records) / total, 1)
    passed = score is not None and score >= catalog.pass_score
    return ModuleProgress(
        reading_done=read_at is not None, read_at=read_at, active_session_id=active,
        assessment_score=score, assessment_correct=correct, assessment_total=total,
        passed=passed, complete=read_at is not None and passed,
    )


def link(module: LearningModule, catalog: Curriculum, locale: Locale) -> ModuleLink:
    return ModuleLink(id=module.id, topic=module.topic, title=getattr(module.title, locale),
                      url=module_url(module, catalog.version))


def recommended_module(db: Database, user_id: UUID, catalog: Curriculum, locale: Locale) -> ModuleLink | None:
    module = next((m for m in catalog.modules if not progress_for(db, user_id, catalog, m).complete), None)
    return link(module, catalog, locale) if module else None


def card(db: Database, user: CurrentUser, catalog: Curriculum, module: LearningModule, locale: Locale) -> ModuleCard:
    questions = [q for q in bank_for(catalog).questions if q.id in module.question_ids]
    by_id = {m.id: m for m in catalog.modules}
    return ModuleCard(
        **link(module, catalog, locale).model_dump(), version=catalog.version,
        summary=getattr(module.summary, locale), order=module.order, minutes=module.minutes,
        counts={k: sum(q.kind == k for q in questions) for k in ("mcq", "short_answer")},
        prerequisites=[link(by_id[p], catalog, locale) for p in module.prerequisites],
        progress=progress_for(db, user.id, catalog, module) if user.role == "student" else None,
    )


@router.get("/topics/{topic}/modules", response_model=ModuleList)
def topic_modules(topic: Topic, db: Database, user: CurrentUser, locale: Locale = "zh",
                  curriculum_version: Slug = CURRENT_CURRICULUM):
    catalog = safe_catalog(db, curriculum_version)
    return ModuleList(version=catalog.version, pass_score=catalog.pass_score,
                      modules=[card(db, user, catalog, m, locale) for m in catalog.modules if m.topic == topic])


@router.get("/learning/modules/{module_id}", response_model=ModuleDetail)
def read_lesson(module_id: Slug, db: Database, user: CurrentUser, locale: Locale = "zh",
                curriculum_version: Slug = CURRENT_CURRICULUM):
    catalog = safe_catalog(db, curriculum_version)
    try:
        module = get_module(module_id, catalog.version)
        lesson = module_lesson(module_id, locale, catalog.version)
    except ValueError as exc:
        raise HTTPException(404, "Learning module not found") from exc
    return ModuleDetail(
        **card(db, user, catalog, module, locale).model_dump(),
        objectives=lesson["objectives"], markdown=lesson["markdown"], sources=lesson["sources"],
        next_module=recommended_module(db, user.id, catalog, locale) if user.role == "student" else None,
    )


@router.post("/learning/modules/{module_id}/read", response_model=ModuleProgress,
             dependencies=[Depends(verify_origin)])
def mark_read(module_id: Slug, payload: ReadModule, db: Database, user: CurrentUser, request: Request):
    require_role(user, "student")
    catalog = safe_catalog(db, payload.curriculum_version)
    try:
        module = get_module(module_id, catalog.version)
    except ValueError as exc:
        raise HTTPException(404, "Learning module not found") from exc
    db.execute(text("""
        INSERT INTO module_readings (user_id, curriculum_version, module_id)
        VALUES (:user, :version, :module) ON CONFLICT DO NOTHING
    """), {"user": user.id, "version": catalog.version, "module": module.id})
    db.commit()
    return progress_for(db, user.id, catalog, module)
