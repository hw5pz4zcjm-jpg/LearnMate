from fastapi.testclient import TestClient
from test_learning import ORIGIN, login, post, submit

from app.main import create_app


def finish_mcq(client, topic="evaluation"):
    state = post(client, "/api/sessions", topic=topic, kind="mcq", locale="en", use_test=True).json()
    question = state["question"]
    results = []
    while question:
        result = submit(client, state["id"], question["id"], "a" if len(results) == 0 else "b")
        assert result.status_code == 200, result.text
        results.append(result.json())
        question = results[-1]["next_question"]
        assert len(results) <= 3
    return state, results


def test_session_report_is_real_private_and_recoverable(practice_settings):
    with TestClient(create_app(practice_settings), base_url=ORIGIN) as client:
        login(client, "student-a")
        state = post(client, "/api/sessions", topic="evaluation", kind="mcq", use_test=True).json()
        path = "/api/sessions/" + state["id"] + "/summary"
        early = client.get(path)
        assert early.status_code == 409
        assert "correct_option" not in early.text
        assert post(client, "/api/sessions/" + state["id"] + "/retry").status_code == 409
        post(client, "/api/sessions/" + state["id"] + "/hint", question_id=state["question"]["id"])
        state, results = finish_mcq(client)
        report = client.get(path)
        assert report.status_code == 200, report.text
        data = report.json()
        assert data["total"] == 3 and data["completed"] == 3
        assert data["correct"] == 1 and data["average_score"] == 33.3
        assert data["accuracy"] == 33.3 and data["hints"] == 1
        assert len(data["items"]) == 3 and len(data["review_question_ids"]) == 2
        assert sum(item["total"] for item in data["concepts"]) == 3
        assert all(item["result"]["id"] in [r["id"] for r in results] for item in data["items"])
        assert all(item["correct_answer"]["en"] for item in data["items"])
        assert client.get(path).json() == data
        login(client, "student-b")
        assert client.get(path).status_code == 404
        assert post(client, path.removesuffix("/summary") + "/retry").status_code == 404
        login(client, "teacher")
        assert client.get(path).status_code == 403
        assert post(client, path.removesuffix("/summary") + "/retry").status_code == 403
        login(client, "student-a")
        cookie = client.cookies["learnmate_session"]
    with TestClient(create_app(practice_settings), base_url=ORIGIN) as restarted:
        restarted.cookies.set("learnmate_session", cookie)
        assert restarted.get(path).json() == data


def test_targeted_review_has_only_wrong_questions_and_resumes(practice_settings):
    with TestClient(create_app(practice_settings), base_url=ORIGIN) as client:
        login(client, "student-a")
        state, _ = finish_mcq(client)
        report = client.get("/api/sessions/" + state["id"] + "/summary").json()
        path = "/api/sessions/" + state["id"] + "/retry"
        response = post(client, path)
        assert response.status_code == 201, response.text
        retry = response.json()
        assert retry["id"] != state["id"]
        assert retry["kind"] == "mcq" and retry["topic"] == "evaluation"
        assert retry["version"] == state["version"] and retry["total"] == 2
        assert post(client, path).json()["id"] == retry["id"]
        # Starting a normal round must not silently resume the targeted subset.
        normal = post(client, "/api/sessions", topic="evaluation", kind="mcq", use_test=True).json()
        assert normal["id"] != retry["id"] and normal["total"] == 3
        question, seen = retry["question"], []
        while question:
            seen.append(question["id"])
            assert question["kind"] == "mcq"
            result = submit(client, retry["id"], question["id"], "a").json()
            question = result["next_question"]
        assert set(seen) == set(report["review_question_ids"])
        assert client.get("/api/sessions/" + retry["id"]).json()["completed"] == 2
        final = client.get("/api/sessions/" + retry["id"] + "/summary").json()
        assert final["total"] == 2 and final["correct"] == 2
        assert final["review_question_ids"] == []
        another = post(client, "/api/sessions/" + retry["id"] + "/retry").json()
        assert another["total"] == 2 and another["id"] != retry["id"]


def test_ambiguous_answer_finishes_round_and_is_reviewable(practice_settings):
    with TestClient(create_app(practice_settings), base_url=ORIGIN) as client:
        login(client, "student-a")
        state = post(client, "/api/sessions", topic="evaluation", kind="short_answer", use_test=True).json()
        result = submit(client, state["id"], state["question"]["id"], "?").json()
        assert result["error_label"] == "ambiguous"
        assert result["next_question"] is None
        report = client.get("/api/sessions/" + state["id"] + "/summary").json()
        assert report["correct"] == 0 and report["total"] == 1
        assert report["review_question_ids"] == [state["question"]["id"]]
