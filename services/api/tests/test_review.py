import json
from pathlib import Path
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.evaluation_data import ROOT

BASE = "/api/teacher/question-review"
ORIGIN = {"Origin": "http://127.0.0.1:3100"}


def login(client, handle):
    assert client.post("/api/auth/demo-login", headers=ORIGIN, json={"handle": handle}).status_code == 200


def test_human_review_gate_and_frozen_publication(client, engine, tmp_path: Path, monkeypatch):
    assert client.get(BASE).status_code == 401
    login(client, "student-a")
    assert client.get(BASE).status_code == 403
    assert client.post(BASE + "/publish", headers=ORIGIN, json={"version": "draft"}).status_code == 403
    login(client, "teacher")

    draft = json.loads((ROOT / "datasets/question-bank.draft.json").read_text(encoding="utf-8"))
    version = "review-check-" + uuid4().hex[:10]
    draft["version"] = version
    path = tmp_path / "review.json"
    path.write_text(json.dumps(draft), encoding="utf-8")
    monkeypatch.setattr("app.review_routes.DRAFT_PATH", path)

    def state():
        response = client.get(BASE)
        assert response.status_code == 200, response.text
        return response.json()

    def record(item, reviewer, decision="approved", note=""):
        return client.put(
            BASE + "/" + item["id"], headers=ORIGIN,
            json={"version": version, "digest": item["digest"], "reviewer": reviewer,
                  "decision": decision, "note": note},
        )

    def publish():
        return client.post(BASE + "/publish", headers=ORIGIN, json={"version": version})

    try:
        initial = state()
        assert initial["total"] == 30 and initial["approved"] == 0
        assert publish().status_code == 409

        first = initial["items"][0]
        assert record(first, "First reviewer").status_code == 200
        assert state()["approved"] == 1
        draft["questions"][0]["prompt"]["en"] += " Revised wording."
        path.write_text(json.dumps(draft), encoding="utf-8")
        assert state()["approved"] == 0
        assert record(first, "First reviewer").status_code == 409

        for item in state()["items"]:
            assert record(item, "First reviewer").status_code == 200
        assert state()["approved"] == 30
        assert publish().status_code == 409

        current = state()["items"][0]
        assert record(current, "Ｆirst  reviewer").status_code == 200
        assert state()["double_checked"] == 0
        assert record(current, "Second reviewer", "needs_changes", "Clarify the wording.").status_code == 200
        assert state()["approved"] == 29
        assert publish().status_code == 409
        assert record(current, "Second reviewer").status_code == 200
        assert state()["double_checked"] == 1 and state()["can_publish"]

        response = publish()
        assert response.status_code == 200, response.text
        assert response.json()["published_count"] == 30
        assert publish().json()["published_count"] == 30
        assert record(current, "Third reviewer").status_code == 409
        login(client, "student-a")
        questions = client.get("/api/topics/preprocessing/questions").json()
        assert questions and all(item["version"] == version for item in questions)
        assert all("reviews" not in item and "correct_option" not in item for item in questions)
    finally:
        with Session(engine) as db, db.begin():
            for table in ("questions", "question_banks"):
                db.execute(text(f"DELETE FROM {table} WHERE version = :version"), {"version": version})
            if db.scalar(text("SELECT to_regclass('public.question_reviews')")):
                db.execute(text("DELETE FROM question_reviews WHERE version = :version"), {"version": version})
