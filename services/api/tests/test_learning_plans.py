import json

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session
from test_learning import ORIGIN, login, post, submit
from test_open_practice import open_settings  # noqa: F401

from app.main import create_app
from app.model_gateway import ModelGateway


def completed_round(client):
    from app.open_bank import load_open_bank
    keys = {q.id: q.correct_option for q in load_open_bank().questions}
    state = post(client, "/api/sessions", topic="preprocessing", source="open_bank", skill="tokenization", kind="mcq").json()
    question, first = state["question"], state["question"]["id"]
    while question:
        wrong = next(o["id"] for o in question["options"] if o["id"] != keys[question["id"]])
        question = submit(client, state["id"], question["id"], wrong).json()["next_question"]
    return state["id"], first


def mock_model(calls):
    def generate(self, messages, schema, limit, *, validate, **kwargs):
        data = json.loads(messages[-1]["content"])
        assert data["correct_explanation"]
        calls.append(data)
        candidates = data["candidates"]
        result = schema.model_validate({
            "action": "similar" if candidates else "review",
            "candidate_id": candidates[0]["id"] if candidates else None,
            "reason": {"zh": "依据你已保存的作答记录，检验相同知识点。", "en": "Use a new item in this skill based on the saved practice evidence."},
            "hypothesis": {"zh": "可能需要进一步区分这些概念。", "en": "The concepts may need further differentiation."},
            "evidence_ids": [e["id"] for e in data["evidence"]],
            "self_assessment": {"confidence": "low", "reason": {"en": "The reason is uncertain; try the activity before adding context.", "zh": "错因仍不明确，可以先练习，也可自愿补充。"}},
        })
        return result if validate(result) else None
    return generate


def test_profile_preferences_and_plan_are_private_cached_and_executable(open_settings, monkeypatch):  # noqa: F811
    settings = open_settings.model_copy(update={"model_mode": "LOCAL", "model_name": "functional-test-fixture"})
    app = create_app(settings)
    calls = []
    monkeypatch.setattr(ModelGateway, "json_completion", mock_model(calls))
    with TestClient(app, base_url=ORIGIN) as client:
        assert client.get("/api/students/me/knowledge").status_code == 401
        login(client, "student-a")
        session, anchor = completed_round(client)
        profile = client.get("/api/students/me/knowledge")
        assert profile.status_code == 200, profile.text
        assert profile.json()["states"][0]["independent_count"] == 10
        path = "/api/sessions/" + session + "/learning-plan"
        assert client.get(path).json() is None and not calls
        created = post(client, path, question_id=anchor, student_reason="I guessed.")
        assert created.status_code == 201, created.text
        plan = created.json()
        assert plan["run"]["decision_source"] == "local_model"
        assessment = plan["run"]["recommendation_assessment"]
        assert assessment["confidence"] == "low" and assessment["invite_more_context"]
        assert assessment["probability"] is None and assessment["calibrated"] is False
        assert len(calls) == 1 and calls[0]["student_reason"] == "I guessed."
        assert client.get(path).json()["id"] == plan["id"]
        assert post(client, path, question_id=anchor, student_reason="I guessed.").json()["id"] == plan["id"]
        assert len(calls) == 1
        executed = post(client, "/api/learning-plans/" + plan["id"] + "/execute")
        assert executed.status_code == 200, executed.text
        result = executed.json()
        assert result["session_id"] and "/practice/" in result["url"]
        assert post(client, "/api/learning-plans/" + plan["id"] + "/execute").json() == result
        state = client.get("/api/sessions/" + result["session_id"]).json()
        assert state["total"] == 1 and state["question"]["id"] != anchor
        assert client.get("/api/sessions/" + session + "/summary").json()["accuracy"] == 0
        assert post(client, "/api/students/me/preferences", goal="exam_review", minutes=5, allow_english=False).status_code == 200
        refreshed = post(client, path, question_id=anchor, student_reason="Use Chinese course questions only.").json()
        assert all(c["language"] == "bilingual" for c in refreshed["run"]["retrieval"]["candidates"])
        login(client, "student-b")
        assert client.get("/api/learning-plans/" + plan["id"]).status_code == 404
        assert post(client, "/api/learning-plans/" + plan["id"] + "/execute").status_code == 404
        assert client.get("/api/students/me/knowledge").json()["states"] == []
        assert client.get("/api/students/me/knowledge").json()["preferences"]["goal"] == "understand"
        login(client, "teacher")
        assert client.get("/api/students/me/knowledge").status_code == 403


def test_execution_rejects_a_candidate_answered_since_planning(open_settings, monkeypatch):  # noqa: F811
    from uuid import uuid4

    from app.open_bank import load_open_bank
    settings = open_settings.model_copy(update={"model_mode": "LOCAL", "model_name": "functional-test-fixture"})
    app = create_app(settings)
    monkeypatch.setattr(ModelGateway, "json_completion", mock_model([]))
    with TestClient(app, base_url=ORIGIN) as client:
        login(client, "student-a")
        session, anchor = completed_round(client)
        plan = post(client, "/api/sessions/" + session + "/learning-plan", question_id=anchor).json()
        target = plan["target"]
        other_id = uuid4()
        with Session(app.state.engine) as db, db.begin():
            user = db.scalar(text("SELECT user_id FROM learning_sessions WHERE id=:id"), {"id": session})
            db.execute(text("""
                INSERT INTO learning_sessions(id,user_id,topic,bank_version,locale,question_id,kind,question_ids)
                VALUES (:id,:u,:topic,:v,'en',:q,'mcq',CAST(:ids AS jsonb))
            """), {"id": other_id, "u": user, "topic": target["topic"], "v": target["version"], "q": target["id"], "ids": json.dumps([target["id"]])})
        regenerated = post(client, "/api/sessions/" + session + "/learning-plan", question_id=anchor).json()
        assert regenerated["id"] != plan["id"]
        assert regenerated["target"] is None or regenerated["target"]["id"] != target["id"]
        key = next(q.correct_option for q in load_open_bank().questions if q.id == target["id"])
        assert submit(client, str(other_id), target["id"], key).status_code == 200
        assert post(client, "/api/learning-plans/" + plan["id"] + "/execute").status_code == 409


def test_plan_execution_and_practice_allocation_share_the_learner_lock(open_settings, monkeypatch):  # noqa: F811
    from concurrent.futures import ThreadPoolExecutor
    from time import monotonic, sleep
    from uuid import uuid4
    settings = open_settings.model_copy(update={"model_mode": "LOCAL", "model_name": "functional-test-fixture"})
    app = create_app(settings)
    monkeypatch.setattr(ModelGateway, "json_completion", mock_model([]))
    with TestClient(app, base_url=ORIGIN) as client:
        login(client, "student-a")
        source, anchor = completed_round(client)
        plan = post(client, "/api/sessions/" + source + "/learning-plan", question_id=anchor).json()
        target = plan["target"]
        holder = Session(app.state.engine)
        executor = ThreadPoolExecutor(max_workers=1)
        try:
            user = holder.scalar(text("SELECT user_id FROM learning_sessions WHERE id=:s"), {"s": source})
            holder.execute(text("SELECT id FROM users WHERE id=:u FOR UPDATE"), {"u": user})
            future = executor.submit(post, client, "/api/learning-plans/" + plan["id"] + "/execute")
            waiting, deadline = False, monotonic() + 5
            while monotonic() < deadline:
                holder.execute(text("SELECT pg_stat_clear_snapshot()"))
                waiting = bool(holder.scalar(text("""
                    SELECT 1 FROM pg_stat_activity WHERE datname=current_database()
                      AND pid<>pg_backend_pid() AND wait_event_type='Lock'
                      AND (query ILIKE '%users%' OR query ILIKE '%learning_sessions%') LIMIT 1
                """)))
                if waiting:
                    break
                sleep(0.03)
            assert waiting, "Execution should wait while a practice transaction owns the learner lock"
            holder.execute(text("""
                INSERT INTO learning_sessions(id,user_id,topic,bank_version,locale,question_id,kind,question_ids)
                VALUES (:id,:u,:topic,:v,'en',:q,'mcq',CAST(:ids AS jsonb))
            """), {"id": uuid4(), "u": user, "topic": target["topic"], "v": target["version"], "q": target["id"], "ids": json.dumps([target["id"]])})
            holder.commit()
            assert future.result(timeout=10).status_code == 409
        finally:
            holder.rollback()
            holder.close()
            executor.shutdown(wait=True)


def test_vague_reason_and_no_new_candidate_still_execute_own_explanation(open_settings, monkeypatch):  # noqa: F811
    from app import personalized_routes
    from app.personalized_graph import Retrieval
    def no_new_content(db, user_id, original, context, locale, **kwargs):
        return Retrieval(candidates=[], evidence=[], answer_review_url=kwargs["answer_review_url"])
    monkeypatch.setattr(personalized_routes, "retrieve_context", no_new_content)
    with TestClient(create_app(open_settings), base_url=ORIGIN) as client:
        login(client, "student-a")
        session, anchor = completed_round(client)
        path = "/api/sessions/" + session + "/learning-plan"
        response = post(client, path, question_id=anchor, student_reason="I guessed.")
        assert response.status_code == 201, response.text
        plan = response.json()
        assert plan["run"]["decision"]["action"] == "review" and plan["target"] is None
        assert plan["run"]["recommendation_assessment"]["invite_more_context"] is True
        assert client.get(path).json()["id"] == plan["id"]
        execution = post(client, "/api/learning-plans/" + plan["id"] + "/execute")
        assert execution.status_code == 200, execution.text
        assert execution.json()["url"] == "/practice/" + session + "/results#review-" + anchor
        assert post(client, "/api/learning-plans/" + plan["id"] + "/execute").json() == execution.json()
        changed = post(client, path, question_id=anchor, student_reason="I confused the tokenizer with the model.")
        assert changed.status_code == 201 and changed.json()["id"] != plan["id"]
        assert client.get(path).json()["id"] == changed.json()["id"]
        assert client.get("/api/sessions/" + session + "/summary").json()["average_score"] == 0
        login(client, "student-b")
        assert client.get("/api/learning-plans/" + plan["id"]).status_code == 404
