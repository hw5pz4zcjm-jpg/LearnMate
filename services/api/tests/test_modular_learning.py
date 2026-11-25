import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session
from test_content import indexed as indexed_course
from test_learning import ORIGIN, login, post, submit

from app.main import create_app

indexed = indexed_course


@pytest.fixture
def learning(practice_settings, indexed):  # noqa: F811
    from app.curriculum import bank_for, load_catalog, register_catalog
    from app.public_bank import import_public_bank

    app = create_app(practice_settings)
    with Session(app.state.engine) as db, db.begin():
        db.execute(text("DELETE FROM module_readings"))
        catalog = load_catalog()
        import_public_bank(db, bank_for(catalog))
        register_catalog(db, catalog)
    return practice_settings


def test_module_reading_is_private_idempotent_and_bilingual(learning):
    with TestClient(create_app(learning), base_url=ORIGIN) as client:
        path = "/api/learning/modules/token-vocabulary"
        assert client.get(path).status_code == 401
        login(client, "student-a")
        lesson = client.get(path).json()
        assert lesson["title"] == "词元、词表与输入 ID"
        assert not lesson["progress"]["reading_done"]
        assert "vocabulary" in lesson["markdown"] and lesson["sources"]
        result = post(client, path + "/read", curriculum_version=lesson["version"])
        assert result.status_code == 200
        assert post(client, path + "/read", curriculum_version=lesson["version"]).json() == result.json()
        assert client.get(path + "?locale=en").json()["progress"]["reading_done"]
        login(client, "student-b")
        assert not client.get(path).json()["progress"]["reading_done"]
        login(client, "teacher")
        assert client.get(path).status_code == 200
        assert post(client, path + "/read", curriculum_version=lesson["version"]).status_code == 403


def test_module_quiz_stays_scoped_and_subset_does_not_replace_full_score(learning):
    with TestClient(create_app(learning), base_url=ORIGIN) as client:
        login(client, "student-a")
        path = "/api/learning/modules/token-vocabulary"
        lesson = client.get(path).json()
        post(client, path + "/read", curriculum_version=lesson["version"])
        started = post(client, "/api/sessions", topic="preprocessing", kind="mcq",
                       module_id="token-vocabulary", curriculum_version=lesson["version"])
        assert started.status_code == 201, started.text
        state = started.json()
        assert state["module_id"] == "token-vocabulary" and state["total"] == 3
        from app.curriculum import bank_for, load_catalog

        keys = {q.id: q.correct_option for q in bank_for(load_catalog()).questions}
        question, seen = state["question"], []
        while question:
            seen.append(question["id"])
            answer = keys[question["id"]] if len(seen) <= 2 else next(o["id"] for o in question["options"] if o["id"] != keys[question["id"]])
            question = submit(client, state["id"], question["id"], answer).json()["next_question"]
        assert set(seen) == {"token-ids", "unknown-token", "hf-c2-q1"}
        report = client.get("/api/sessions/" + state["id"] + "/summary").json()
        assert report["module_id"] == "token-vocabulary" and "/modules/token-vocabulary" in report["learning_url"]
        assert all("/modules/token-vocabulary" in item["learning_url"] for item in report["items"])
        knowledge_before = client.get("/api/students/me/knowledge").json()["states"]
        retry = post(client, "/api/sessions/" + state["id"] + "/retry").json()
        assert retry["module_id"] == state["module_id"] and retry["total"] == 1
        question = retry["question"]
        while question:
            question = submit(client, retry["id"], question["id"], keys[question["id"]]).json()["next_question"]
        after = client.get(path).json()["progress"]
        assert after["assessment_score"] == 66.7 and not after["passed"]
        knowledge_after = client.get("/api/students/me/knowledge").json()["states"]
        assert knowledge_after[0]["independent_count"] == knowledge_before[0]["independent_count"]
        assert knowledge_after[0]["mastery"] == knowledge_before[0]["mastery"]
        assert knowledge_after[0]["repeat_count"] == knowledge_before[0]["repeat_count"] + 1
        assert after["reading_done"]
        assert post(client, "/api/sessions", topic="evaluation", kind="mcq",
                    module_id="token-vocabulary").status_code == 422


def test_module_practice_resumes_and_curriculum_version_is_frozen(learning):
    from app.curriculum import load_catalog, register_catalog

    with TestClient(create_app(learning), base_url=ORIGIN) as client:
        login(client, "student-a")
        state = post(client, "/api/sessions", topic="classification", kind="mcq", module_id="sentence-pairs").json()
        result = submit(client, state["id"], state["question"]["id"], state["question"]["options"][0]["id"]).json()
        resumed = post(client, "/api/sessions", topic="classification", kind="mcq", module_id="sentence-pairs").json()
        assert resumed["id"] == state["id"] and resumed["question"]["id"] == result["next_question"]["id"]
        assert resumed["module_id"] == "sentence-pairs"
        changed = load_catalog().model_copy(deep=True)
        changed.modules[0].title.en = "Changed title in the same version"
        with Session(client.app.state.engine) as db, pytest.raises(ValueError, match="frozen"):
            register_catalog(db, changed)
