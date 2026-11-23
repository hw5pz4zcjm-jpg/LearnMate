import json
from collections import defaultdict
from datetime import date
from hashlib import sha256
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import (
    BaseModel,
    Field,
    HttpUrl,
    StringConstraints,
    ValidationError,
    model_validator,
)
from sqlalchemy import text

from app.course import ROOT, exact_evidence
from app.identity import CurrentUser, Database, require_role, verify_origin
from app.question_bank import (
    Bank,
    PracticeQuestion,
    Question,
    Review,
    Slug,
    import_bank,
    reviewer_key,
)

DRAFT_PATH = ROOT / "datasets/question-bank.draft.json"
Digest = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
EvidenceId = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{24}$")]
Decision = Literal["approved", "needs_changes"]
router = APIRouter(prefix="/api/teacher/question-review")


class DraftQuestion(PracticeQuestion):
    evidence_id: EvidenceId
    citation_url: HttpUrl

    def content_digest(self) -> str:
        value = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return sha256(value.encode()).hexdigest()


class DraftBank(BaseModel):
    version: Slug
    questions: list[DraftQuestion] = Field(min_length=1, max_length=250)

    @model_validator(mode="after")
    def unique_question_ids(self):
        if len({question.id for question in self.questions}) != len(self.questions):
            raise ValueError("Duplicate draft question ID")
        return self


class RecordReview(BaseModel):
    version: Slug
    digest: Digest
    reviewer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    decision: Decision
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""


class ReviewRecord(BaseModel):
    reviewer: str
    decision: Decision
    note: str
    reviewed_on: date


class ReviewItem(DraftQuestion):
    digest: Digest
    reviews: list[ReviewRecord]
    status: Literal["pending", "ready", "needs_changes"]


class ReviewWorkspace(BaseModel):
    version: str
    items: list[ReviewItem]
    total: int
    approved: int
    double_checked: int
    can_publish: bool
    published_count: int | None


class PublishRequest(BaseModel):
    version: Slug


class PublishResult(BaseModel):
    version: str
    published_count: int


def load_draft() -> DraftBank:
    try:
        return DraftBank.model_validate_json(DRAFT_PATH.read_bytes())
    except (OSError, ValidationError) as exc:
        raise HTTPException(503, "Draft bank is missing or invalid") from exc


def publication_count(db: Database, version: str) -> int | None:
    return db.scalar(text("""
        SELECT (
            SELECT count(*) FROM questions WHERE version = b.version
        ) FROM question_banks b WHERE b.version = :version
    """), {"version": version})


def workspace(db: Database, draft: DraftBank) -> ReviewWorkspace:
    records = defaultdict(list)
    rows = db.execute(text("""
        SELECT question_id, digest, reviewer, decision, note, reviewed_on
        FROM question_reviews WHERE version = :version ORDER BY reviewer_key
    """), {"version": draft.version}).mappings()
    for row in rows:
        records[(row["question_id"], row["digest"])].append(ReviewRecord.model_validate(row))

    checked = 0
    items = []
    for question in draft.questions:
        digest = question.content_digest()
        reviews = records[(question.id, digest)]
        status = "pending"
        if any(record.decision == "needs_changes" for record in reviews):
            status = "needs_changes"
        elif reviews:
            status = "ready"
            checked += len(reviews) >= 2
        items.append(ReviewItem(**question.model_dump(), digest=digest, reviews=reviews, status=status))

    approved = sum(item.status == "ready" for item in items)
    published = publication_count(db, draft.version)
    return ReviewWorkspace(
        version=draft.version, items=items, total=len(items), approved=approved, double_checked=checked,
        can_publish=published is None and approved == len(items) and approved >= 30 and checked > 0,
        published_count=published,
    )


@router.get("", response_model=ReviewWorkspace)
def get_workspace(db: Database, user: CurrentUser):
    require_role(user, "teacher")
    return workspace(db, load_draft())


@router.put("/{question_id}", response_model=ReviewWorkspace, dependencies=[Depends(verify_origin)])
def record_review(question_id: Slug, payload: RecordReview, db: Database, user: CurrentUser):
    require_role(user, "teacher")
    db.execute(text("LOCK TABLE question_reviews IN SHARE ROW EXCLUSIVE MODE"))
    draft = load_draft()
    question = next((item for item in draft.questions if item.id == question_id), None)
    if payload.version != draft.version or question is None or question.content_digest() != payload.digest:
        raise HTTPException(409, "draft_changed")
    if publication_count(db, draft.version) is not None:
        raise HTTPException(409, "already_published")
    key = reviewer_key(payload.reviewer)
    if not key or len(key) > 240 or not any(character.isalnum() for character in key):
        raise HTTPException(422, "invalid_reviewer")
    db.execute(text("""
        INSERT INTO question_reviews (version, question_id, digest, reviewer_key, reviewer, decision, note, reviewed_on)
        VALUES (:version, :question, :digest, :key, :reviewer, :decision, :note,
                (now() AT TIME ZONE 'Asia/Shanghai')::date)
        ON CONFLICT (version, question_id, digest, reviewer_key)
        DO UPDATE SET reviewer = excluded.reviewer, decision = excluded.decision, note = excluded.note,
                      reviewed_on = excluded.reviewed_on
    """), {"version": draft.version, "question": question.id, "digest": payload.digest, "key": key,
           "reviewer": payload.reviewer, "decision": payload.decision, "note": payload.note})
    result = workspace(db, draft)
    db.commit()
    return result


@router.post("/publish", response_model=PublishResult, dependencies=[Depends(verify_origin)])
def publish(payload: PublishRequest, db: Database, user: CurrentUser):
    require_role(user, "teacher")
    db.execute(text("LOCK TABLE question_reviews IN SHARE ROW EXCLUSIVE MODE"))
    draft = load_draft()
    if payload.version != draft.version:
        raise HTTPException(409, "draft_changed")
    state = workspace(db, draft)
    if state.published_count is not None:
        return PublishResult(version=draft.version, published_count=state.published_count)
    if not state.can_publish:
        raise HTTPException(409, "review_incomplete")

    questions = []
    try:
        for question, item in zip(draft.questions, state.items, strict=True):
            evidence = exact_evidence(db, question.evidence_id)
            if evidence is None or evidence.source_url != str(question.citation_url):
                raise ValueError("The reviewed source must match the stored course citation")
            decisions = [Review(reviewer=record.reviewer, decision="approved", reviewed_on=record.reviewed_on.isoformat())
                         for record in item.reviews]
            questions.append(Question(**question.model_dump(exclude={"citation_url"}), reviews=decisions))
        bank = Bank(version=draft.version, questions=questions)
        import_bank(db, bank)
    except ValueError as exc:
        raise HTTPException(409, "publication_conflict") from exc
    db.commit()
    return PublishResult(version=draft.version, published_count=len(questions))
