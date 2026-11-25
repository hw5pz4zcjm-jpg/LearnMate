import json
from datetime import datetime, timezone
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session
from test_learning import ORIGIN, login, post, submit
from test_open_practice import open_settings  # noqa: F401

from app.main import create_app
from app.model_gateway import ModelGateway


def test_teacher_evidence_retains_real_long_open_bank_explanations():
    from app.open_bank import load_open_bank
    from app.teacher_profiles import TeacherMistake
    question = next(q for q in load_open_bank().questions if len(q.explanation.en) > 600)
    evidence = TeacherMistake(id=uuid4(), session_id=uuid4(), prompt=question.prompt.model_dump(),
        answer=question.options[0].text.model_dump(), explanation=question.explanation.model_dump(),
        correct_explanation=question.explanation.model_dump(), created_at=datetime.now(timezone.utc))
    assert evidence.correct_explanation.en == question.explanation.en


def record_mistake(client):
    from app.open_bank import load_open_bank
    state = post(client, "/api/sessions", topic="preprocessing", source="open_bank", skill="tokenization", kind="mcq").json()
    question = state["question"]
    key = next(q.correct_option for q in load_open_bank().questions if q.id == question["id"])
    wrong = next(o["id"] for o in question["options"] if o["id"] != key)
    result = submit(client, state["id"], question["id"], wrong)
    assert result.status_code == 200
    return result.json()


def test_teacher_reads_only_target_real_profile_and_empty_student(open_settings):  # noqa: F811
    with TestClient(create_app(open_settings), base_url=ORIGIN) as client:
        path = "/api/teacher/students/student-a/profile"
        assert client.get(path).status_code == 401
        login(client, "student-a")
        attempt = record_mistake(client)
        own = client.get("/api/students/me/knowledge").json()
        assert client.get(path).status_code == 403
        login(client, "teacher")
        profile = client.get(path)
        assert profile.status_code == 200, profile.text
        profile = profile.json()
        assert profile["handle"] == "student-a"
        assert profile["preferences"] == own["preferences"]
        skill = profile["skills"][0]
        assert skill["state"] == own["states"][0]
        assert skill["recent_total"] == 1 and skill["recent_correct"] == 0
        assert skill["needs_attention"] is True
        assert skill["mistakes"][0]["id"] == attempt["id"]
        empty = client.get("/api/teacher/students/student-b/profile").json()
        assert empty["skills"] == [] and empty["insight"] is None
        assert post(client, "/api/teacher/students/student-b/insight").status_code == 409
        assert client.get("/api/teacher/students/teacher/profile").status_code == 404
        assert client.get("/api/teacher/students/missing/profile").status_code == 404
        login(client, "student-a")
        assert client.get("/api/students/me/knowledge").json() == own


def test_teacher_insight_is_explicit_cached_grounded_and_becomes_stale(open_settings, monkeypatch):  # noqa: F811
    calls = []
    def generated(self, messages, schema, limit, *, validate, **kwargs):
        # A teacher's model request must not lock the learner out of submitting.
        with Session(app.state.engine) as db, db.begin():
            db.execute(text("SELECT id FROM users WHERE handle='student-a' FOR UPDATE NOWAIT"))
        data = json.loads(messages[-1]["content"])
        calls.append(data)
        focus = data["focus"][0]
        assert focus["mistakes"][0]["correct_explanation"]
        result = schema.model_validate({
            "summary": {"en": "Check tokenization understanding using the saved error.", "zh": "结合已保存错题检查分词理解。"},
            "recommendations": [{"skill": focus["skill"], "evidence_ids": [focus["evidence_ids"][0]],
                "reason": {"en": "A recent independent answer was incorrect.", "zh": "近期一次独立作答有误。"},
                "steps": [{"en": "Ask the learner to explain the token sequence.", "zh": "请学生解释词元序列。"}]}],
        })
        return result if validate(result) else None
    monkeypatch.setattr(ModelGateway, "json_completion", generated)
    settings = open_settings.model_copy(update={"model_mode": "LOCAL", "model_name": "functional-test-fixture"})
    app = create_app(settings)
    with TestClient(app, base_url=ORIGIN) as client:
        login(client, "student-a")
        record_mistake(client)
        path = "/api/teacher/students/student-a"
        assert post(client, path + "/insight").status_code == 403
        login(client, "teacher")
        assert client.post(path + "/insight").status_code == 403
        assert client.get(path + "/profile").json()["insight"] is None and not calls
        response = post(client, path + "/insight")
        assert response.status_code == 201, response.text
        insight = response.json()
        assert insight["source"] == "local_model" and insight["stale"] is False
        assert len(calls) == 1
        assert post(client, path + "/insight").json()["id"] == insight["id"]
        assert client.get(path + "/profile").json()["insight"]["id"] == insight["id"]
        assert len(calls) == 1
        login(client, "student-a")
        post(client, "/api/students/me/preferences", goal="practice", minutes=10, allow_english=False)
        login(client, "teacher")
        assert client.get(path + "/profile").json()["insight"]["stale"] is True
        assert post(client, path + "/insight").json()["id"] != insight["id"]
        assert len(calls) == 2
        login(client, "student-a")
        post(client, "/api/students/me/preferences", **calls[0]["preferences"])
        login(client, "teacher")
        assert post(client, path + "/insight").json()["id"] == insight["id"]
        restored = client.get(path + "/profile").json()["insight"]
        assert restored["id"] == insight["id"] and restored["stale"] is False


def test_teacher_rejects_forged_evidence_and_never_calls_paid_provider(open_settings, monkeypatch):  # noqa: F811
    from app.teacher_profiles import TeachingAdvice, valid_advice
    forged = TeachingAdvice(summary={"en": "Fixture", "zh": "测试"}, recommendations=[{
        "skill": "tokenization", "evidence_ids": ["invented"],
        "reason": {"en": "Fixture", "zh": "测试"}, "steps": [{"en": "Fixture", "zh": "测试"}],
    }])
    assert not valid_advice(forged, [{"skill": "tokenization", "evidence_ids": ["actual"]}])
    monkeypatch.setattr(ModelGateway, "json_completion", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("No API calls")))
    settings = open_settings.model_copy(update={"model_mode": "API", "personalization_model_url": ""})
    with TestClient(create_app(settings), base_url=ORIGIN) as client:
        login(client, "student-a")
        record_mistake(client)
        login(client, "teacher")
        result = post(client, "/api/teacher/students/student-a/insight")
        assert result.status_code == 201, result.text
        assert result.json()["source"] == "record_summary"


def test_teacher_can_inspect_correct_evidence_used_for_low_confidence(open_settings):  # noqa: F811
    from app.open_bank import load_open_bank
    with TestClient(create_app(open_settings), base_url=ORIGIN) as client:
        login(client, "student-a")
        state = post(client, "/api/sessions", topic="preprocessing", source="open_bank", skill="tokenization", kind="mcq").json()
        question = state["question"]
        key = next(q.correct_option for q in load_open_bank().questions if q.id == question["id"])
        attempt = submit(client, state["id"], question["id"], key).json()
        login(client, "teacher")
        profile = client.get("/api/teacher/students/student-a/profile").json()
        skill = profile["skills"][0]
        assert skill["needs_attention"] and skill["mistakes"] == []
        assert skill["evidence"][0]["id"] == attempt["id"] and skill["evidence"][0]["correct"]
        guidance = post(client, "/api/teacher/students/student-a/insight").json()
        assert guidance["advice"]["recommendations"][0]["evidence_ids"] == [attempt["id"]]


def test_recent_mistake_in_one_skill_is_not_hidden_by_another_skill(open_settings):  # noqa: F811
    from app.open_bank import load_open_bank
    keys = {q.id: q.correct_option for q in load_open_bank().questions}
    with TestClient(create_app(open_settings), base_url=ORIGIN) as client:
        login(client, "student-a")
        # Nine correct answers establish a high estimate; the final answer is wrong.
        for skill, topic, rounds in [("tokenization", "preprocessing", 1), ("statistics", "evaluation", 6)]:
            for _ in range(rounds):
                state = post(client, "/api/sessions", topic=topic, source="open_bank", skill=skill, kind="mcq").json()
                question, index = state["question"], 0
                while question:
                    key = keys[question["id"]]
                    if skill == "tokenization" and index == 9:
                        key = next(o["id"] for o in question["options"] if o["id"] != key)
                    result = submit(client, state["id"], question["id"], key)
                    assert result.status_code == 200, result.text
                    question, index = result.json()["next_question"], index + 1
        login(client, "teacher")
        profile = client.get("/api/teacher/students/student-a/profile").json()
        item = next(s for s in profile["skills"] if s["state"]["skill"] == "tokenization")
        assert item["state"]["mastery"] > 0.6
        assert item["needs_attention"] is True and item["recent_total"] == 5
        assert item["recent_correct"] == 4 and item["mistakes"]
