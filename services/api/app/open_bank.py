"""Versioned, mixed-license knowledge questions; source language stays explicit."""

import json
import re
from functools import lru_cache
from hashlib import sha256
from unicodedata import normalize

from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.course import ROOT
from app.evaluation_data import normalized
from app.question_bank import PracticeQuestion, Slug

OPEN_VERSION = "open-ml-recall-v3"
OPEN_ROOT = ROOT / "datasets/open-bank"


def stem_key(value: str) -> str:
    return re.sub(r"[^\w]+", "", normalize("NFKC", value).casefold())


class OpenOrigin(BaseModel):
    language: str = "en"
    license: str
    source_id: str
    source_url: str
    snapshot_url: str
    review_status: str
    reviewed_by: str
    references: list[dict[str, str]]


class OpenQuestion(PracticeQuestion):
    skill: Slug
    skill_title: str
    origin: OpenOrigin


class OpenBank(BaseModel):
    version: Slug
    revision: str
    licenses: dict[str, str]
    questions: list[OpenQuestion] = Field(min_length=1000, max_length=2000)


def bank_digest(bank: OpenBank) -> str:
    return sha256(json.dumps(bank.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def verify_open_bank(bank: OpenBank) -> None:
    manifest = json.loads((OPEN_ROOT / "manifest.json").read_bytes())
    if bank_digest(bank) != manifest["canonical_sha256"]:
        raise ValueError("Open source content checksum mismatch")
    records_raw = (OPEN_ROOT / "source-records.json").read_bytes()
    if sha256(records_raw).hexdigest() != manifest["records_sha256"]:
        raise ValueError("Open source record checksum mismatch")
    for path, digest in manifest["license_files"].items():
        raw = (OPEN_ROOT / path).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError("Open license checksum mismatch")
    records = {r["id"]: r for r in json.loads(records_raw)}
    stems, ids = set(), set()
    for q in bank.questions:
        record = records[q.id]
        raw = record["question"]
        options = raw["options"]
        correct = [str(i) for i, option in enumerate(options) if option.get("correct") is True]
        if len(correct) != 1 or correct[0] != q.correct_option:
            raise ValueError("Open source answer key mismatch")
        if q.prompt.en != raw["question"].strip() or q.explanation.en != raw["explanation"].strip():
            raise ValueError("Open source question or explanation mismatch")
        if [o.text.en for o in q.options] != [str(o["text"]).strip() for o in options]:
            raise ValueError("Open source options mismatch")
        if q.origin.license not in bank.licenses or not q.origin.references:
            raise ValueError("Open source attribution missing")
        key = stem_key(q.prompt.en)
        if q.id in ids or key in stems:
            raise ValueError("Duplicate open question")
        ids.add(q.id)
        stems.add(key)


@lru_cache(maxsize=1)
def load_open_bank() -> OpenBank:
    bank = OpenBank.model_validate_json((OPEN_ROOT / "questions.json").read_bytes())
    verify_open_bank(bank)
    return bank


@lru_cache(maxsize=1)
def fixed_order_ids() -> set[str]:
    records = json.loads((OPEN_ROOT / "source-records.json").read_bytes())
    # Historical sessions may include an item excluded from the current bank.
    for path in (OPEN_ROOT / "history").glob("*/source-records.json"):
        records.extend(json.loads(path.read_bytes()))
    return {r["id"] for r in records if r["question"].get("shuffle") is False}


def import_open_bank(db: Session, bank: OpenBank) -> int:
    verify_open_bank(bank)
    payload = bank.model_dump_json()
    digest = bank_digest(bank)
    db.execute(text("LOCK TABLE open_question_banks IN SHARE ROW EXCLUSIVE MODE"))
    existing = db.scalar(text("SELECT sha256 FROM open_question_banks WHERE version=:version"), {"version": bank.version})
    if existing:
        if existing != digest:
            raise ValueError("Open question bank version is frozen")
        return 0
    heldout = db.scalars(text("""
        SELECT i.body FROM evaluation_items i JOIN evaluation_datasets d ON d.version=i.version
        WHERE d.metadata->>'task'='teaching'
    """))
    stems = {normalized(json.loads(body)["question"]["prompt"][loc]) for body in heldout for loc in ("en", "zh")}
    if any(normalized(q.prompt.en) in stems for q in bank.questions):
        raise ValueError("Question reserved for evaluation")
    db.execute(text("""
        INSERT INTO open_question_banks(version,sha256,payload)
        VALUES (:version,:digest,CAST(:payload AS jsonb))
    """), {"version": bank.version, "digest": digest, "payload": payload})
    return len(bank.questions)


def stored_open_bank(db: Session, version: str = OPEN_VERSION) -> OpenBank:
    row = db.execute(text("SELECT payload,sha256 FROM open_question_banks WHERE version=:v"), {"v": version}).mappings().first()
    if row is None:
        raise ValueError("Open question bank is unavailable")
    bank = OpenBank.model_validate(row["payload"])
    if bank_digest(bank) != row["sha256"]:
        raise ValueError("Open question bank checksum mismatch")
    return bank


if __name__ == "__main__":
    from app.config import Settings
    from app.db import make_engine

    with Session(make_engine(Settings())) as db, db.begin():
        count = import_open_bank(db, load_open_bank())
    print(f"Imported {count} open knowledge questions; independent local review pending.")
