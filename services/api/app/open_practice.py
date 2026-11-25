from collections import Counter

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.identity import CurrentUser, Database
from app.open_bank import OPEN_VERSION, stored_open_bank
from app.question_bank import Topic

router = APIRouter(prefix="/api", tags=["open knowledge practice"])


class OpenSkill(BaseModel):
    id: str
    title: str
    topic: Topic
    count: int


class OpenDirectory(BaseModel):
    version: str
    total: int
    language: str = "en"
    review_status: str = "independent_local_review_pending"
    skills: list[OpenSkill]


@router.get("/open-bank", response_model=OpenDirectory)
def directory(db: Database, user: CurrentUser):
    try:
        bank = stored_open_bank(db, OPEN_VERSION)
    except ValueError as exc:
        raise HTTPException(503, "Open question bank is unavailable") from exc
    counts = Counter(q.skill for q in bank.questions)
    examples = {q.skill: q for q in bank.questions}
    return OpenDirectory(version=bank.version, total=len(bank.questions), skills=[
        OpenSkill(id=skill, title=examples[skill].skill_title, topic=examples[skill].topic, count=count)
        for skill, count in sorted(counts.items())
    ])
