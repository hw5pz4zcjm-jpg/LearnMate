"""A read-only, personal navigation view over existing learning records."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text

from app.curriculum import CURRENT_CURRICULUM
from app.identity import CurrentUser, Database, require_role
from app.learning_routes import ModuleCard, card, safe_catalog
from app.personalized_graph import Activity
from app.practice_fixtures import TEST_VERSION
from app.question_bank import Locale, Topic

router = APIRouter(prefix="/api/students/me", tags=["study home"])


class StudyAction(BaseModel):
    kind: Literal["resume_practice", "start_module", "take_quiz", "review_module", "course_complete"]
    title: str
    url: str
    module_id: str | None = None
    topic: Topic | None = None
    minutes: int | None = None
    completed_questions: int | None = None
    total_questions: int | None = None


class SavedPlanPreview(BaseModel):
    id: UUID
    action: Activity
    source: Literal["local_model", "cloud_model", "rule_fallback"]
    reason: str
    url: str
    executed: bool
    created_at: datetime


class StudyHome(BaseModel):
    version: str
    total_modules: int
    completed_modules: int
    read_modules: int
    passed_modules: int
    primary: StudyAction
    modules: list[ModuleCard]
    latest_plan: SavedPlanPreview | None = None


@router.get("/study-home", response_model=StudyHome)
def study_home(db: Database, user: CurrentUser, locale: Locale = "zh"):
    require_role(user, "student")
    catalog = safe_catalog(db, CURRENT_CURRICULUM)
    modules = [card(db, user, catalog, module, locale) for module in catalog.modules]
    active = db.execute(text("""
        SELECT id,module_id,topic,question_ids FROM learning_sessions
        WHERE user_id=:u AND question_id IS NOT NULL AND bank_version!=:test
        ORDER BY updated_at DESC,id DESC LIMIT 1
    """), {"u": user.id, "test": TEST_VERSION}).mappings().first()
    if active:
        module = next((m for m in modules if m.id == active["module_id"]), None)
        count = len(active["question_ids"] or [])
        answered = db.scalar(text("SELECT count(DISTINCT question_id) FROM attempts WHERE session_id=:s"), {"s": active["id"]})
        primary = StudyAction(kind="resume_practice", title=module.title if module else active["topic"],
            url=f"/practice/{active['id']}", module_id=active["module_id"], topic=active["topic"],
            completed_questions=min(answered, count) if count else None, total_questions=count or None)
    else:
        module = next((m for m in modules if not m.progress.complete), None)
        if module:
            state = module.progress
            kind = "review_module" if state.assessment_score is not None and not state.passed else "take_quiz" if state.reading_done else "start_module"
            primary = StudyAction(kind=kind, title=module.title, module_id=module.id, topic=module.topic,
                minutes=module.minutes, url=module.url + ("#module-checkpoint" if kind == "take_quiz" else "#lesson"))
        else:
            primary = StudyAction(kind="course_complete", title="NLP", url="/question-bank")
    latest = db.execute(text("SELECT payload FROM learning_plans WHERE user_id=:u ORDER BY created_at DESC,id DESC LIMIT 1"),
                        {"u": user.id}).mappings().first()
    preview = None
    if latest:
        saved = latest["payload"]
        run = saved["run"]
        preview = SavedPlanPreview(id=saved["id"], action=run["decision"]["action"], source=run["decision_source"],
            reason=run["decision"]["reason"][locale], executed=bool(saved.get("executed_at")), created_at=saved["created_at"],
            url=f"/practice/{saved['source_session_id']}/results#personalized-plan")
    return StudyHome(version=catalog.version, total_modules=len(modules),
        completed_modules=sum(m.progress.complete for m in modules),
        read_modules=sum(m.progress.reading_done for m in modules), passed_modules=sum(m.progress.passed for m in modules),
        primary=primary, modules=modules, latest_plan=preview)
