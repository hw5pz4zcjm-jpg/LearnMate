from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, StringConstraints
from sqlalchemy import text

from app.config import Settings
from app.course import Evidence, exact_evidence, retrieve
from app.identity import CurrentUser, Database, require_role, verify_origin
from app.model_gateway import ModelGateway, ModelMode
from app.practice_fixtures import FIXTURES, TEST_VERSION, TestQuestion
from app.practice_graph import Action, Verdict, practice_graph
from app.question_bank import (
    Locale,
    LocalizedText,
    PracticeQuestion,
    Question,
    Slug,
    StudentQuestion,
    Topic,
    student_question,
)

router = APIRouter(prefix="/api")


class StartPractice(BaseModel):
    topic: Topic
    locale: Locale = "zh"
    use_test: bool = False
    kind: Literal["mcq", "short_answer"] | None = None


class PracticeSession(BaseModel):
    id: UUID
    topic: Topic
    version: str
    is_test: bool
    mode: ModelMode
    hints: int
    kind: Literal["mcq", "short_answer"] | None = None
    completed: int = 0
    total: int = 0
    question: StudentQuestion | None
    hint_evidence: list[Evidence] = []


class HintRequest(BaseModel):
    question_id: Slug


class PracticeHint(BaseModel):
    hints: int
    evidence: list[Evidence]


class SubmitAnswer(BaseModel):
    session_id: UUID
    question_id: Slug
    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    idempotency_key: UUID
    locale: Locale | None = None


class AttemptResult(Verdict):
    id: UUID
    question_id: str
    is_test: bool
    hints: int
    next_question: StudentQuestion | None
    question_prompt: LocalizedText | None = None
    submitted_option: LocalizedText | None = None


class HistoryItem(BaseModel):
    id: UUID
    session_id: UUID
    topic: Topic
    question_id: str
    answer: str
    created_at: datetime
    is_test: bool
    result: AttemptResult


def bank_questions(db: Database, version: str, topic: Topic, kind: str | None = None) -> list[PracticeQuestion]:
    if version == TEST_VERSION:
        return [item for item in FIXTURES[topic] if kind is None or item.kind == kind]
    rows = db.scalars(text("""
        SELECT payload FROM questions WHERE version = :version AND topic = :topic ORDER BY id
    """), {"version": version, "topic": topic})
    questions = [Question.model_validate(row) for row in rows]
    return [item for item in questions if kind is None or item.kind == kind]


def question_evidence(db: Database, question: PracticeQuestion, locale: Locale) -> list[Evidence]:
    pinned = exact_evidence(db, question.evidence_id) if question.evidence_id else None
    if pinned:
        return [pinned]
    field = question.query if isinstance(question, TestQuestion) else question.prompt
    return retrieve(db, question.topic, locale, getattr(field, locale), limit=3)


def check_student(db: Database, user: CurrentUser) -> None:
    require_role(user, "student")
    db.execute(text("SELECT id FROM users WHERE id = :id FOR UPDATE"), {"id": user.id})


def get_session(db: Database, user_id: UUID, session_id: UUID, settings: Settings):
    row = db.execute(text("""
        SELECT * FROM learning_sessions WHERE id = :id AND user_id = :user
    """), {"id": session_id, "user": user_id}).mappings().first()
    if row is None or (row["bank_version"] == TEST_VERSION and not settings.test_practice_available):
        raise HTTPException(404, "Practice session not found")
    return row


def view_session(db: Database, row, questions: list[PracticeQuestion], settings: Settings, locale: Locale | None = None):
    question = next((item for item in questions if item.id == row["question_id"]), None)
    version = row["bank_version"]
    return PracticeSession(
        id=row["id"], topic=row["topic"], version=version, is_test=version == TEST_VERSION,
        mode="DEMO" if version == TEST_VERSION else settings.model_mode, hints=row["hints"],
        kind=row["kind"], total=len(questions), completed=db.scalar(text(
            "SELECT count(DISTINCT question_id) FROM attempts WHERE session_id = :id"
        ), {"id": row["id"]}) or 0,
        question=student_question(question, version, locale or row["locale"], order_seed=str(row["id"])) if question else None,
        hint_evidence=question_evidence(db, question, locale or row["locale"])[:1] if question and row["hints"] else [],
    )


@router.post("/sessions", response_model=PracticeSession, status_code=201, dependencies=[Depends(verify_origin)])
def start_practice(payload: StartPractice, db: Database, user: CurrentUser, request: Request):
    check_student(db, user)
    settings = request.app.state.settings
    version = None if payload.use_test else db.scalar(text("""
        SELECT version FROM question_banks ORDER BY publication_order DESC LIMIT 1
    """))
    if version is None and settings.test_practice_available:
        version = TEST_VERSION
    if version is None:
        raise HTTPException(404, "No published questions are available")
    questions = bank_questions(db, version, payload.topic, payload.kind)
    if not questions:
        raise HTTPException(404, "No questions are available for this topic")
    row = db.execute(text("""
        SELECT * FROM learning_sessions
        WHERE user_id = :user AND topic = :topic AND bank_version = :version AND question_id IS NOT NULL
          AND kind IS NOT DISTINCT FROM :kind
        ORDER BY updated_at DESC LIMIT 1
    """), {"user": user.id, "topic": payload.topic, "version": version, "kind": payload.kind}).mappings().first()
    if row is None:
        first = next((item for item in questions if item.difficulty == "standard"), questions[0])
        row = db.execute(text("""
            INSERT INTO learning_sessions (id, user_id, topic, bank_version, locale, question_id, kind)
            VALUES (:id, :user, :topic, :version, :locale, :question, :kind)
            RETURNING *
        """), {"id": uuid4(), "user": user.id, "topic": payload.topic, "version": version,
               "locale": payload.locale, "question": first.id, "kind": payload.kind}).mappings().one()
    result = view_session(db, row, questions, settings, payload.locale)
    db.commit()
    return result


@router.get("/sessions", response_model=list[PracticeSession])
def recent_sessions(db: Database, user: CurrentUser, request: Request):
    require_role(user, "student")
    settings = request.app.state.settings
    rows = db.execute(text("""
        SELECT * FROM learning_sessions WHERE user_id = :user AND question_id IS NOT NULL
          AND (:allow_tests OR bank_version != :test_version)
        ORDER BY updated_at DESC, id DESC LIMIT 6
    """), {"user": user.id, "allow_tests": settings.test_practice_available, "test_version": TEST_VERSION}).mappings()
    return [view_session(db, row, bank_questions(db, row["bank_version"], row["topic"], row["kind"]), settings)
            for row in rows]


@router.get("/sessions/{session_id}", response_model=PracticeSession)
def practice_session(session_id: UUID, db: Database, user: CurrentUser, request: Request, locale: Locale | None = None):
    require_role(user, "student")
    settings = request.app.state.settings
    row = get_session(db, user.id, session_id, settings)
    return view_session(db, row, bank_questions(db, row["bank_version"], row["topic"], row["kind"]), settings, locale)


@router.post("/sessions/{session_id}/hint", response_model=PracticeHint, dependencies=[Depends(verify_origin)])
def hint(session_id: UUID, payload: HintRequest, db: Database, user: CurrentUser, request: Request):
    check_student(db, user)
    row = get_session(db, user.id, session_id, request.app.state.settings)
    if row["question_id"] != payload.question_id:
        raise HTTPException(409, "Current question has changed")
    questions = bank_questions(db, row["bank_version"], row["topic"], row["kind"])
    question = next((item for item in questions if item.id == payload.question_id), None)
    if question is None:
        raise HTTPException(409, "Question is no longer available")
    evidence = question_evidence(db, question, row["locale"])[:1]
    count = db.scalar(text("""
        UPDATE learning_sessions SET hints = least(hints + 1, 3), updated_at = now()
        WHERE id = :id RETURNING hints
    """), {"id": session_id})
    db.commit()
    return PracticeHint(hints=count, evidence=evidence)


def next_question(questions: list[PracticeQuestion], current: PracticeQuestion, attempted: set[str], action: Action):
    if action == "clarify":
        return current
    available = [item for item in questions if item.id not in attempted]
    harder = "standard" if current.difficulty == "foundation" else "advanced"
    desired = {"advance": harder, "foundation": "foundation", "hint": "foundation",
               "similar": current.difficulty}[action]
    if not available:
        return None
    return min(available, key=lambda item: (item.difficulty != desired, item.concept_id != current.concept_id))


@router.post("/attempts", response_model=AttemptResult, dependencies=[Depends(verify_origin)])
def attempt(payload: SubmitAnswer, db: Database, user: CurrentUser, request: Request):
    check_student(db, user)
    settings = request.app.state.settings
    row = get_session(db, user.id, payload.session_id, settings)
    stored = db.execute(text("""
        SELECT session_id, question_id, answer, result FROM attempts
        WHERE user_id = :user AND idempotency_key = :key
    """), {"user": user.id, "key": payload.idempotency_key}).mappings().first()
    if stored:
        if (stored["session_id"], stored["question_id"], stored["answer"]) != (
            payload.session_id, payload.question_id, payload.answer,
        ):
            raise HTTPException(409, "This idempotency key belongs to a different submission")
        return AttemptResult.model_validate(stored["result"])
    if payload.question_id != row["question_id"]:
        raise HTTPException(409, "Current question has changed")

    version, topic = row["bank_version"], row["topic"]
    locale = payload.locale or row["locale"]
    questions = bank_questions(db, version, topic, row["kind"])
    question = next((item for item in questions if item.id == payload.question_id), None)
    if question is None:
        raise HTTPException(409, "Question is no longer available")
    if question.kind == "mcq" and not any(option.id == payload.answer for option in question.options):
        raise HTTPException(422, "Invalid option for this question")

    is_test = version == TEST_VERSION
    concept = "test:" + question.concept_id if is_test else question.concept_id
    prior = db.scalar(text("""
        SELECT score FROM mastery_states WHERE user_id = :user AND concept_id = :concept
    """), {"user": user.id, "concept": concept}) or 0
    gateway = ModelGateway(settings.model_copy(update={"model_mode": "DEMO"}) if is_test else settings)
    def evidence_for(_query: str):
        return question_evidence(db, question, locale)

    verdict = practice_graph.invoke({
        "question": question, "answer": payload.answer, "locale": locale,
        "prior_mastery": prior, "wrong_streak": row["wrong_streak"], "hints": row["hints"],
        "fetch_evidence": evidence_for,
        "gateway": gateway,
    }, config={"recursion_limit": 8})["verdict"]
    attempted = set(db.scalars(text("SELECT question_id FROM attempts WHERE session_id = :id"),
                               {"id": payload.session_id}))
    following = next_question(questions, question, attempted | {question.id}, verdict.next_action)
    result = AttemptResult(
        **verdict.model_dump(), id=uuid4(), question_id=question.id, is_test=is_test, hints=row["hints"],
        next_question=student_question(following, version, locale, order_seed=str(payload.session_id)) if following else None,
        question_prompt=question.prompt,
        submitted_option=next((option.text for option in question.options if option.id == payload.answer), None),
    )
    db.execute(text("""
        INSERT INTO attempts (id, session_id, user_id, question_id, answer, idempotency_key, result)
        VALUES (:id, :session, :user, :question, :answer, :key, CAST(:result AS jsonb))
    """), {"id": result.id, "session": payload.session_id, "user": user.id, "question": question.id,
           "answer": payload.answer, "key": payload.idempotency_key, "result": result.model_dump_json()})
    db.execute(text("""
        INSERT INTO agent_runs (attempt_id, mode, steps) VALUES (:id, :mode, to_jsonb(CAST(:steps AS text[])))
    """), {"id": result.id, "mode": result.mode, "steps": result.trace})
    db.execute(text("""
        INSERT INTO mastery_states (user_id, concept_id, score) VALUES (:user, :concept, :score)
        ON CONFLICT (user_id, concept_id) DO UPDATE SET score = excluded.score
    """), {"user": user.id, "concept": concept, "score": result.mastery})
    streak = 0 if result.correct else row["wrong_streak"] + int(result.error_label != "ambiguous")
    if result.next_action == "foundation":
        streak = 0
    db.execute(text("""
        UPDATE learning_sessions SET question_id = :next, hints = 0, wrong_streak = :streak, locale = :locale, updated_at = now()
        WHERE id = :id
    """), {"next": following.id if following else None, "streak": streak, "locale": locale, "id": payload.session_id})
    db.commit()
    return result


@router.get("/students/me/practice-history", response_model=list[HistoryItem])
def practice_history(db: Database, user: CurrentUser, request: Request):
    require_role(user, "student")
    rows = db.execute(text("""
        SELECT a.id, a.session_id, a.question_id, a.answer, a.created_at, a.result, s.topic,
               s.bank_version = :test_version AS is_test
        FROM attempts a JOIN learning_sessions s ON s.id = a.session_id
        WHERE a.user_id = :user AND (:allow_tests OR s.bank_version != :test_version)
        ORDER BY a.created_at DESC, a.id DESC LIMIT 100
    """), {"user": user.id, "allow_tests": request.app.state.settings.test_practice_available,
           "test_version": TEST_VERSION}).mappings()
    return [HistoryItem.model_validate(row) for row in rows]
