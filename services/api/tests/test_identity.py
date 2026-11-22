from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import create_app
from app.models import AuthSession
from app.seed import DEMO_ACCOUNTS

ORIGIN = "http://127.0.0.1:3100"


def login(client, handle, origin=ORIGIN):
    return client.post("/api/auth/demo-login", json={"handle": handle}, headers={"Origin": origin})


def replay(app, token):
    with TestClient(app, base_url=ORIGIN) as client:
        client.cookies.set("learnmate_session", token)
        return client.get("/api/auth/me")


def test_health(client, settings):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"version": "0.1.0", "database": "ready", "model": "DEMO"}
    offline = settings.model_copy(update={"database_url": "postgresql://127.0.0.1:1/learnmate_test"})
    with TestClient(create_app(offline), base_url=ORIGIN) as stopped:
        response = stopped.get("/api/health")
    assert response.status_code == 503
    assert response.json()["database"] == "unavailable"
    assert "postgresql" not in response.text
    assert client.get("/api/health").status_code == 200


def test_student_switch_and_logout_revoke_old_sessions(client):
    assert login(client, "student-a").status_code == 200
    assert client.get("/api/auth/me").json()["handle"] == "student-a"
    token = client.cookies["learnmate_session"]
    assert login(client, "student-b").status_code == 200
    assert client.get("/api/auth/me").json()["handle"] == "student-b"
    assert replay(client.app, token).status_code == 401

    token = client.cookies["learnmate_session"]
    assert client.post("/api/auth/logout", headers={"Origin": ORIGIN}).status_code == 204
    assert replay(client.app, token).status_code == 401
    assert client.get("/api/auth/me").status_code == 401


def test_expired_identity_and_invalid_origin(client, engine):
    assert login(client, "student-a", "https://other.example").status_code == 403
    assert login(client, "student-a").status_code == 200
    import hashlib

    digest = hashlib.sha256(client.cookies["learnmate_session"].encode()).hexdigest()
    with Session(engine) as session, session.begin():
        session.get(AuthSession, digest).expires_at = datetime.now(UTC) - timedelta(minutes=1)
    assert client.get("/api/auth/me").status_code == 401
    assert replay(client.app, "invalid").status_code == 401


def test_demo_disabled(settings):
    disabled = settings.model_copy(update={"demo_enabled": False})
    with TestClient(create_app(disabled), base_url=ORIGIN) as client:
        assert login(client, "student-a").status_code == 404


def test_student_records_are_isolated(client):
    assert client.get("/api/students/me/progress").status_code == 401
    assert login(client, "student-a").status_code == 200
    student_b = str(DEMO_ACCOUNTS["student-b"][0])
    path = "/api/students/me/progress"
    assert client.get(path, params={"user_id": student_b}, headers={"X-User-Id": student_b}).json() == {
        "mastery": [{"concept_id": "tokenize", "score": 30}], "attempts": []
    }
    assert login(client, "student-b").status_code == 200
    assert client.get(path).json() == {
        "mastery": [{"concept_id": "evaluation", "score": 90}], "attempts": []
    }


def test_teacher_role_permissions(client):
    path = "/api/teacher/me"
    assert client.get(path).status_code == 401
    assert login(client, "student-a").status_code == 200
    assert client.get(path).status_code == 403
    assert login(client, "teacher").status_code == 200
    assert client.get(path).json()["role"] == "teacher"
    assert client.get("/api/students/me/progress").status_code == 403
