import json
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.course import ROOT, import_course, retrieve
from app.question_bank import Bank, Question, grade_mcq, import_bank

ORIGIN = "http://127.0.0.1:3100"


@pytest.fixture(scope="module")
def indexed(engine):
    manifest = json.loads((ROOT / "datasets/course.json").read_text(encoding="utf-8"))
    with Session(engine) as db, db.begin():
        count = import_course(db, manifest, ROOT / ".cache/hf-course")
        assert count > 0
        assert import_course(db, manifest, ROOT / ".cache/hf-course") == count
        assert db.scalar(text("""
            SELECT count(*) FROM chunks c JOIN materials m ON c.material_id = m.id
            WHERE m.raw_content IS NULL
        """)) == count
    return manifest


def test_retrieval_and_citations(engine, indexed, tmp_path):
    with Session(engine) as db:
        for topic, query in (
            ("preprocessing", "subword tokenization"),
            ("classification", "MRPC paraphrases"),
            ("evaluation", "accuracy F1"),
        ):
            result = retrieve(db, topic, "en", query)
            assert result and indexed["revision"] in result[0].source_url
            for item in result:
                path = item.source_url.split(f"/{indexed['revision']}/")[1].split("#")[0]
                source = ROOT / ".cache/hf-course" / path.replace("/", "_")
                lines = source.read_text(encoding="utf-8").splitlines()
                assert item.body == "\n".join(lines[item.line_start - 1:item.line_end])
        assert retrieve(db, "preprocessing", "zh", "子词")
        assert retrieve(db, "evaluation", "en", "zzquuxnonexistent") == []
    (tmp_path / "LICENSE").write_bytes(b"wrong")
    with pytest.raises(ValueError, match="checksum mismatch"), Session(engine) as db, db.begin():
        import_course(db, indexed, tmp_path)
    with Session(engine) as db:
        assert retrieve(db, "evaluation", "en", "accuracy")


def test_reviewed_bank_contract_and_access(client, engine, indexed):
    with Session(engine) as db:
        evidence_id = retrieve(db, "preprocessing", "en", "subword")[0].id
    fixture = {
        "id": "sample-mcq", "topic": "preprocessing", "concept_id": "tokenize",
        "difficulty": "foundation", "kind": "mcq", "prompt": {"en": "Select a unit", "zh": "选择分词单位"},
        "evidence_id": evidence_id,
        "options": [
            {"id": "a", "text": {"en": "Subword", "zh": "子词"}},
            {"id": "b", "text": {"en": "Document", "zh": "文档"}},
        ],
        "correct_option": "a",
        "reviews": [
            {"reviewer": "test fixture 1", "decision": "approved", "reviewed_on": "2026-11-23"},
            {"reviewer": "test fixture 2", "decision": "approved", "reviewed_on": "2026-11-23"},
        ],
    }
    with pytest.raises(ValidationError):
        Question.model_validate({**fixture, "reviews": []})
    question = Question.model_validate(fixture)
    tag = f"fixture-{uuid4().hex[:12]}"
    version = f"{tag}-v9"
    next_version = f"{tag}-v10"
    bank = Bank(version=version, questions=[question])
    with Session(engine) as db, db.begin():
        with pytest.raises(ValueError, match="30 reviewed"):
            import_bank(db, bank)
        assert import_bank(db, bank, minimum=1) == 1
        assert import_bank(db, bank, minimum=1) == 0
        changed = Question.model_validate({**fixture, "correct_option": "b"})
        with pytest.raises(ValueError, match="different digest"):
            import_bank(db, Bank(version=version, questions=[changed]), minimum=1)
        assert import_bank(db, Bank(version=next_version, questions=[changed]), minimum=1) == 1
    with Session(engine) as db, db.begin():
        assert import_bank(db, bank, minimum=1) == 0

    assert grade_mcq(question, "a") is True
    assert grade_mcq(question, "b") is False
    assert grade_mcq(question, "a") is True
    with pytest.raises(ValueError, match="Invalid option"):
        grade_mcq(question, "c")

    def login(handle):
        return client.post("/api/auth/demo-login", json={"handle": handle}, headers={"Origin": ORIGIN})

    assert client.get("/api/topics").status_code == 401
    assert login("student-a").status_code == 200
    topics = client.get("/api/topics").json()
    assert len(topics) == 3 and all(item["evidence_count"] > 0 for item in topics)
    assert client.get("/api/topics/preprocessing/evidence", params={"q": "子词"}).json()
    assert client.get("/api/teacher/materials").status_code == 403
    assert client.get("/api/teacher/questions").status_code == 403
    public = client.get("/api/topics/preprocessing/questions").json()[0]
    assert set(public) == {"id", "version", "kind", "difficulty", "prompt", "options"}
    assert public["version"] == next_version
    assert login("teacher").status_code == 200
    assert len([m for m in client.get("/api/teacher/materials").json() if m["license"] == "Apache-2.0"]) == len(indexed["files"])
    history = client.get("/api/teacher/questions").json()
    assert [item["version"] for item in history[:2]] == [next_version, version]


def test_teacher_upload_limits_and_source(client, indexed):
    path = "/api/teacher/materials"
    headers = {"Origin": ORIGIN}
    body = {
        "filename": "unit-test.md", "title": "Unit test upload", "topic": "preprocessing", "locale": "en",
        "content": "# Upload test\n\nExample token stream zxqindexed for retrieval tests.",
    }
    assert client.post("/api/auth/demo-login", json={"handle": "student-a"}, headers=headers).status_code == 200
    assert client.post(path, json=body, headers=headers).status_code == 403
    assert client.post("/api/auth/demo-login", json={"handle": "teacher"}, headers=headers).status_code == 200
    assert client.post(path, json={**body, "filename": "file.exe"}, headers=headers).status_code == 415
    assert client.post(path, json={**body, "content": "a" * (128 * 1024)}, headers=headers).status_code == 413
    assert client.post(path, json=body, headers={"Origin": "https://other.example"}).status_code == 403
    result = client.post(path, json=body, headers=headers)
    assert result.status_code == 201
    assert result.json()["status"] == "indexed"
    assert client.post(path, json=body, headers=headers).json() == result.json()
    evidence = client.get("/api/topics/preprocessing/evidence", params={"q": "zxqindexed", "locale": "en"}).json()
    assert len(evidence) == 1
    source = client.get(evidence[0]["source_url"])
    assert source.status_code == 200
    assert source.text == evidence[0]["body"]
