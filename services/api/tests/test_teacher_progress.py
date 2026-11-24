from fastapi.testclient import TestClient
from test_learning import ORIGIN, login, post, submit

from app.main import create_app


def test_teacher_summary_uses_saved_scores_and_requires_role(practice_settings):
    with TestClient(create_app(practice_settings), base_url=ORIGIN) as client:
        path = "/api/teacher/learning-overview"
        assert client.get(path).status_code == 401
        login(client, "student-a")
        assert client.get(path).status_code == 403
        state = post(client, "/api/sessions", topic="evaluation", kind="mcq", use_test=True).json()
        result = submit(client, state["id"], state["question"]["id"], "a")
        assert result.status_code == 200
        login(client, "teacher")
        response = client.get(path)
        assert response.status_code == 200
        overview = response.json()
        a = next(row for row in overview["students"] if row["handle"] == "student-a")
        b = next(row for row in overview["students"] if row["handle"] == "student-b")
        assert a["attempts"] == 1 and a["average_score"] == 100
        assert b["attempts"] == 0 and b["average_score"] is None
        assert overview["topics"] == [{
            "topic": "evaluation", "kind": "mcq", "is_test": True,
            "attempts": 1, "average_score": 100,
        }]
