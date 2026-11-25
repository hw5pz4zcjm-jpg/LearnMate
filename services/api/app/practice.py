import json
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, StringConstraints
from sqlalchemy import text

from app.config import Settings
from app.course import Evidence, exact_evidence
from app.curriculum import CURRENT_CURRICULUM, get_module, registered_catalog
from app.identity import CurrentUser, Database, require_role, verify_origin
from app.knowledge import observe
from app.model_gateway import ModelGateway, ModelMode
from app.open_bank import OpenQuestion, stored_open_bank
from app.practice_fixtures import FIXTURES, TEST_VERSION
from app.practice_graph import Action, Verdict, practice_graph
from app.public_bank import PublicBank, PublicQuestion, source_evidence
from app.question_bank import (
    Locale,
    LocalizedContent,
    LocalizedText,
    PracticeQuestion,
    Question,
    QuestionOrigin,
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
    source: Literal["auto", "public_course", "open_bank", "test", "reviewed"] = "auto"
    module_id: Slug | None = None
    curriculum_version: Slug | None = None
    skill: Slug | None = None
    kind: Literal["mcq", "short_answer"] | None = None


class PracticeSession(BaseModel):
    id: UUID
    topic: Topic
    version: str
    source: Literal["reviewed", "public_course", "open_bank", "test"] = "reviewed"
    is_test: bool
    mode: ModelMode
    hints: int
    kind: Literal["mcq", "short_answer"] | None = None
    completed: int = 0
    total: int = 0
    question: StudentQuestion | None
    hint_evidence: list[Evidence] = []
    hint_text: LocalizedContent | LocalizedText | None = None
    module_id: str | None = None
    curriculum_version: str | None = None
    module_title: LocalizedText | None = None


class HintRequest(BaseModel):
    question_id: Slug
    locale: Locale | None = None


class PracticeHint(BaseModel):
    text: LocalizedContent | LocalizedText | None = None
    hints: int
    evidence: list[Evidence]


class SubmitAnswer(BaseModel):
    session_id: UUID
    question_id: Slug
    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    idempotency_key: UUID
    locale: Locale | None = None


class AttemptResult(Verdict):
    source: Literal["reviewed", "public_course", "open_bank", "test"] = "reviewed"
    id: UUID
    question_id: str
    is_test: bool
    hints: int
    next_question: StudentQuestion | None
    origin: QuestionOrigin | None = None
    question_prompt: LocalizedContent | LocalizedText | None = None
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
    if version.startswith("open-"):
        return [q for q in stored_open_bank(db, version).questions if q.topic == topic and (kind is None or q.kind == kind)]
    if version.startswith("public-"):
        payload = db.scalar(text("SELECT payload FROM public_question_banks WHERE version = :version"), {"version": version})
        if payload is None:
            raise HTTPException(404, "Public course version not found")
        return [q for q in PublicBank.model_validate(payload).questions if q.topic == topic and (kind is None or q.kind == kind)]
    if version == TEST_VERSION:
        return [item for item in FIXTURES[topic] if kind is None or item.kind == kind]
    rows = db.scalars(text("""
        SELECT payload FROM questions WHERE version = :version AND topic = :topic ORDER BY id
    """), {"version": version, "topic": topic})
    questions = [Question.model_validate(row) for row in rows]
    return [item for item in questions if kind is None or item.kind == kind]


def session_questions(db: Database, row) -> list[PracticeQuestion]:
    questions = bank_questions(db, row["bank_version"], row["topic"], row["kind"])
    ids = row["question_ids"]
    if ids is None:
        return questions
    lookup = {q.id: q for q in questions}
    return [lookup[qid] for qid in ids if qid in lookup]


def practice_source(version: str) -> Literal["reviewed", "public_course", "open_bank", "test"]:
    return "test" if version == TEST_VERSION else "open_bank" if version.startswith("open-") else "public_course" if version.startswith("public-") else "reviewed"


def question_evidence(db: Database, question: PracticeQuestion, locale: Locale) -> list[Evidence]:
    if isinstance(question, OpenQuestion):
        import re
        from hashlib import sha256
        match = re.search(r"#L(\d+)-L(\d+)$", question.origin.snapshot_url)
        return [Evidence(id=sha256(question.origin.snapshot_url.encode()).hexdigest()[:24],
            title=question.origin.source_id, heading=question.skill_title, body=question.explanation.en,
            source_url=question.origin.snapshot_url, line_start=int(match[1]), line_end=int(match[2]), locale="en")]
    if isinstance(question, PublicQuestion) and question.source_kind == "upstream_quiz":
        return source_evidence(question, locale)
    evidence_id = question.evidence_ids.get(locale) or question.evidence_id
    pinned = exact_evidence(db, evidence_id) if evidence_id else None
    return [pinned] if pinned else []


def question_hint_evidence(db: Database, question: PracticeQuestion, locale: Locale) -> list[Evidence]:
    if isinstance(question, OpenQuestion):
        return []  # Source explanations contain the key; never leak them in a hint.
    if isinstance(question, PublicQuestion) and question.source_kind == "upstream_quiz":
        return []  # Upstream quiz excerpts contain the answer; do not expose them as hints.
    return question_evidence(db, question, locale)[:1]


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
        mode="DEMO" if version == TEST_VERSION else settings.model_mode, hints=row["hints"], source=practice_source(version),
        kind=row["kind"], total=len(questions), completed=db.scalar(text(
            "SELECT count(DISTINCT question_id) FROM attempts WHERE session_id = :id"
        ), {"id": row["id"]}) or 0,
        question=student_question(question, version, locale or row["locale"], order_seed=str(row["id"])) if question else None,
        hint_evidence=question_hint_evidence(db, question, locale or row["locale"]) if question and row["hints"] else [],
        hint_text=question.hint if question and row["hints"] else None,
        module_id=row["module_id"], curriculum_version=row["curriculum_version"],
        module_title=get_module(row["module_id"], row["curriculum_version"]).title if row["module_id"] else None,
    )


@router.post("/sessions", response_model=PracticeSession, status_code=201, dependencies=[Depends(verify_origin)])
def start_practice(payload: StartPractice, db: Database, user: CurrentUser, request: Request):
    check_student(db, user)
    settings = request.app.state.settings
    use_test = payload.use_test or payload.source == "test"
    module = None
    curriculum_version = None
    if payload.curriculum_version and not payload.module_id:
        raise HTTPException(422, "A curriculum version requires a module")
    if payload.module_id:
        if use_test or payload.source not in ("auto", "public_course"):
            raise HTTPException(422, "Module practice uses its fixed course question bank")
        try:
            catalog = registered_catalog(db, payload.curriculum_version or CURRENT_CURRICULUM)
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(503, "Curriculum is unavailable") from exc
        try:
            module = get_module(payload.module_id, catalog.version)
        except ValueError as exc:
            raise HTTPException(404, "Learning module not found") from exc
        if module.topic != payload.topic:
            raise HTTPException(422, "Module does not belong to this topic")
        curriculum_version = catalog.version
    if payload.skill and payload.source != "open_bank":
        raise HTTPException(422, "A skill requires open-bank practice")
    if payload.source == "open_bank" and (not payload.skill or payload.kind not in (None, "mcq") or use_test):
        raise HTTPException(422, "Choose one open-bank skill and multiple-choice practice")
    kind = payload.kind or ("mcq" if module or payload.source == "open_bank" else None)
    version = catalog.question_bank_version if module else None
    if payload.source == "open_bank":
        try:
            version = stored_open_bank(db).version
        except ValueError as exc:
            raise HTTPException(503, "Open question bank is unavailable") from exc
    if not module and not use_test and payload.source in ("auto", "reviewed"):
        version = db.scalar(text("""
            SELECT b.version FROM question_banks b JOIN questions q ON q.version = b.version
            WHERE q.topic = :topic AND (CAST(:kind AS text) IS NULL OR q.payload->>'kind' = CAST(:kind AS text))
            ORDER BY b.publication_order DESC LIMIT 1
        """), {"topic": payload.topic, "kind": kind})
    if not module and not use_test and version is None and payload.source in ("auto", "public_course"):
        candidates = db.scalars(text("SELECT version FROM public_question_banks ORDER BY created_at DESC, version DESC"))
        version = next((v for v in candidates if bank_questions(db, v, payload.topic, kind)), None)
    if version is None and settings.test_practice_available and payload.source in ("auto", "test"):
        version = TEST_VERSION
    if version is None:
        raise HTTPException(404, "No published questions are available")
    questions = bank_questions(db, version, payload.topic, kind)
    if module:
        questions = [q for q in questions if q.id in module.question_ids]
    if payload.source == "open_bank":
        questions = [q for q in questions if q.skill == payload.skill]
    if not questions:
        raise HTTPException(404, "No questions are available for this activity")
    row = db.execute(text("""
        SELECT * FROM learning_sessions
        WHERE user_id = :user AND topic = :topic AND bank_version = :version AND question_id IS NOT NULL
          AND kind IS NOT DISTINCT FROM :kind AND source_session_id IS NULL
          AND module_id IS NOT DISTINCT FROM :module AND curriculum_version IS NOT DISTINCT FROM :curriculum
          AND open_skill IS NOT DISTINCT FROM :skill
        ORDER BY updated_at DESC LIMIT 1
    """), {"user": user.id, "topic": payload.topic, "version": version, "kind": kind, "module": payload.module_id, "curriculum": curriculum_version, "skill": payload.skill}).mappings().first()
    if row is None:
        if payload.source == "open_bank":
            done = set(db.scalars(text("SELECT a.question_id FROM attempts a JOIN learning_sessions s ON s.id=a.session_id WHERE s.user_id=:user"), {"user": user.id}))
            questions = sorted(questions, key=lambda q: (q.id in done, q.id))[:10]
        first = next((item for item in questions if item.difficulty == "standard"), questions[0])
        row = db.execute(text("""
            INSERT INTO learning_sessions
                (id, user_id, topic, bank_version, locale, question_id, kind, module_id, curriculum_version, question_ids, open_skill)
            VALUES (:id, :user, :topic, :version, :locale, :question, :kind, :module, :curriculum, CAST(:ids AS jsonb), :skill)
            RETURNING *
        """), {"id": uuid4(), "user": user.id, "topic": payload.topic, "version": version,
               "locale": payload.locale, "question": first.id, "kind": kind,
               "module": payload.module_id, "curriculum": curriculum_version,
               "ids": json.dumps([q.id for q in questions]) if module or payload.source == "open_bank" else None, "skill": payload.skill}).mappings().one()
    result = view_session(db, row, session_questions(db, row), settings, payload.locale)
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
    return [view_session(db, row, session_questions(db, row), settings)
            for row in rows]


@router.get("/sessions/{session_id}", response_model=PracticeSession)
def practice_session(session_id: UUID, db: Database, user: CurrentUser, request: Request, locale: Locale | None = None):
    require_role(user, "student")
    settings = request.app.state.settings
    row = get_session(db, user.id, session_id, settings)
    return view_session(db, row, session_questions(db, row), settings, locale)


@router.post("/sessions/{session_id}/hint", response_model=PracticeHint, dependencies=[Depends(verify_origin)])
def hint(session_id: UUID, payload: HintRequest, db: Database, user: CurrentUser, request: Request):
    check_student(db, user)
    row = get_session(db, user.id, session_id, request.app.state.settings)
    if row["question_id"] != payload.question_id:
        raise HTTPException(409, "Current question has changed")
    questions = session_questions(db, row)
    question = next((item for item in questions if item.id == payload.question_id), None)
    if question is None:
        raise HTTPException(409, "Question is no longer available")
    locale = payload.locale or row["locale"]
    evidence = question_hint_evidence(db, question, locale)
    count = db.scalar(text("""
        UPDATE learning_sessions SET hints = least(hints + 1, 3), locale = :locale, updated_at = now()
        WHERE id = :id RETURNING hints
    """), {"id": session_id, "locale": locale})
    db.commit()
    return PracticeHint(hints=count, evidence=evidence, text=question.hint)


def next_question(questions: list[PracticeQuestion], current: PracticeQuestion, attempted: set[str], action: Action):
    available = [item for item in questions if item.id not in attempted]
    harder = "standard" if current.difficulty == "foundation" else "advanced"
    desired = {"advance": harder, "foundation": "foundation", "hint": "foundation",
               "similar": current.difficulty, "clarify": current.difficulty}[action]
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

    version = row["bank_version"]
    locale = payload.locale or row["locale"]
    questions = session_questions(db, row)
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
        **verdict.model_dump(), origin=question.origin.model_dump() if isinstance(question, OpenQuestion) else None, source=practice_source(version), id=uuid4(), question_id=question.id, is_test=is_test, hints=row["hints"],
        next_question=student_question(following, version, locale, order_seed=str(payload.session_id)) if following else None,
        question_prompt=question.prompt,
        submitted_option=next((option.text for option in question.options if option.id == payload.answer), None),
    )
    db.execute(text("""
        INSERT INTO attempts (id, session_id, user_id, question_id, answer, idempotency_key, result)
        VALUES (:id, :session, :user, :question, :answer, :key, CAST(:result AS jsonb))
    """), {"id": result.id, "session": payload.session_id, "user": user.id, "question": question.id,
           "answer": payload.answer, "key": payload.idempotency_key, "result": result.model_dump_json()})
    observe(db, user.id, question, result.id, result.correct, result.hints, is_test=is_test)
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
def practice_history(db: Database, user: CurrentUser, request: Request, locale: Locale = "zh"):
    require_role(user, "student")
    rows = db.execute(text("""
        SELECT a.id, a.session_id, a.question_id, a.answer, a.created_at, a.result, s.topic, s.bank_version,
               s.bank_version = :test_version AS is_test
        FROM attempts a JOIN learning_sessions s ON s.id = a.session_id
        WHERE a.user_id = :user AND (:allow_tests OR s.bank_version != :test_version)
        ORDER BY a.created_at DESC, a.id DESC LIMIT 100
    """), {"user": user.id, "allow_tests": request.app.state.settings.test_practice_available,
           "test_version": TEST_VERSION}).mappings()
    items, cached = [], {}
    for row in rows:
        key = (row["bank_version"], row["topic"])
        if key not in cached:
            cached[key] = {q.id: q for q in bank_questions(db, *key)}
        item = HistoryItem.model_validate(row)
        question = cached[key].get(item.question_id)
        if question:
            item.result.explanation = question.explanation or item.result.explanation
            item.result.selected_explanation = question.option_explanations.get(item.answer)
            item.result.evidence = question_evidence(db, question, locale)
        items.append(item)
    return items
