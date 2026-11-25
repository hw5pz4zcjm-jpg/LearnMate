"""Explainable retrieval of a different, unseen question in the same fine skill."""

import re
from functools import lru_cache
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from app.open_bank import OPEN_VERSION, OpenQuestion, stem_key
from app.question_bank import LocalizedContent, PracticeQuestion

MODULE_SKILLS = {
    "token-vocabulary": "tokenization", "tokenization-tradeoffs": "tokenization",
    "encoding-decoding": "tokenization", "tasks-labels": "classification",
    "sentence-pairs": "nlp-tasks", "representations-heads": "transformers",
    "batches-training": "training", "validation-protocol": "ml-basics",
    "predictions-logits": "logistic-regression", "metrics-comparison": "metrics",
}
# Narrow course concepts must not drift into other tasks in a larger source skill.
CORE_FACETS = {
    **{qid: ("nlp-tasks", ("paraphras", "mrpc", "sentence pair", "sentence-pair"))
       for qid in ("mrpc-label", "mrpc-not-equivalent", "label-meaning", "pair-input", "pair-preprocess", "hf-c3-q3")},
    "type-id": ("nlp-tasks", ("sentence pair", "sentence-pair", "token_type", "segment")),
    "glue-benchmark": ("nlp-tasks", ("glue", "benchmark")),
    "dataset-splits": ("ml-basics", ("validation", "training set", "test set", "train/test")),
    "dynamic-padding": ("training", ("padding", "collat", "batch length", "batch size")),
    "padding-explain": ("training", ("padding", "collat", "batch length")),
}
STOP = set("the a an is are was were be been to of in on for and or not this that it its as with from by can will would should could which what when how you your we our they their only also more than does do each all one two same different use using used correct incorrect answer question option means".split())
LEVELS = {"foundation": 0, "standard": 1, "advanced": 2}


class Recommendation(BaseModel):
    status: Literal["available", "exhausted", "unsupported"]
    question_id: str | None = None
    version: str = OPEN_VERSION
    prompt: LocalizedContent | None = None
    skill: str | None = None
    skill_title: str | None = None
    diagnosis: LocalizedContent | None = None
    match_basis: Literal["option_explanation", "same_skill", "none"] = "none"
    matched_terms: list[str] = []
    resume_session_id: UUID | None = None


@lru_cache(maxsize=1)
def course_skills() -> dict[str, str]:
    from app.curriculum import load_catalog
    return {qid: MODULE_SKILLS[m.id] for m in load_catalog().modules for qid in m.question_ids}


def question_skill(question: PracticeQuestion) -> str | None:
    if isinstance(question, OpenQuestion):
        return question.skill
    return CORE_FACETS[question.id][0] if question.id in CORE_FACETS else course_skills().get(question.id)


def keywords(value: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z-]{2,}", value.casefold()) if w not in STOP}


def eligible_questions(original: PracticeQuestion, candidates: list[PracticeQuestion], seen_ids: set[str],
                       seen_stems: set[str]) -> list[PracticeQuestion]:
    skill = question_skill(original)
    original_stem = stem_key(original.prompt.en)
    choices = [q for q in candidates if question_skill(q) == skill and q.kind == original.kind and q.id != original.id
               and q.id not in seen_ids and stem_key(q.prompt.en) not in seen_stems
               and stem_key(q.prompt.en) != original_stem]
    if original.id in CORE_FACETS:
        facets = CORE_FACETS[original.id][1]
        choices = [q for q in choices if any(term in (q.prompt.en + " " + q.explanation.en).casefold() for term in facets)]
    return choices


def choose_recommendation(original: PracticeQuestion, answer: str, candidates: list[OpenQuestion],
                          seen_ids: set[str], seen_stems: set[str]) -> Recommendation:
    skill = question_skill(original)
    why = original.option_explanations.get(answer)
    diagnosis = LocalizedContent.model_validate(why.model_dump()) if why else None
    if original.kind != "mcq" or skill is None:
        return Recommendation(status="unsupported", diagnosis=diagnosis)
    query = keywords(why.en) if why else set()
    choices = eligible_questions(original, candidates, seen_ids, seen_stems)
    if not choices:
        return Recommendation(status="exhausted", skill=skill, diagnosis=diagnosis)
    def overlap(q):
        return query & keywords(q.prompt.en + " " + q.explanation.en)
    selected = min(choices, key=lambda q: (-len(overlap(q)), abs(LEVELS[q.difficulty] - LEVELS[original.difficulty]), q.id))
    matched = sorted(overlap(selected))
    return Recommendation(status="available", question_id=selected.id, prompt=LocalizedContent.model_validate(selected.prompt.model_dump()),
                          skill=skill, skill_title=selected.skill_title, diagnosis=diagnosis,
                          match_basis="option_explanation" if matched else "same_skill", matched_terms=matched[:8])
