from fastapi.testclient import TestClient
from test_learning import ORIGIN, login, post, submit

from app.main import create_app


def test_long_short_answer_is_preserved_in_report_and_retry(practice_settings):
    answer = ("This response does not explain the required method. " * 25).strip()
    assert 600 < len(answer) <= 2000
    with TestClient(create_app(practice_settings), base_url=ORIGIN) as client:
        login(client, "student-a")
        state = post(client, "/api/sessions", topic="evaluation", kind="short_answer", use_test=True).json()
        result = submit(client, state["id"], state["question"]["id"], answer)
        assert result.status_code == 200 and result.json()["next_question"] is None
        report = client.get("/api/sessions/" + state["id"] + "/summary")
        assert report.status_code == 200, report.text
        item = report.json()["items"][0]
        assert item["answer"]["en"] == answer and item["answer"]["zh"] == answer
        retry = post(client, "/api/sessions/" + state["id"] + "/retry")
        assert retry.status_code == 201 and retry.json()["total"] == 1
