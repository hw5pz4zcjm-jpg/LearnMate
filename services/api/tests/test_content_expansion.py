import json
from hashlib import sha256

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session
from test_content import indexed  # noqa: F401
from test_learning import ORIGIN, login, post, submit
from test_open_practice import open_settings  # noqa: F401

from app.course import ROOT, prose_chunks
from app.main import create_app

NEW_SKILLS = {"clustering", "trees-ensembles", "linear-algebra", "optimization", "architectures", "xai"}


def test_expanded_course_contains_readable_pinned_bilingual_documents():
    manifest = json.loads((ROOT / "datasets/course.json").read_bytes())
    assert len(manifest["files"]) >= 60
    paths = {source["path"] for source in manifest["files"]}
    assert len(paths) == len(manifest["files"])
    for chapter in (1, 5, 6, 7, 8):
        for locale in ("en", "zh-CN"):
            assert any(f"chapters/{locale}/chapter{chapter}/" in path for path in paths)
    for source in manifest["files"]:
        raw = (ROOT / ".cache/hf-course" / source["path"].replace("/", "_")).read_bytes()
        assert sha256(raw).hexdigest() == source["sha256"]
        assert list(prose_chunks(raw.decode("utf8"))), source["path"]


def test_expanded_bank_preserves_v2_and_adds_related_skills():
    from app.open_bank import load_open_bank
    bank = load_open_bank()
    assert len(bank.questions) >= 1250
    assert NEW_SKILLS <= {q.skill for q in bank.questions}
    previous = json.loads((ROOT / "datasets/open-bank/history/open-ml-recall-v2/questions.json").read_bytes())
    current = {q.id: q.model_dump(mode="json") for q in bank.questions}
    assert len(previous["questions"]) == 1101
    for question in previous["questions"]:
        assert current[question["id"]] == question


def test_new_skills_complete_round_recommendation_and_new_course_citations(open_settings, engine, indexed):  # noqa: F811
    from app.course import retrieve
    from app.open_bank import load_open_bank

    bank = load_open_bank()
    keys = {q.id: q.correct_option for q in bank.questions}
    with TestClient(create_app(open_settings), base_url=ORIGIN) as client:
        login(client, "student-a")
        directory = client.get("/api/open-bank").json()
        assert directory["total"] == len(bank.questions)
        for skill in sorted(NEW_SKILLS):
            entry = next(s for s in directory["skills"] if s["id"] == skill)
            response = post(client, "/api/sessions", source="open_bank", topic=entry["topic"], skill=skill, kind="mcq")
            assert response.status_code == 201, response.text
            state = response.json()
            assert 1 <= state["total"] <= 10
            if skill != "clustering":
                continue
            question, seen = state["question"], set()
            while question:
                seen.add(question["id"])
                wrong = next(o["id"] for o in question["options"] if o["id"] != keys[question["id"]])
                response = submit(client, state["id"], question["id"], wrong)
                assert response.status_code == 200, response.text
                question = response.json()["next_question"]
            report = client.get(f"/api/sessions/{state['id']}/summary").json()
            assert report["accuracy"] == 0
            item = next(i for i in report["items"] if i["recommendation"]["status"] == "available")
            recommendation = item["recommendation"]
            assert recommendation["question_id"] not in seen
            target = next(q for q in bank.questions if q.id == recommendation["question_id"])
            assert target.skill == skill
            response = post(client, f"/api/sessions/{state['id']}/recommendation", question_id=item["question_id"])
            assert response.status_code == 201, response.text
            assert response.json()["question"]["id"] == target.id
            private_session = state["id"]
        login(client, "student-b")
        assert client.get(f"/api/sessions/{private_session}/summary").status_code == 404
    with Session(engine) as db:
        for locale, query in (("en", "WordPiece"), ("zh", "WordPiece")):
            evidence = retrieve(db, "preprocessing", locale, query)
            assert evidence
            for item in evidence:
                path = item.source_url.split(f"/{indexed['revision']}/")[1].split("#")[0]
                lines = (ROOT / ".cache/hf-course" / path.replace("/", "_")).read_text(encoding="utf8").splitlines()
                assert item.body == "\n".join(lines[item.line_start - 1:item.line_end])
            assert db.scalar(text("SELECT count(*) FROM materials WHERE source_path = :path"),
                             {"path": f"chapters/{'en' if locale == 'en' else 'zh-CN'}/chapter6/6.mdx"}) == 1
