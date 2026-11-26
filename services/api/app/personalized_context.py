"""Owned learner context and a small, source-checked candidate set."""

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.curriculum import bank_for, load_catalog, module_url
from app.knowledge import Preferences, snapshot
from app.open_bank import OpenQuestion, stem_key, stored_open_bank
from app.personalized_graph import Candidate, Retrieval, StudentContext
from app.practice import question_evidence
from app.question_bank import Locale, PracticeQuestion
from app.remediation import MODULE_SKILLS, eligible_questions, keywords, question_skill


def learner_context(db: Session, user_id: UUID, question: PracticeQuestion, answer: str,
                    correct: bool, prefs: Preferences, reason: str, *, score: int = 0, hints: int = 0) -> StudentContext:
    skill = question_skill(question) or question.concept_id
    why = question.option_explanations.get(answer)
    return StudentContext(
        student=snapshot(db, user_id, skill), preferences=prefs, question_id=question.id,
        question=question.prompt.en, difficulty=question.difficulty, correct=correct,
        selected_explanation=why.en if why else "", student_reason=reason, score=score, hints_used=hints,
        correct_explanation=question.explanation.en[:1000] if question.explanation else "",
    )


def retrieve_context(db: Session, user_id: UUID, original: PracticeQuestion,
                     context: StudentContext, locale: Locale, *, answer_review_url: str | None = None) -> Retrieval:
    catalog = load_catalog()
    pool: list[tuple[PracticeQuestion, str]] = []
    if db.scalar(text("SELECT 1 FROM public_question_banks WHERE version=:v"), {"v": catalog.question_bank_version}):
        pool.extend((q, catalog.question_bank_version) for q in bank_for(catalog).questions)
    if context.preferences.allow_english:
        try:
            bank = stored_open_bank(db)
            pool.extend((q, bank.version) for q in bank.questions)
        except ValueError:
            pass
    records = db.execute(text("""
        SELECT a.question_id,a.result->'question_prompt'->>'en' AS prompt
        FROM attempts a JOIN learning_sessions s ON s.id=a.session_id WHERE s.user_id=:u
    """), {"u": user_id}).mappings().all()
    seen = {r["question_id"] for r in records}
    seen.update(db.scalars(text("SELECT question_id FROM learning_sessions WHERE user_id=:u AND question_id IS NOT NULL"),
                          {"u": user_id}))
    stems = {stem_key(r["prompt"]) for r in records if r["prompt"]}
    eligible = eligible_questions(original, [q for q, _v in pool], seen, stems)
    versions = {q.id: version for q, version in pool}
    query = keywords(context.selected_explanation + " " + context.student_reason)
    ordered = sorted(eligible, key=lambda q: (-len(query & keywords(q.prompt.en + " " + (q.explanation.en if q.explanation else ""))), q.id))
    # Offer several difficulty levels; the model chooses the teaching action.
    selected = []
    for difficulty in ("foundation", "standard", "advanced"):
        match = next((q for q in ordered if q.difficulty == difficulty), None)
        if match:
            selected.append(match)
    selected.extend(q for q in ordered if q.id not in {s.id for s in selected})
    unique, candidates = set(), []
    for q in selected:
        key = stem_key(q.prompt.en)
        if key in unique:
            continue
        unique.add(key)
        candidates.append(Candidate(id=q.id, version=versions[q.id], topic=q.topic,
                                    difficulty=q.difficulty, prompt=getattr(q.prompt, locale),
                                    language="en" if isinstance(q, OpenQuestion) else "bilingual", kind=q.kind))
        if len(candidates) == 5:
            break
    module = next((m for m in catalog.modules if original.id in m.question_ids), None)
    if module is None:
        module = next((m for m in catalog.modules if MODULE_SKILLS[m.id] == context.student.skill), None)
    lesson, foundation = None, None
    if module:
        lesson = module_url(module, catalog.version) + "#lesson"
        prerequisite = next((m for m in catalog.modules if module.prerequisites and m.id == module.prerequisites[-1]), module)
        foundation = module_url(prerequisite, catalog.version) + "#lesson"
    return Retrieval(candidates=candidates, evidence=question_evidence(db, original, locale)[:3],
                     lesson_url=lesson, foundation_url=foundation, answer_review_url=answer_review_url)
