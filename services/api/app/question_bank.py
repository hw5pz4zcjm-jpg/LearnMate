import json
from hashlib import sha256
from pathlib import Path
from typing import Annotated, Literal
from unicodedata import normalize

from pydantic import (
    BaseModel,
    Field,
    StringConstraints,
    model_serializer,
    model_validator,
)
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import make_engine
from app.evaluation_data import normalized

Topic = Literal["preprocessing", "classification", "evaluation"]
Locale = Literal["en", "zh"]
Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]{0,39}$")]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]


class LocalizedText(BaseModel):
    en: ShortText
    zh: ShortText


class LocalizedContent(LocalizedText):
    """Learning content retains full source prose; names keep their short limits."""

    en: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
    zh: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class Option(BaseModel):
    id: Slug
    text: LocalizedText


def reviewer_key(value: str) -> str:
    return " ".join(normalize("NFKC", value).casefold().split())


class Review(BaseModel):
    reviewer: ShortText
    decision: Literal["approved"]
    reviewed_on: Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}$")]


class PracticeQuestion(BaseModel):
    id: Slug
    topic: Topic
    concept_id: Slug
    difficulty: Literal["foundation", "standard", "advanced"]
    kind: Literal["mcq", "short_answer"]
    prompt: LocalizedContent | LocalizedText
    evidence_id: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{24}$")] | None = None
    options: list[Option] = Field(default_factory=list, max_length=8)
    correct_option: Slug | None = None
    explanation: LocalizedContent | LocalizedText | None = None
    hint: LocalizedContent | LocalizedText | None = None
    option_explanations: dict[str, LocalizedContent | LocalizedText] = Field(default_factory=dict)
    evidence_ids: dict[Locale, str] = Field(default_factory=dict)
    rubric: list[LocalizedText] = Field(default_factory=list, max_length=12)

    @model_serializer(mode="wrap")
    def serialize_compatible(self, handler):
        data = handler(self)
        # Preserve canonical payloads of already frozen banks and evaluation sets.
        for field in ("explanation", "hint", "option_explanations", "evidence_ids"):
            if data.get(field) is None or data.get(field) == {}:
                data.pop(field, None)
        return data

    @model_validator(mode="after")
    def valid_answer_key(self):
        if self.kind == "mcq":
            ids = {option.id for option in self.options}
            if len(ids) < 2 or len(ids) != len(self.options) or self.correct_option not in ids:
                raise ValueError("MCQ requires distinct choices and a valid answer key")
        elif not self.rubric or self.options or self.correct_option is not None:
            raise ValueError("Short answer requires a rubric with no MCQ choices")
        return self


class Question(PracticeQuestion):
    evidence_id: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{24}$")]
    reviews: list[Review] = Field(min_length=1, max_length=8)


class Bank(BaseModel):
    version: Slug
    questions: list[Question] = Field(min_length=1, max_length=250)

    @model_validator(mode="after")
    def validate_reviews(self):
        if self.version.startswith("local-test-"):
            raise ValueError("The local-test version prefix is reserved for practice fixtures")
        ids = {item.id for item in self.questions}
        if len(ids) != len(self.questions):
            raise ValueError("Question IDs must be unique per version")
        if not any(len({reviewer_key(r.reviewer) for r in item.reviews}) > 1 for item in self.questions):
            raise ValueError("Bank requires an independently double-reviewed sample")
        return self


class StudentOption(BaseModel):
    id: str
    text: str


class QuestionOrigin(BaseModel):
    language: str
    license: str
    source_id: str
    source_url: str
    snapshot_url: str
    review_status: str
    reviewed_by: str
    references: list[dict[str, str]]


class StudentQuestion(BaseModel):
    id: str
    version: str
    kind: Literal["mcq", "short_answer"]
    difficulty: Literal["foundation", "standard", "advanced"]
    prompt: str
    options: list[StudentOption]
    origin: QuestionOrigin | None = None

    @model_serializer(mode="wrap")
    def serialize_compatible(self, handler):
        data = handler(self)
        if data.get("origin") is None:
            data.pop("origin", None)
        return data


def student_question(question: PracticeQuestion, version: str, locale: Locale, *, order_seed: str = "") -> StudentQuestion:
    choices = sorted(question.options, key=lambda option: sha256(
        f"{version}:{question.id}:{order_seed}:{option.id}".encode()
    ).digest())
    # Respect source questions whose choices refer to their original positions.
    if hasattr(question, "origin"):
        from app.open_bank import fixed_order_ids
        if question.id in fixed_order_ids():
            choices = question.options
    return StudentQuestion(
        id=question.id,
        version=version,
        kind=question.kind,
        difficulty=question.difficulty,
        prompt=getattr(question.prompt, locale),
        options=[StudentOption(id=o.id, text=getattr(o.text, locale)) for o in choices],
        origin=QuestionOrigin.model_validate(question.origin.model_dump()) if hasattr(question, "origin") else None,
    )


def grade_mcq(question: PracticeQuestion, option_id: str) -> bool:
    if question.kind != "mcq" or not any(option.id == option_id for option in question.options):
        raise ValueError("Invalid option for this MCQ")
    return option_id == question.correct_option


def import_bank(db: Session, bank: Bank, *, minimum: int = 30) -> int:
    if len(bank.questions) < minimum:
        raise ValueError(f"A published bank requires at least {minimum} reviewed questions")
    payload = json.dumps(bank.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    digest = sha256(payload.encode()).hexdigest()
    params = {"version": bank.version, "digest": digest}
    # Serialize publication through commit so the latest published bank stays current.
    db.execute(text("LOCK TABLE question_banks IN SHARE ROW EXCLUSIVE MODE"))
    created = db.execute(text("""
        INSERT INTO question_banks (version, sha256) VALUES (:version, :digest)
        ON CONFLICT DO NOTHING RETURNING version
    """), params).scalar_one_or_none()
    if created is None:
        existing = db.scalar(text("SELECT sha256 FROM question_banks WHERE version = :version"), params)
        if existing != digest:
            raise ValueError("Version already exists with a different digest")
        return 0

    heldout = db.scalars(text("""
        SELECT i.body FROM evaluation_items i JOIN evaluation_datasets d ON d.version = i.version
        WHERE d.metadata->>'task' = 'teaching'
    """))
    heldout_stems = {
        normalized(json.loads(body)["question"]["prompt"][locale])
        for body in heldout for locale in ("en", "zh")
    }
    for question in bank.questions:
        if any(normalized(getattr(question.prompt, locale)) in heldout_stems for locale in ("en", "zh")):
            raise ValueError(f"Question is reserved for teaching evaluation: {question.id}")
        found = db.scalar(text("""
            SELECT m.topic FROM chunks c JOIN materials m ON m.id = c.material_id
            WHERE c.id = :id
        """), {"id": question.evidence_id})
        if found != question.topic:
            raise ValueError(f"Evidence does not match topic for {question.id}")
        db.execute(text("""
            INSERT INTO questions (version, id, topic, evidence_id, payload)
            VALUES (:version, :id, :topic, :evidence_id, CAST(:payload AS jsonb))
        """), {"version": bank.version, "id": question.id, "topic": question.topic,
               "evidence_id": question.evidence_id, "payload": question.model_dump_json()})
    return len(bank.questions)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Import a frozen human-reviewed question bank")
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    if args.path.stat().st_size > 1_000_000:
        parser.error("Question bank exceeds 1 MB")
    bank = Bank.model_validate_json(args.path.read_bytes())
    with Session(make_engine(Settings())) as db, db.begin():
        count = import_bank(db, bank)
    print(f"Imported {count} new questions from {bank.version}.")
