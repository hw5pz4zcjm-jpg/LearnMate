import json

import httpx
import pytest
from fastapi.testclient import TestClient
from test_learning import ORIGIN, login, post
from test_learning_plans import completed_round
from test_open_practice import open_settings  # noqa: F401

from app.identity import COOKIE, digest
from app.main import create_app

PATH = "/api/ai-settings"
KEY = "fixture-only-key"
MODEL = "openrouter/free"
ACTUAL = "mock/vendor-model:free"


def test_connect_enable_advice_and_clear_on_identity_switch(open_settings, monkeypatch):  # noqa: F811
    app = create_app(open_settings)
    requests = []
    rate_limited = False
    phrase = {"en": "Try another exercise in the same skill.", "zh": "试做一道相同知识点的题。"}

    def provider(url, **options):
        payload = options["json"]
        assert url == "https://openrouter.ai/api/v1/chat/completions"
        assert payload["model"] in (MODEL, ACTUAL) and options["headers"] == {"Authorization": "Bearer " + KEY}
        assert payload["provider"]["max_price"] == {"prompt": 0, "completion": 0, "request": 0}
        assert payload["provider"]["data_collection"] == "deny"
        assert not options["follow_redirects"] and options["timeout"] <= 15
        assert KEY not in str(payload) and "private reason" not in str(payload)
        name = payload["response_format"]["json_schema"]["name"]
        data = json.loads(payload["messages"][-1]["content"])
        probe = data.get("question_id") == "connection-probe-question"
        requests.append("PlanProbe" if probe else name)
        if rate_limited:
            return httpx.Response(429, request=httpx.Request("POST", url))
        if name == "PersonalizedDecision":
            assert data["student_reason"] == "" and "last_seen" not in data["student"]
            if probe:
                assert data["candidates"][0]["id"] == "probe-candidate" and payload["model"] == MODEL
            else:
                assert payload["model"] == ACTUAL
            result = {"action": "similar", "candidate_id": data["candidates"][0]["id"],
                      "reason": phrase, "hypothesis": phrase, "evidence_ids": [e["id"] for e in data["evidence"]],
                      "self_assessment": {"confidence": "low", "reason": phrase}}
        else:
            focus = data["focus"][0]
            assert name == "BoundTeachingAdvice" and "student-a" not in str(data)
            assert payload["model"] == ACTUAL
            assert all(key.startswith("e") for key in focus["evidence_ids"])
            result = {"summary": phrase, "recommendations": [{"skill": focus["skill"], "reason": phrase,
                      "steps": [phrase], "evidence_ids": focus["evidence_ids"][:1]}]}
        return httpx.Response(200, request=httpx.Request("POST", url), json={
            "model": ACTUAL, "choices": [{"message": {"content": json.dumps(result)}}],
        })

    monkeypatch.setattr(httpx, "post", provider)
    with TestClient(app, base_url=ORIGIN) as student, TestClient(app, base_url=ORIGIN) as teacher:
        assert student.get(PATH).status_code == 401
        login(student, "student-a")
        login(teacher, "teacher")
        assert post(student, PATH, mode="cloud").status_code == 409
        assert post(student, PATH + "/test", provider="openrouter", api_key=KEY, model="paid/model").status_code == 422
        assert not requests
        tested = post(student, PATH + "/test", provider="openrouter", api_key=KEY, model=MODEL)
        assert tested.json() == {"status": "ready", "model": ACTUAL}
        assert student.get(PATH).json()["mode"] == "configured"
        assert post(student, PATH, mode="cloud").json()["mode"] == "cloud"
        token = student.cookies[COOKIE]
        login(student, "student-a")
        assert student.cookies[COOKIE] == token and student.get(PATH).json()["mode"] == "cloud"
        assert KEY not in student.get(PATH).text
        assert teacher.get(PATH).json()["mode"] == "configured"

        session, question = completed_round(student)
        plan_path = f"/api/sessions/{session}/learning-plan"
        # A saved plan must keep its source when the next mode changes.
        post(student, PATH, mode="rules")
        saved_rule = post(student, plan_path, question_id=question).json()
        assert saved_rule["run"]["decision_source"] == "rule_fallback"
        assert post(student, PATH + "/test", provider="openrouter", api_key=KEY,
                    model=MODEL, activate=True).json()["status"] == "ready"
        state = student.get(plan_path + "/state").json()
        assert state["next_model"] == {"mode": "API", "model": ACTUAL}
        assert state["saved_plan"]["id"] == saved_rule["id"]
        assert state["saved_plan"]["run"]["model_mode"] == "DEMO"
        missed = post(student, plan_path, question_id=question,
                      expected_model={"mode": "DEMO", "model": ""})
        assert missed.status_code == 409 and missed.json()["detail"] == "PLAN_MODEL_CHANGED"
        assert requests == ["PlanProbe", "PlanProbe"]
        plan = post(student, plan_path, question_id=question, expected_model=state["next_model"],
                    student_reason="private reason").json()
        assert plan["run"]["decision_source"] == "cloud_model"
        assert plan["run"]["model_name"] == ACTUAL
        assert plan["run"]["recommendation_assessment"]["source"] == "model_self_assessment"
        assert plan["run"]["context"]["student_reason"] == "private reason"

        assert post(teacher, PATH + "/test", provider="openrouter", api_key=KEY, model=MODEL).json()["status"] == "ready"
        post(teacher, PATH, mode="cloud")
        teacher_path = "/api/teacher/students/student-a"
        insight = post(teacher, teacher_path + "/insight").json()
        assert insight["source"] == "cloud_model" and insight["model_name"] == ACTUAL
        evidence = insight["advice"]["recommendations"][0]["evidence_ids"][0]
        profile = teacher.get(teacher_path + "/profile").json()
        assert any(item["id"] == evidence for skill in profile["skills"] for item in skill["mistakes"])
        assert requests == ["PlanProbe", "PlanProbe", "PersonalizedDecision", "PlanProbe", "BoundTeachingAdvice"]

        rate_limited = True
        fallback = post(student, f"/api/sessions/{session}/learning-plan", question_id=question,
                        student_reason="private reason", retry_model=True).json()
        assert fallback["run"]["decision_source"] == "rule_fallback"
        assert fallback["run"]["cloud_failure"] == "limited"
        assert fallback["run"]["recommendation_assessment"]["confidence"] == "unknown"
        assert len(requests) == 6

        student_token = student.cookies[COOKIE]
        login(student, "student-b")
        assert digest(student_token) not in app.state.ai_settings.selections
        assert student.get(PATH).json()["mode"] == "configured"
        assert teacher.get(PATH).json()["mode"] == "cloud"
        assert post(teacher, "/api/auth/logout").status_code == 204
        assert not app.state.ai_settings.selections


def test_failed_or_malformed_connection_does_not_enable_cloud(client, monkeypatch):
    login(client, "student-a")
    assert client.post(PATH, headers={"Origin": "http://example.invalid"}, json={"mode": "rules"}).status_code == 403
    payload = {"provider": "openrouter", "api_key": {"private": KEY}, "model": MODEL}
    malformed = post(client, PATH + "/test", **payload)
    assert malformed.status_code == 422 and KEY not in malformed.text

    calls = []

    def limited(url, **kwargs):
        calls.append(url)
        return httpx.Response(429, request=httpx.Request("POST", url), json={"error": KEY})

    monkeypatch.setattr(httpx, "post", limited)
    assert post(client, PATH + "/test", provider="openrouter", api_key=KEY, model=MODEL).json()["status"] == "limited"
    assert len(calls) == 1
    assert post(client, PATH, mode="cloud").status_code == 409
    assert post(client, PATH, mode="rules").json()["mode"] == "rules"
    assert post(client, PATH, mode="configured").json()["mode"] == "configured"


def test_basic_json_does_not_pass_the_plan_probe(client, monkeypatch):
    login(client, "student-a")
    post(client, PATH, mode="rules")
    calls = []

    def bad_plan(url, **kwargs):
        calls.append(kwargs["json"]["response_format"]["type"])
        return httpx.Response(200, request=httpx.Request("POST", url), json={
            "choices": [{"message": {"content": '{"ok":true}'}}],
        })

    monkeypatch.setattr(httpx, "post", bad_plan)
    result = post(client, PATH + "/test", provider="openrouter", api_key=KEY, model=MODEL, activate=True)
    assert result.json()["status"] == "invalid_response"
    assert calls == ["json_schema", "json_object"]
    assert client.get(PATH).json()["mode"] == "rules"


def test_doubao_uses_the_verified_session_for_advice(open_settings, monkeypatch):  # noqa: F811
    app = create_app(open_settings)
    model = "doubao-seed-2-1-lite-260915"
    config = {"provider": "doubao", "model": model, "api_key": KEY, "activate": True}
    phrase = {"en": "Practice this skill again.", "zh": "再练一次这个知识点。"}
    calls = []
    paused = False

    def ark(url, **options):
        assert url == "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
        assert options["headers"] == {"Authorization": "Bearer " + KEY}
        assert not options["follow_redirects"]
        body = options["json"]
        assert body["model"] == model and "provider" not in body and "tools" not in body
        assert body["thinking"] == {"type": "disabled"}
        assert body["response_format"] == {"type": "json_object"}
        assert "JSON" in body["messages"][0]["content"]
        data = json.loads(body["messages"][-1]["content"])
        calls.append(data)
        request = httpx.Request("POST", url)
        if paused:
            return httpx.Response(429, request=request, json={"error": {"code": "SetLimitExceeded", "message": KEY}})
        if "focus" in data:
            focus = data["focus"][0]
            assert "student-a" not in str(data) and focus["evidence_ids"][0].startswith("e")
            result = {"summary": phrase, "recommendations": [{"skill": focus["skill"], "reason": phrase,
                      "steps": [phrase], "evidence_ids": focus["evidence_ids"][:1]}]}
        else:
            assert data["student_reason"] == "" and "last_seen" not in data["student"]
            result = {"action": "similar", "candidate_id": data["candidates"][0]["id"],
                      "reason": phrase, "hypothesis": phrase, "evidence_ids": [e["id"] for e in data["evidence"]],
                      "self_assessment": {"confidence": "low", "reason": phrase}}
        return httpx.Response(200, request=request, json={
            "model": model, "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(result)}}],
        })

    monkeypatch.setattr(httpx, "post", ark)
    with TestClient(app, base_url=ORIGIN) as student, TestClient(app, base_url=ORIGIN) as teacher:
        login(student, "student-a")
        login(teacher, "teacher")
        assert post(student, PATH + "/test", **config).json()["detail"] == "ARK_TRIAL_REQUIRED"
        assert post(student, PATH + "/test", **{**config, "model": "https://example.invalid"},
                    safe_trial_confirmed=True).json()["detail"] == "ARK_INVALID_MODEL_ID"
        invalid_key = post(student, PATH + "/test", **{**config, "api_key": "Bearer " + KEY}, safe_trial_confirmed=True)
        assert invalid_key.status_code == 422 and invalid_key.json()["detail"] == "ARK_INVALID_KEY"
        assert KEY not in invalid_key.text
        assert not calls
        response = post(student, PATH + "/test", **config, safe_trial_confirmed=True)
        assert response.json() == {"status": "ready", "model": model}
        assert calls[0]["question_id"] == "connection-probe-question"
        assert student.get(PATH).json()["provider"] == "doubao"
        assert KEY not in student.get(PATH).text
        assert teacher.get(PATH).json()["provider"] is None

        session, question = completed_round(student)
        plan_path = f"/api/sessions/{session}/learning-plan"
        state = student.get(plan_path + "/state").json()
        assert state["next_model"] == {"mode": "API", "model": model}
        plan = post(student, plan_path, question_id=question, expected_model=state["next_model"],
                    student_reason="private reason").json()
        assert plan["run"]["decision_source"] == "cloud_model" and plan["run"]["model_name"] == model
        assert "private reason" not in str(calls)

        assert post(teacher, PATH + "/test", **config, safe_trial_confirmed=True).json()["status"] == "ready"
        insight = post(teacher, "/api/teacher/students/student-a/insight").json()
        assert insight["source"] == "cloud_model" and insight["model_name"] == model
        assert len(calls) == 4

        paused = True
        fallback = post(student, plan_path, question_id=question,
                        student_reason="private reason", retry_model=True)
        assert fallback.json()["run"]["cloud_failure"] == "trial_exhausted"
        assert fallback.json()["run"]["decision_source"] == "rule_fallback"
        assert KEY not in fallback.text and len(calls) == 5


@pytest.mark.parametrize(("http_status", "code", "expected"), [
    (404, "ModelNotOpen", "ark_model_not_open"),
    (404, "InvalidEndpointOrModel.ModelIDAccessDisabled", "ark_model_id_denied"),
    (400, "InvalidParameter.UnsupportedParameter", "ark_request_rejected"),
    (401, "AuthenticationError", "rejected"),
])
def test_ark_probe_explains_failure_without_showing_upstream_text(client, monkeypatch, caplog, http_status, code, expected):
    login(client, "student-a")
    post(client, PATH, mode="rules")
    calls = []

    def ark(url, **_options):
        calls.append(url)
        return httpx.Response(http_status, json={"error": {"code": code, "message": KEY}})

    monkeypatch.setattr(httpx, "post", ark)
    model = "doubao-seed-2-1-lite-260915"
    with caplog.at_level("INFO", logger="uvicorn.error"):
        failed = post(client, PATH + "/test", provider="doubao", model=model, api_key=KEY,
                      activate=True, safe_trial_confirmed=True)
    assert failed.json() == {"status": expected, "model": model}
    assert KEY not in failed.text and KEY not in caplog.text
    assert expected in caplog.text and len(calls) == 1
    assert client.get(PATH).json()["mode"] == "rules"
