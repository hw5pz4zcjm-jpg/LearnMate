"""Public course practice retains upstream keys and pending local-review status."""

import html
import json
import re
from hashlib import sha256
from typing import Literal

from pydantic import BaseModel, Field, model_validator
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.course import ROOT, Evidence
from app.evaluation_data import normalized
from app.question_bank import Locale, PracticeQuestion, Slug


class SourceExcerpt(BaseModel):
    body: str
    start: int
    end: int


class PublicQuestion(PracticeQuestion):
    source_kind: Literal["upstream_quiz", "course_adapted"]
    source_urls: dict[Locale, str]
    source_excerpts: dict[Locale, SourceExcerpt] = {}


class PublicBank(BaseModel):
    version: Slug
    license: Literal["Apache-2.0"]
    local_review: Literal["pending"]
    sources: list[dict[str, str]]
    questions: list[PublicQuestion] = Field(min_length=1, max_length=250)

    @model_validator(mode="after")
    def unique_ids(self):
        if not self.version.startswith("public-"):
            raise ValueError("Public practice uses a reserved public- version prefix")
        if len({q.id for q in self.questions}) != len(self.questions):
            raise ValueError("Duplicate public question IDs")
        if any(not q.explanation or not q.hint for q in self.questions):
            raise ValueError("Every practice question requires specific explanation and hint")
        return self


def source_evidence(question: PublicQuestion, locale: Locale) -> list[Evidence]:
    excerpt = question.source_excerpts.get(locale)
    if excerpt is None:
        return []
    url = question.source_urls[locale]
    return [Evidence(
        id=sha256(url.encode()).hexdigest()[:24], title="Hugging Face · Course quiz",
        heading=question.prompt.en, body=excerpt.body, source_url=url,
        line_start=excerpt.start, line_end=excerpt.end, locale=locale,
    )]


def verify_upstream(bank: PublicBank) -> None:
    files = {}
    for source in bank.sources:
        filename = source["file"]
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+", filename):
            raise ValueError("Invalid source filename")
        raw = (ROOT / "datasets/upstream/hf-course-quiz" / filename).read_bytes()
        if sha256(raw).hexdigest() != source["sha256"]:
            raise ValueError("Public quiz source checksum mismatch")
        files[(source["revision"], source["path"])] = raw.decode("utf-8").splitlines()
    license_text = (ROOT / "datasets/upstream/hf-course-quiz/LICENSE").read_text(encoding="utf-8")
    if "Apache License" not in license_text:
        raise ValueError("Missing upstream license")
    for question in bank.questions:
        if question.source_kind != "upstream_quiz":
            continue
        for locale in ("en", "zh"):
            match = re.fullmatch(
                r"https://github.com/huggingface/course/blob/([0-9a-f]{40})/"
                r"(chapters/(?:en|zh-CN)/chapter\d+/\d+\.mdx)#L(\d+)-L(\d+)",
                question.source_urls[locale],
            )
            if not match:
                raise ValueError("Invalid pinned upstream question source")
            lines = files[(match[1], match[2])]
            body = "\n".join(lines[int(match[3]) - 1:int(match[4])])
            block = re.search(r"<Question\s+choices=\{\[(.*?)\]\}\s*/>", body, re.S)
            if not block:
                raise ValueError("Missing upstream question choices")
            original = []
            explanations = []
            for obj in re.findall(r"\{([^{}]*)\}", block[1], re.S):
                choice = re.search(r'text:\s*("(?:\\.|[^"\\])*")', obj)
                if choice:
                    label = html.unescape(re.sub(r"<[^>]+>", "", json.loads(choice[1]))).strip()
                    original.append((label, bool(re.search(r"correct:\s*true", obj))))
                    explanation = re.search(r'explain:\s*("(?:\\.|[^"\\])*")', obj)
                    if not explanation:
                        raise ValueError("Missing upstream explanation")
                    explanations.append(html.unescape(re.sub(r"<[^>]+>", "", json.loads(explanation[1]))).strip())
            expected = [(getattr(o.text, locale), o.id == question.correct_option) for o in question.options]
            if original != expected:
                raise ValueError(f"Question differs from upstream answer key: {question.id}/{locale}")
            for option, explanation in zip(question.options, explanations, strict=True):
                stored = question.option_explanations.get(option.id)
                if stored is None or getattr(stored, locale) != explanation:
                    raise ValueError(f"Upstream explanation mismatch: {question.id}/{locale}")
            correct_index = next(i for i, option in enumerate(question.options) if option.id == question.correct_option)
            excerpt = question.source_excerpts.get(locale)
            if excerpt is None or excerpt.body != explanations[correct_index]:
                raise ValueError("Upstream source explanation mismatch")



def import_public_bank(db: Session, bank: PublicBank) -> int:
    verify_upstream(bank)
    payload = bank.model_dump_json()
    digest = sha256(payload.encode()).hexdigest()
    db.execute(text("LOCK TABLE public_question_banks IN SHARE ROW EXCLUSIVE MODE"))
    existing = db.scalar(text("SELECT sha256 FROM public_question_banks WHERE version = :version"),
                         {"version": bank.version})
    if existing:
        if existing != digest:
            raise ValueError("Public practice version is frozen")
        return 0
    heldout = db.scalars(text("""
        SELECT i.body FROM evaluation_items i JOIN evaluation_datasets d ON d.version = i.version
        WHERE d.metadata->>'task' = 'teaching'
    """))
    stems = {normalized(json.loads(body)["question"]["prompt"][loc])
             for body in heldout for loc in ("en", "zh")}
    for q in bank.questions:
        if any(normalized(getattr(q.prompt, loc)) in stems for loc in ("en", "zh")):
            raise ValueError("Question reserved for evaluation")
        if q.source_kind == "course_adapted":
            topic = db.scalar(text("""
                SELECT m.topic FROM chunks c JOIN materials m ON m.id = c.material_id WHERE c.id = :id
            """), {"id": q.evidence_id})
            if topic != q.topic:
                raise ValueError("Adapted question is missing matching course evidence")
    db.execute(text("""
        INSERT INTO public_question_banks (version, sha256, payload)
        VALUES (:version, :digest, CAST(:payload AS jsonb))
    """), {"version": bank.version, "digest": digest, "payload": payload})
    return len(bank.questions)


if __name__ == "__main__":
    from app.config import Settings
    from app.db import make_engine

    bank = PublicBank.model_validate_json((ROOT / "datasets/public-course-bank.json").read_bytes())
    with Session(make_engine(Settings())) as db, db.begin():
        count = import_public_bank(db, bank)
    print(f"Imported {count} public course exercises; local human review remains pending.")
