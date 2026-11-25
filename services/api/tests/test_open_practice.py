import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session
from test_learning import ORIGIN, login, post, submit

from app.main import create_app


@pytest.fixture
def open_settings(practice_settings):
    from app.open_bank import import_open_bank, load_open_bank
    app = create_app(practice_settings)
    with Session(app.state.engine) as db, db.begin():
        assert app.state.engine.url.database == "learnmate_test"
        db.execute(text("DELETE FROM open_question_banks"))
        import_open_bank(db, load_open_bank())
    return practice_settings


def test_open_directory_bounded_practice_and_no_answer_leak(open_settings):
    with TestClient(create_app(open_settings), base_url=ORIGIN) as client:
        assert client.get("/api/open-bank").status_code == 401
        login(client, "student-a")
        directory = client.get("/api/open-bank")
        assert directory.status_code == 200, directory.text
        assert directory.json()["total"] >= 1000
        skill = next(s for s in directory.json()["skills"] if s["id"] == "tokenization")
        started = post(client, "/api/sessions", topic=skill["topic"], source="open_bank", skill=skill["id"], kind="mcq")
        assert started.status_code == 201, started.text
        state = started.json()
        assert 1 <= state["total"] <= 10 and state["source"] == "open_bank"
        assert state["question"]["origin"]["language"] == "en"
        assert "correct_option" not in state["question"] and "explanation" not in state["question"]
        assert post(client, "/api/sessions", topic=skill["topic"], source="open_bank", skill=skill["id"], kind="mcq").json()["id"] == state["id"]
        from app.open_bank import load_open_bank
        keys = {q.id: q.correct_option for q in load_open_bank().questions}
        question = state["question"]
        while question:
            question = submit(client, state["id"], question["id"], keys[question["id"]]).json()["next_question"]
        report = client.get("/api/sessions/" + state["id"] + "/summary")
        assert report.status_code == 200, report.text
        assert report.json()["accuracy"] == 100
        login(client, "student-b")
        assert client.get("/api/sessions/" + state["id"]).status_code == 404
        assert post(client, "/api/sessions", topic=skill["topic"], source="open_bank", skill=skill["id"], kind="short_answer").status_code == 422


def test_open_bank_freezes_versions_and_teaching_overlap(open_settings):
    from app.course import ROOT
    from app.open_bank import import_open_bank, load_open_bank
    from app.teaching_evaluation import TeachingDataset, import_teaching
    bank = load_open_bank()
    app = create_app(open_settings)
    with Session(app.state.engine) as db, db.begin():
        assert import_open_bank(db, bank) == 0
        changed = bank.model_copy(deep=True)
        changed.questions[0].prompt.en = "changed"
        with pytest.raises(ValueError):
            import_open_bank(db, changed)
        data = TeachingDataset.model_validate_json((ROOT / "datasets/teaching.synthetic.json").read_bytes())
        data.version = "synthetic-open-overlap"
        data.items[0].input.question.prompt.en = bank.questions[0].prompt.en
        with pytest.raises(ValueError, match="overlap|practice|learning"):
            import_teaching(db, data)
