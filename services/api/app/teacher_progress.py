from datetime import datetime
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text

from app.identity import CurrentUser, Database, require_role
from app.question_bank import Topic

router = APIRouter(prefix="/api/teacher")


class StudentSummary(BaseModel):
    handle: str
    attempts: int
    average_score: float | None
    last_activity: datetime | None


class TopicSummary(BaseModel):
    topic: Topic
    kind: Literal["mcq", "short_answer"] | None
    is_test: bool
    attempts: int
    average_score: float


class LearningOverview(BaseModel):
    students: list[StudentSummary]
    topics: list[TopicSummary]


@router.get("/learning-overview", response_model=LearningOverview)
def learning_overview(db: Database, user: CurrentUser):
    require_role(user, "teacher")
    students = db.execute(text("""
        SELECT u.handle, count(a.id) AS attempts,
               avg((a.result->>'score')::float) AS average_score, max(a.created_at) AS last_activity
        FROM users u LEFT JOIN attempts a ON a.user_id = u.id
        WHERE u.role = 'student' GROUP BY u.id ORDER BY u.handle
    """)).mappings()
    topics = db.execute(text("""
        SELECT s.topic, s.kind, (a.result->>'is_test')::boolean AS is_test,
               count(a.id) AS attempts, avg((a.result->>'score')::float) AS average_score
        FROM attempts a JOIN learning_sessions s ON s.id = a.session_id
        GROUP BY s.topic, s.kind, (a.result->>'is_test')::boolean
        ORDER BY s.topic, s.kind NULLS LAST, is_test
    """)).mappings()
    return LearningOverview(students=[StudentSummary.model_validate(row) for row in students],
                            topics=[TopicSummary.model_validate(row) for row in topics])
