"""Uncalibrated Bayesian knowledge estimates from distinct unassisted MCQs."""

from datetime import datetime, timezone
from hashlib import sha256
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.open_bank import stem_key
from app.question_bank import PracticeQuestion
from app.remediation import question_skill

PARAMETER_VERSION = "bkt-assumptions-v1"
PRIOR, LEARN, SLIP = 0.2, 0.12, 0.1


class KnowledgeState(BaseModel):
    skill: str
    mastery: float = PRIOR
    practice_count: int = 0
    independent_count: int = 0
    independent_correct: int = 0
    assisted_count: int = 0
    repeat_count: int = 0
    last_seen: datetime | None = None
    parameter_version: str = PARAMETER_VERSION
    calibrated: bool = False


class Preferences(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal: Literal["understand", "exam_review", "practice"] = "understand"
    minutes: int = Field(default=15, ge=5, le=60)
    allow_english: bool = True


def bkt_update(prior: float, correct: bool, option_count: int) -> float:
    if not 0 <= prior <= 1 or not 2 <= option_count <= 8:
        raise ValueError("Invalid BKT input")
    guess = 1 / option_count
    learned = prior * (1 - SLIP if correct else SLIP)
    unlearned = (1 - prior) * (guess if correct else 1 - guess)
    posterior = learned / (learned + unlearned)
    return round(posterior + (1 - posterior) * LEARN, 8)


def snapshot(db: Session, user_id: UUID, skill: str) -> KnowledgeState:
    row = db.execute(text("SELECT * FROM knowledge_states WHERE user_id=:u AND skill=:s"),
                     {"u": user_id, "s": skill}).mappings().first()
    return KnowledgeState.model_validate(row) if row else KnowledgeState(skill=skill)


def preferences(db: Session, user_id: UUID) -> Preferences:
    raw = db.scalar(text("SELECT payload FROM learner_preferences WHERE user_id=:u"), {"u": user_id})
    return Preferences.model_validate(raw) if raw else Preferences()


def observe(db: Session, user_id: UUID, question: PracticeQuestion, attempt_id: UUID,
            correct: bool, hints: int, observed_at: datetime | None = None, *, is_test: bool = False) -> bool:
    db.execute(text("SELECT id FROM users WHERE id=:u FOR UPDATE"), {"u": user_id})
    skill = question_skill(question)
    if is_test or question.kind != "mcq" or skill is None:
        return False
    if db.scalar(text("SELECT 1 FROM knowledge_observations WHERE attempt_id=:id"), {"id": attempt_id}):
        return False
    at = observed_at or datetime.now(timezone.utc)
    params = {"u": user_id, "s": skill}
    db.execute(text("""
        INSERT INTO knowledge_states(user_id,skill,mastery) VALUES (:u,:s,:p)
        ON CONFLICT DO NOTHING
    """), {**params, "p": PRIOR})
    state = db.execute(text("SELECT * FROM knowledge_states WHERE user_id=:u AND skill=:s FOR UPDATE"),
                       params).mappings().one()
    fingerprint = sha256(stem_key(question.prompt.en).encode()).hexdigest()
    repeated = bool(db.scalar(text("""
        SELECT 1 FROM knowledge_observations WHERE user_id=:u AND fingerprint=:fp LIMIT 1
    """), {"u": user_id, "fp": fingerprint}))
    independent = not repeated and hints == 0
    reason = "repeat" if repeated else "hinted" if hints else "independent"
    inserted = db.execute(text("""
        INSERT INTO knowledge_observations(attempt_id,user_id,skill,fingerprint,independent,reason,observed_at)
        VALUES (:id,:u,:s,:fp,:independent,:reason,:at) ON CONFLICT DO NOTHING RETURNING attempt_id
    """), {**params, "id": attempt_id, "fp": fingerprint, "independent": independent, "reason": reason, "at": at}).scalar_one_or_none()
    if inserted is None:
        return False
    mastery = bkt_update(state["mastery"], correct, len(question.options)) if independent else state["mastery"]
    db.execute(text("""
        UPDATE knowledge_states SET mastery=:p, practice_count=practice_count+1,
          independent_count=independent_count+:independent, independent_correct=independent_correct+:correct,
          assisted_count=assisted_count+:hint, repeat_count=repeat_count+:repeat,
          last_seen=GREATEST(last_seen,:at)
        WHERE user_id=:u AND skill=:s
    """), {**params, "p": mastery, "independent": int(independent), "correct": int(independent and correct),
           "hint": int(hints > 0), "repeat": int(repeated), "at": at})
    return True


def backfill(db: Session, user_id: UUID | None = None) -> int:
    from app.practice import bank_questions
    # Only learners with missing eligible observations need replay. Rebuild their
    # derived state from the full timeline, never append old evidence after new.
    users = db.scalars(text("""
        SELECT DISTINCT a.user_id FROM attempts a JOIN learning_sessions s ON s.id=a.session_id
        LEFT JOIN knowledge_observations o ON o.attempt_id=a.id
        WHERE o.attempt_id IS NULL AND NOT coalesce((a.result->>'is_test')::boolean,false)
          AND a.result->>'correct_option' IS NOT NULL
          AND (CAST(:u AS uuid) IS NULL OR a.user_id=CAST(:u AS uuid))
        ORDER BY a.user_id
    """), {"u": user_id}).all()
    cache, count = {}, 0
    for learner in users:
        db.execute(text("SELECT id FROM users WHERE id=:u FOR UPDATE"), {"u": learner})
        existing = set(db.scalars(text("SELECT attempt_id FROM knowledge_observations WHERE user_id=:u"), {"u": learner}))
        rows = db.execute(text("""
            SELECT a.id,a.question_id,a.created_at,a.result,s.bank_version,s.topic
            FROM attempts a JOIN learning_sessions s ON s.id=a.session_id
            WHERE a.user_id=:u AND NOT coalesce((a.result->>'is_test')::boolean,false)
              AND a.result->>'correct_option' IS NOT NULL ORDER BY a.created_at,a.id
        """), {"u": learner}).mappings().all()
        states, seen, observations = {}, set(), []
        for row in rows:
            key = (row["bank_version"], row["topic"])
            if key not in cache:
                cache[key] = {q.id: q for q in bank_questions(db, *key)}
            question = cache[key].get(row["question_id"])
            skill = question_skill(question) if question else None
            if skill is None:
                continue
            state = states.setdefault(skill, KnowledgeState(skill=skill))
            fingerprint = sha256(stem_key(question.prompt.en).encode()).hexdigest()
            repeated = fingerprint in seen
            hints = row["result"].get("hints", 0)
            independent = not repeated and hints == 0
            seen.add(fingerprint)
            state.practice_count += 1
            state.assisted_count += int(hints > 0)
            state.repeat_count += int(repeated)
            if independent:
                state.independent_count += 1
                state.independent_correct += int(row["result"]["correct"])
                state.mastery = bkt_update(state.mastery, row["result"]["correct"], len(question.options))
            state.last_seen = row["created_at"]
            observations.append({"id": row["id"], "u": learner, "s": skill, "fp": fingerprint,
                                 "independent": independent, "reason": "repeat" if repeated else "hinted" if hints else "independent",
                                 "at": row["created_at"]})
            count += int(row["id"] not in existing)
        if observations:
            db.execute(text("""
                INSERT INTO knowledge_observations(attempt_id,user_id,skill,fingerprint,independent,reason,observed_at)
                VALUES (:id,:u,:s,:fp,:independent,:reason,:at)
                ON CONFLICT(attempt_id) DO UPDATE SET skill=excluded.skill,fingerprint=excluded.fingerprint,
                  independent=excluded.independent,reason=excluded.reason,observed_at=excluded.observed_at
            """), observations)
        for state in states.values():
            db.execute(text("""
                INSERT INTO knowledge_states(user_id,skill,mastery,practice_count,independent_count,
                  independent_correct,assisted_count,repeat_count,last_seen)
                VALUES (:u,:skill,:mastery,:practice_count,:independent_count,:independent_correct,:assisted_count,:repeat_count,:last_seen)
                ON CONFLICT(user_id,skill) DO UPDATE SET mastery=excluded.mastery,practice_count=excluded.practice_count,
                  independent_count=excluded.independent_count,independent_correct=excluded.independent_correct,
                  assisted_count=excluded.assisted_count,repeat_count=excluded.repeat_count,last_seen=excluded.last_seen
            """), {"u": learner, **state.model_dump(exclude={"parameter_version", "calibrated"})})
    return count


if __name__ == "__main__":
    from app.config import Settings
    from app.db import make_engine
    with Session(make_engine(Settings())) as db, db.begin():
        count = backfill(db)
    print(f"Imported {count} knowledge observations; BKT parameters remain uncalibrated.")
