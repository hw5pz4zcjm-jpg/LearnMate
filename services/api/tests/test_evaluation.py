import json

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.evaluation import LABELS, neighbors
from app.evaluation_data import import_banking77, normalized
from app.evaluation_routes import safe_cell

ORIGIN = "http://127.0.0.1:3100"
BASE = "/api/teacher/evaluations"


def login(client, handle):
    assert client.post("/api/auth/demo-login", json={"handle": handle},
                       headers={"Origin": ORIGIN}).status_code == 200


def test_public_dataset_evaluation_and_exports(client, engine):
    with Session(engine) as db, db.begin():
        dataset = import_banking77(db)
        assert import_banking77(db) == dataset
        assert dataset["counts"] == {"train": 10003, "test": 3080}
        totals = dict(db.execute(text("""
            SELECT split, count(*) FROM evaluation_items WHERE version = :version GROUP BY split
        """), {"version": dataset["version"]}).all())
        assert totals == dataset["counts"]
        held_out = set(db.scalars(text("""
            SELECT normalized FROM evaluation_items WHERE version = :version AND split = 'test'
        """), {"version": dataset["version"]}))
        exemplars = neighbors(db, dataset["version"], "Where is the replacement card I ordered?")
        assert exemplars
        assert all(normalized(item["body"]) not in held_out for item in exemplars)

    payload = {"dataset_version": dataset["version"], "mode": "ABC", "per_label": 1, "demo": True}
    headers = {"Origin": ORIGIN}
    assert client.get(BASE).status_code == 401
    login(client, "student-a")
    assert client.post(BASE, json=payload, headers=headers).status_code == 403
    login(client, "teacher")
    assert client.post(BASE, json={**payload, "demo": False}, headers=headers).status_code == 422
    launch = client.post(BASE, json=payload, headers=headers)
    assert launch.status_code == 202, launch.text
    run = BASE + "/" + launch.json()["id"]
    result = client.get(run).json()
    assert result["status"] == "completed"
    assert result["sample_count"] == len(LABELS)
    assert result["config"]["model_mode"] == "DEMO"
    assert result["diagnosis_macro_f1"] is None
    assert all(row["accuracy"] is None for row in result["metrics"])
    assert len(result["records"]) == len(LABELS) * 3
    for choice in ("A", "B", "C"):
        predicted = [row for row in result["records"] if row["variant"] == choice]
        assert [row["item_number"] for row in predicted] == result["sample_ids"]
        for row in predicted:
            prompt = json.loads(row["prompt"][1]["content"])
            assert "gold" not in prompt and "label" not in prompt
            assert all(normalized(example["message"]) not in held_out for example in prompt.get("training_examples", []))
            assert bool(row["training_ids"]) == bool(prompt.get("training_examples"))
            assert not row["training_ids"] if choice == "A" else True
            assert row["prompt_sha256"]
    assert client.get(run + "/export?format=json").json()["dataset"]["digest"] == dataset["digest"]
    assert "prompt_sha256" in client.get(run + "/export?format=csv").text
    assert client.get(run + "/export?format=csv").headers["content-disposition"].endswith('.csv"')
    login(client, "student-b")
    assert client.get(run + "/export?format=csv").status_code == 403
    assert safe_cell(" =1+1") == "' =1+1"
    assert safe_cell("ordinary") == "ordinary"
