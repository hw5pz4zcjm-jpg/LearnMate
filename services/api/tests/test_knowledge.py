import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session
from test_learning import ORIGIN, login, post, submit
from test_open_practice import open_settings  # noqa: F401

from app.main import create_app


def test_bkt_uses_guessing_and_keeps_unassisted_observations_distinct():
    from app.knowledge import bkt_update
    assert 0 < bkt_update(0.2, False, 4) < 0.2 < bkt_update(0.2, True, 4) < 1
    assert bkt_update(0.2, True, 2) < bkt_update(0.2, True, 4)
    with pytest.raises(ValueError):
        bkt_update(0.2, True, 0)


def test_observation_is_private_idempotent_and_hints_are_not_mastery_evidence(open_settings):  # noqa: F811
    from app.knowledge import backfill, snapshot
    from app.open_bank import load_open_bank

    app = create_app(open_settings)
    with TestClient(app, base_url=ORIGIN) as client:
        login(client, "student-a")
        state = post(client, "/api/sessions", topic="preprocessing", source="open_bank", skill="tokenization", kind="mcq").json()
        keys = {q.id: q.correct_option for q in load_open_bank().questions}
        question = state["question"]
        response = submit(client, state["id"], question["id"], keys[question["id"]])
        assert response.status_code == 200, response.text
        attempt = response.json()
        with Session(app.state.engine) as db:
            user = db.scalar(text("SELECT user_id FROM learning_sessions WHERE id=:id"), {"id": state["id"]})
            first = snapshot(db, user, "tokenization")
            assert first.independent_count == 1 and first.practice_count == 1
            assert first.mastery > 0.2 and first.calibrated is False
        question = attempt["next_question"]
        post(client, "/api/sessions/" + state["id"] + "/hint", question_id=question["id"])
        assert submit(client, state["id"], question["id"], keys[question["id"]]).status_code == 200
        with Session(app.state.engine) as db:
            second = snapshot(db, user, "tokenization")
            assert second.mastery == first.mastery
            assert second.independent_count == 1 and second.assisted_count == 1
        with Session(app.state.engine) as db, db.begin():
            assert app.state.engine.url.database == "learnmate_test"
            db.execute(text("DELETE FROM knowledge_observations WHERE user_id=:u"), {"u": user})
            db.execute(text("DELETE FROM knowledge_states WHERE user_id=:u"), {"u": user})
            assert backfill(db, user_id=user) == 2
            assert backfill(db, user_id=user) == 0
            restored = snapshot(db, user, "tokenization")
            assert restored.mastery == second.mastery and restored.practice_count == 2
        login(client, "student-b")
        with Session(app.state.engine) as db:
            from app.seed import DEMO_ACCOUNTS
            assert snapshot(db, DEMO_ACCOUNTS["student-b"][0], "tokenization").independent_count == 0


def test_late_historical_import_replays_in_real_time_order(open_settings):  # noqa: F811
    from app.knowledge import PRIOR, backfill, bkt_update, observe, snapshot
    from app.open_bank import load_open_bank
    bank = load_open_bank()
    questions = {q.id: q for q in bank.questions}
    app = create_app(open_settings)
    with TestClient(app, base_url=ORIGIN) as client:
        login(client, "student-a")
        state = post(client, "/api/sessions", topic="preprocessing", source="open_bank", skill="tokenization", kind="mcq").json()
        first = state["question"]
        wrong = next(o["id"] for o in first["options"] if o["id"] != questions[first["id"]].correct_option)
        later = submit(client, state["id"], first["id"], wrong).json()["next_question"]
        assert submit(client, state["id"], later["id"], questions[later["id"]].correct_option).status_code == 200
        with Session(app.state.engine) as db, db.begin():
            assert app.state.engine.url.database == "learnmate_test"
            rows = db.execute(text("SELECT id,user_id,question_id,created_at FROM attempts WHERE session_id=:s ORDER BY created_at,id"), {"s": state["id"]}).mappings().all()
            user = rows[0]["user_id"]
            db.execute(text("DELETE FROM knowledge_observations WHERE user_id=:u"), {"u": user})
            db.execute(text("DELETE FROM knowledge_states WHERE user_id=:u"), {"u": user})
            # Simulate an older pre-upgrade attempt plus a newer already observed live attempt.
            row = rows[1]
            observe(db, user, questions[row["question_id"]], row["id"], True, 0, row["created_at"])
            expected = bkt_update(bkt_update(PRIOR, False, len(questions[first["id"]].options)), True, len(questions[later["id"]].options))
            assert backfill(db, user_id=user) == 1
            assert snapshot(db, user, "tokenization").mastery == expected
            assert snapshot(db, user, "tokenization").independent_count == 2
            assert backfill(db, user_id=user) == 0
