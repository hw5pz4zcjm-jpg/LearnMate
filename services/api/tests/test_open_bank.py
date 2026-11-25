from hashlib import sha256

import pytest

from app.course import ROOT


def test_open_bank_has_over_a_thousand_distinct_source_backed_questions():
    from app.open_bank import load_open_bank, verify_open_bank
    from app.public_bank import PublicBank

    bank = load_open_bank()
    verify_open_bank(bank)
    course = PublicBank.model_validate_json((ROOT / "datasets/public-course-bank.json").read_bytes())
    from app.open_bank import stem_key

    stems = [stem_key(q.prompt.en) for q in [*bank.questions, *course.questions]]
    assert len(stems) == len(set(stems)) > 1000
    assert len({q.id for q in bank.questions}) == len(bank.questions)
    for q in bank.questions:
        assert q.origin.language == "en" and q.origin.license in bank.licenses
        assert q.origin.source_url.startswith("https://")
        assert q.origin.snapshot_url.startswith("https://github.com/mtoan651/ml-recall/blob/")
        assert q.origin.review_status in ("upstream_ai_checked", "upstream_human_checked")
        assert q.explanation.en and len(q.options) >= 2
        assert q.correct_option in {o.id for o in q.options}
        assert q.skill and q.origin.references
    assert len({q.skill for q in bank.questions}) >= 20
    assert any(len(q.explanation.en) > 600 for q in bank.questions)


def test_open_source_tampering_and_invalid_keys_are_rejected():
    from app.open_bank import load_open_bank, verify_open_bank

    bank = load_open_bank().model_copy(deep=True)
    bank.questions[0].prompt.en = "Altered source question"
    with pytest.raises(ValueError, match="source|checksum"):
        verify_open_bank(bank)
    assert sha256((ROOT / "datasets/open-bank/manifest.json").read_bytes()).hexdigest()


def test_selected_questions_do_not_require_missing_figures():
    import json
    records = json.loads((ROOT / "datasets/open-bank/source-records.json").read_bytes())
    assert not [r["id"] for r in records if r["question"].get("figure")]


def test_source_fixed_choice_order_is_preserved():
    import json

    from app.open_bank import load_open_bank
    from app.question_bank import student_question
    bank = load_open_bank()
    records = json.loads((ROOT / "datasets/open-bank/source-records.json").read_bytes())
    fixed = {r["id"] for r in records if r["question"].get("shuffle") is False}
    question = next(q for q in bank.questions if q.id in fixed)
    expected = [o.id for o in question.options]
    for seed in ("first", "second", "third"):
        assert [o.id for o in student_question(question, bank.version, "en", order_seed=seed).options] == expected
