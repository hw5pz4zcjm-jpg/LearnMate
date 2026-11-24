from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.main import create_app
from app.seed import DEMO_ACCOUNTS

ORIGIN = "http://127.0.0.1:3100"


@pytest.fixture
def practice_settings(settings, engine):
    with Session(engine) as db, db.begin():
        db.execute(text("DELETE FROM learning_sessions WHERE user_id = ANY(:users)"), {
            "users": [DEMO_ACCOUNTS["student-a"][0], DEMO_ACCOUNTS["student-b"][0]],
        })
    return settings.model_copy(update={"test_practice_enabled": True})


def login(client, handle):
    response = client.post("/api/auth/demo-login", headers={"Origin": ORIGIN}, json={"handle": handle})
    assert response.status_code == 200


def post(client, path, **payload):
    return client.post(path, json=payload, headers={"Origin": ORIGIN})


def submit(client, session, question, answer, key=None):
    return post(client, "/api/attempts", session_id=session, question_id=question, answer=answer,
                idempotency_key=str(key or uuid4()))


def test_adaptive_practice_is_private_idempotent_and_persistent(practice_settings):
    with TestClient(create_app(practice_settings), base_url=ORIGIN) as a:
        login(a, "student-a")
        started = post(a, "/api/sessions", topic="preprocessing", locale="en", use_test=True)
        assert started.status_code == 201
        state = started.json()
        session = state["id"]
        first = state["question"]
        assert state["is_test"] and first["id"] == "test-prep-word"
        assert "correct_option" not in first and "rubric" not in first
        key = uuid4()
        result = submit(a, session, first["id"], "b", key)
        assert result.status_code == 200, result.text
        attempt = result.json()
        assert attempt["error_label"] == "concept_confusion"
        assert attempt["next_action"] == "similar"
        assert submit(a, session, first["id"], "b", key).json() == attempt
        assert submit(a, session, first["id"], "a", key).status_code == 409
        after = submit(a, session, attempt["next_question"]["id"], "b").json()
        assert after["next_action"] == "foundation"
        assert after["next_question"]["difficulty"] == "foundation"
        assert after["trace"] == ["intake", "retriever", "grader", "diagnostician", "planner", "explainer"]
        cookie = a.cookies["learnmate_session"]

    with TestClient(create_app(practice_settings), base_url=ORIGIN) as recovered:
        recovered.cookies.set("learnmate_session", cookie)
        restored = recovered.get("/api/sessions/" + session).json()
        assert restored["question"]["id"] == after["next_question"]["id"]
        history = recovered.get("/api/students/me/practice-history").json()
        assert len(history) == 2
        assert history[0]["result"]["question_prompt"]["en"]
        assert history[0]["result"]["submitted_option"]["en"]
        assert len(recovered.get("/api/students/me/progress").json()["attempts"]) == 2
        assert all(item["is_test"] for item in history)

    with TestClient(create_app(practice_settings), base_url=ORIGIN) as b:
        login(b, "student-b")
        assert b.get("/api/sessions/" + session).status_code == 404
        assert post(b, f"/api/sessions/{session}/hint", question_id=after["next_question"]["id"]).status_code == 404
        assert submit(b, session, after["next_question"]["id"], "a").status_code == 404
        assert b.get("/api/students/me/practice-history").json() == []


def test_correct_advances_and_short_answer_uses_rubric(practice_settings):
    with TestClient(create_app(practice_settings), base_url=ORIGIN) as client:
        login(client, "student-a")
        state = post(client, "/api/sessions", topic="evaluation", locale="en", use_test=True).json()
        attempt = submit(client, state["id"], state["question"]["id"], "a").json()
        assert attempt["correct"] and attempt["mastery"] > 0 and attempt["next_action"] == "advance"
        question = attempt["next_question"]
        assert question["kind"] == "short_answer"
        hint = post(client, f"/api/sessions/{state['id']}/hint", question_id=question["id"])
        assert hint.json()["hints"] == 1
        answer = "Compare predicted classes with ground truth labels to compute accuracy."
        scored = submit(client, state["id"], question["id"], answer).json()
        assert scored["criteria"] and scored["score"] == 100 and scored["mode"] == "DEMO"


def test_explicit_types_stay_separate_and_resume(practice_settings):
    with TestClient(create_app(practice_settings), base_url=ORIGIN) as client:
        login(client, "student-a")
        mcq = post(client, "/api/sessions", topic="evaluation", kind="mcq", use_test=True).json()
        short = post(client, "/api/sessions", topic="evaluation", kind="short_answer", use_test=True).json()
        assert mcq["id"] != short["id"]
        assert mcq["kind"] == "mcq" and short["kind"] == "short_answer"
        current = mcq["question"]
        for _ in range(3):
            assert current["kind"] == "mcq"
            result = submit(client, mcq["id"], current["id"], "a").json()
            current = result["next_question"]
            if current is None:
                break
        assert current is None
        restored = client.get("/api/sessions/" + short["id"]).json()
        assert restored["question"]["kind"] == "short_answer"
        resumed = post(client, "/api/sessions", topic="evaluation", kind="short_answer", use_test=True).json()
        assert resumed["id"] == short["id"]
        result = submit(client, short["id"], restored["question"]["id"],
                        "predicted classes compared against ground truth labels").json()
        assert result["next_question"] is None
