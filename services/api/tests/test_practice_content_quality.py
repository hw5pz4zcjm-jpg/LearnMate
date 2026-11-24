import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_content import indexed as course_index
from test_learning import ORIGIN, login, post

from app.course import ROOT
from app.main import create_app

indexed = pytest.fixture(name="indexed")(course_index.__wrapped__)


def test_every_fixture_has_specific_feedback_and_pinned_sources(practice_settings, indexed):
    from app.practice import question_evidence
    from app.practice_fixtures import FIXTURES

    with Session(create_app(practice_settings).state.engine) as db:
        for questions in FIXTURES.values():
            for q in questions:
                assert q.explanation and q.hint, q.id
                for locale in ("en", "zh"):
                    evidence = question_evidence(db, q, locale)
                    assert evidence and all(e.locale == locale for e in evidence), (q.id, locale)
                    if q.id == "test-eval-prediction":
                        assert "85.78" not in evidence[0].body
                        assert ("labels" if locale == "en" else "标签") in evidence[0].body


def test_public_catalog_is_usable_without_faking_local_review(practice_settings, indexed):
    from app.public_bank import PublicBank, import_public_bank

    bank = PublicBank.model_validate_json((ROOT / "datasets/public-course-bank.json").read_bytes())
    assert len(bank.questions) == 43
    assert sum(q.source_kind == "upstream_quiz" for q in bank.questions) == 13
    assert bank.local_review == "pending"
    for q in bank.questions:
        assert q.explanation and q.hint and q.source_urls
        if q.kind == "mcq":
            assert q.correct_option in {o.id for o in q.options}
        if q.source_kind == "upstream_quiz":
            assert set(q.option_explanations) == {o.id for o in q.options}
    with TestClient(create_app(practice_settings), base_url=ORIGIN) as client:
        login(client, "student-a")
        with Session(client.app.state.engine) as db, db.begin():
            assert import_public_bank(db, bank) in (0, 43)
            assert import_public_bank(db, bank) == 0
            changed = bank.model_copy(deep=True)
            changed.questions[0].hint.en = "Changed hint in an already frozen version."
            with pytest.raises(ValueError, match="frozen"):
                import_public_bank(db, changed)
        normal = post(client, "/api/sessions", topic="evaluation", kind="mcq")
        assert normal.status_code == 201, normal.text
        assert normal.json()["kind"] == "mcq"
        assert post(client, "/api/sessions", topic="evaluation").status_code == 201
        state = post(client, "/api/sessions", topic="evaluation", kind="mcq", source="public_course").json()
        assert not state["is_test"] and state["source"] == "public_course"
        assert state["total"] == 8
        question = state["question"]
        assert "explanation" not in question and "correct_option" not in question
        hint = post(client, "/api/sessions/" + state["id"] + "/hint", question_id=question["id"]).json()
        assert hint["text"]["zh"] and "correct_option" not in json.dumps(hint)
        original = post(client, "/api/sessions", topic="preprocessing", kind="mcq", source="public_course").json()
        original_hint = post(client, "/api/sessions/" + original["id"] + "/hint",
                             question_id=original["question"]["id"]).json()
        assert original_hint["evidence"] == []
        recovered = client.get("/api/sessions/" + original["id"]).json()
        assert recovered["hint_evidence"] == [] and recovered["hint_text"] == original_hint["text"]
        from app.teaching_evaluation import TeachingDataset, import_teaching

        evaluation = TeachingDataset.model_validate_json((ROOT / "datasets/teaching.synthetic.json").read_bytes())
        evaluation.items[0].input.question = bank.questions[0]
        evaluation.items[0].input.answer = bank.questions[0].correct_option
        with Session(client.app.state.engine) as db, pytest.raises(ValueError, match="learning bank"):
            import_teaching(db, evaluation)
