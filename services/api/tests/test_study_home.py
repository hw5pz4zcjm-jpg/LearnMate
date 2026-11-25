from fastapi.testclient import TestClient
from test_content import indexed  # noqa: F401
from test_learning import ORIGIN, login, post, submit
from test_modular_learning import learning  # noqa: F401

from app.main import create_app
from app.model_gateway import ModelGateway


def test_study_home_is_private_read_only_and_guides_real_module_progress(learning, monkeypatch):  # noqa: F811
    monkeypatch.setattr(ModelGateway, "json_completion", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("GET must not infer")))
    with TestClient(create_app(learning), base_url=ORIGIN) as client:
        path = "/api/students/me/study-home"
        assert client.get(path).status_code == 401
        login(client, "student-a")
        home = client.get(path)
        assert home.status_code == 200, home.text
        home = home.json()
        assert home["total_modules"] == len(home["modules"]) == 10
        assert home["completed_modules"] == home["read_modules"] == home["passed_modules"] == 0
        first = home["modules"][0]
        assert home["primary"]["kind"] == "start_module" and home["primary"]["module_id"] == first["id"]
        assert home["latest_plan"] is None
        post(client, "/api/learning/modules/" + first["id"] + "/read", curriculum_version=home["version"])
        read = client.get(path).json()
        assert read["read_modules"] == 1 and read["completed_modules"] == 0
        assert read["primary"]["kind"] == "take_quiz"
        state = post(client, "/api/sessions", topic=first["topic"], kind="mcq", module_id=first["id"], curriculum_version=home["version"]).json()
        active = client.get(path).json()
        assert active["primary"]["kind"] == "resume_practice" and active["primary"]["url"] == "/practice/" + state["id"]
        login(client, "student-b")
        other = client.get(path).json()
        assert other["read_modules"] == 0 and other["primary"]["kind"] == "start_module"
        login(client, "student-a")
        from app.curriculum import bank_for, load_catalog
        keys = {q.id: q.correct_option for q in bank_for(load_catalog()).questions}
        question = state["question"]
        while question:
            question = submit(client, state["id"], question["id"], keys[question["id"]]).json()["next_question"]
        done = client.get(path).json()
        assert done["completed_modules"] == done["passed_modules"] == 1
        assert done["primary"]["module_id"] != first["id"]
        assert client.get(path).json() == done
        login(client, "teacher")
        assert client.get(path).status_code == 403


def test_failed_assessment_and_saved_plan_do_not_fake_completed_progress(learning):  # noqa: F811
    with TestClient(create_app(learning), base_url=ORIGIN) as client:
        login(client, "student-a")
        path = "/api/students/me/study-home"
        home = client.get(path)
        assert home.status_code == 200, home.text
        home = home.json()
        module = home["modules"][0]
        post(client, "/api/learning/modules/" + module["id"] + "/read", curriculum_version=home["version"])
        state = post(client, "/api/sessions", topic=module["topic"], kind="mcq", module_id=module["id"], curriculum_version=home["version"]).json()
        from app.curriculum import bank_for, load_catalog
        keys = {q.id: q.correct_option for q in bank_for(load_catalog()).questions}
        question, anchor = state["question"], state["question"]["id"]
        while question:
            wrong = next(o["id"] for o in question["options"] if o["id"] != keys[question["id"]])
            question = submit(client, state["id"], question["id"], wrong).json()["next_question"]
        failed = client.get(path).json()
        assert failed["completed_modules"] == 0 and failed["primary"]["kind"] == "review_module"
        plan = post(client, "/api/sessions/" + state["id"] + "/learning-plan", question_id=anchor)
        assert plan.status_code == 201, plan.text
        saved = client.get(path).json()["latest_plan"]
        assert saved["id"] == plan.json()["id"] and saved["source"] == "rule_fallback"
        assert saved["url"].endswith("/results#personalized-plan")
        retry = post(client, "/api/sessions/" + state["id"] + "/retry").json()
        question = retry["question"]
        while question:
            question = submit(client, retry["id"], question["id"], keys[question["id"]]).json()["next_question"]
        assert client.get(path).json()["completed_modules"] == 0
        login(client, "student-b")
        assert client.get(path).json()["latest_plan"] is None
