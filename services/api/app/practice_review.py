"""Reports use saved answers; recommendations open bounded in-app practice."""

import json
from datetime import datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.curriculum import catalog_for_bank, get_module, load_catalog, module_url
from app.identity import CurrentUser, Database, require_role, verify_origin
from app.learning_routes import ModuleLink, recommended_module
from app.practice import (
    AttemptResult,
    PracticeSession,
    check_student,
    get_session,
    practice_source,
    question_evidence,
    session_questions,
    view_session,
)
from app.practice_fixtures import TEST_VERSION
from app.question_bank import Locale, LocalizedText

router = APIRouter(prefix="/api/sessions")


class SavedAnswerText(BaseModel):
    en: str = Field(max_length=2000)
    zh: str = Field(max_length=2000)


class PracticeReviewItem(BaseModel):
    question_id: str
    prompt: LocalizedText
    kind: str
    answer: SavedAnswerText
    correct_answer: LocalizedText | None
    result: AttemptResult
    learning_url: str | None = None


class ConceptSummary(BaseModel):
    concept_id: str
    label: LocalizedText
    total: int
    correct: int
    average_score: float


class SessionReview(BaseModel):
    id: UUID
    topic: str
    kind: str | None
    source: str
    is_test: bool
    total: int
    completed: int
    correct: int
    average_score: float
    accuracy: float
    hints: int
    finished_at: datetime
    concepts: list[ConceptSummary]
    items: list[PracticeReviewItem]
    review_question_ids: list[str]
    module_id: str | None = None
    curriculum_version: str | None = None
    module_title: LocalizedText | None = None
    learning_url: str | None = None
    next_module: ModuleLink | None = None


class RetryPractice(BaseModel):
    locale: Locale | None = None


CONCEPT_LABELS = {
    "subwords": LocalizedText(zh="词元、子词与词表", en="Tokens, subwords and vocabulary"),
    "sentence-pairs": LocalizedText(zh="句对输入与分类目标", en="Sentence pairs and classification targets"),
    "metrics": LocalizedText(zh="验证集与分类评估", en="Validation and classification metrics"),
}


def build_review(db: Database, row, locale: Locale = "zh") -> SessionReview:
    if row["question_id"] is not None:
        raise HTTPException(409, "Complete the practice round before viewing its report")
    questions = {q.id: q for q in session_questions(db, row)}
    records = db.execute(text("""
        SELECT DISTINCT ON (question_id) question_id, answer, result, created_at
        FROM attempts WHERE session_id = :id
        ORDER BY question_id, created_at DESC, id DESC
    """), {"id": row["id"]}).mappings().all()
    records = sorted(records, key=lambda r: (r["created_at"], r["question_id"]))
    items, grouped = [], {}
    catalog = load_catalog(row["curriculum_version"]) if row["module_id"] else None
    if catalog is None:
        catalog = catalog_for_bank(row["bank_version"])
    linked = {qid: module_url(m, catalog.version) + "#lesson" for m in catalog.modules for qid in m.question_ids} if catalog else {}
    for record in records:
        question = questions.get(record["question_id"])
        if question is None:
            continue
        result = AttemptResult.model_validate(record["result"])
        result.evidence = question_evidence(db, question, locale)
        result.explanation = question.explanation or result.explanation
        result.selected_explanation = question.option_explanations.get(record["answer"]) or result.selected_explanation
        correct_answer = next((o.text for o in question.options if o.id == result.correct_option), None)
        items.append(PracticeReviewItem(
            question_id=question.id, prompt=result.question_prompt or question.prompt, kind=question.kind,
            answer=SavedAnswerText.model_validate(result.submitted_option.model_dump()) if result.submitted_option
            else SavedAnswerText(en=record["answer"], zh=record["answer"]),
            correct_answer=correct_answer, result=result, learning_url=linked.get(question.id),
        ))
        concept = grouped.setdefault(question.concept_id, {
            "concept_id": question.concept_id,
            "label": CONCEPT_LABELS.get(question.concept_id, question.prompt),
            "total": 0, "correct": 0, "scores": [],
        })
        concept["total"] += 1
        concept["correct"] += int(result.correct)
        concept["scores"].append(result.score)
    if not items or len(items) != len(questions):
        raise HTTPException(409, "The saved round is not complete")
    concepts = [ConceptSummary(
        **{k: v for k, v in group.items() if k != "scores"},
        average_score=round(sum(group["scores"]) / group["total"], 1),
    ) for group in grouped.values()]
    correct = sum(item.result.correct for item in items)
    return SessionReview(
        id=row["id"], topic=row["topic"], kind=row["kind"], source=practice_source(row["bank_version"]), is_test=row["bank_version"] == TEST_VERSION,
        total=len(questions), completed=len(items), correct=correct,
        average_score=round(sum(item.result.score for item in items) / len(items), 1),
        accuracy=round(100 * correct / len(items), 1), hints=sum(item.result.hints for item in items),
        finished_at=max(r["created_at"] for r in records),
        concepts=concepts, items=items,
        review_question_ids=[item.question_id for item in items if not item.result.correct],
        module_id=row["module_id"], curriculum_version=row["curriculum_version"],
        module_title=get_module(row["module_id"], row["curriculum_version"]).title if row["module_id"] else None,
        learning_url=module_url(get_module(row["module_id"], row["curriculum_version"]), row["curriculum_version"]) if row["module_id"] else None,
        next_module=recommended_module(db, row["user_id"], catalog, locale) if row["module_id"] else None,
    )


@router.get("/{session_id}/summary", response_model=SessionReview)
def session_review(session_id: UUID, db: Database, user: CurrentUser, request: Request, locale: Locale = "zh"):
    require_role(user, "student")
    row = get_session(db, user.id, session_id, request.app.state.settings)
    return build_review(db, row, locale)


@router.post("/{session_id}/retry", response_model=PracticeSession, status_code=201,
             dependencies=[Depends(verify_origin)])
def retry_practice(session_id: UUID, db: Database, user: CurrentUser, request: Request,
                   payload: RetryPractice | None = None):
    check_student(db, user)
    settings = request.app.state.settings
    source = get_session(db, user.id, session_id, settings)
    report = build_review(db, source)
    locale = payload.locale if payload and payload.locale else source["locale"]
    row = db.execute(text("""
        SELECT * FROM learning_sessions
        WHERE source_session_id = :source AND user_id = :user AND question_id IS NOT NULL
        ORDER BY updated_at DESC LIMIT 1
    """), {"source": session_id, "user": user.id}).mappings().first()
    if row is None:
        ids = report.review_question_ids or [item.question_id for item in report.items]
        row = db.execute(text("""
            INSERT INTO learning_sessions
                (id, user_id, topic, bank_version, locale, question_id, kind, question_ids, source_session_id, module_id, curriculum_version)
            VALUES (:id, :user, :topic, :version, :locale, :question, :kind, CAST(:ids AS jsonb), :source, :module, :curriculum)
            RETURNING *
        """), {"id": uuid4(), "user": user.id, "topic": source["topic"], "version": source["bank_version"],
               "locale": locale, "question": ids[0], "kind": source["kind"],
               "ids": json.dumps(ids), "source": session_id, "module": source["module_id"], "curriculum": source["curriculum_version"]}).mappings().one()
    result = view_session(db, row, session_questions(db, row), settings, locale)
    db.commit()
    return result
