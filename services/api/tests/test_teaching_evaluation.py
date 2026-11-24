import json

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session
from test_content import indexed  # noqa: F401
from test_evaluation import BASE, ORIGIN, login

from app.config import Settings
from app.course import ROOT
from app.model_gateway import ModelGateway
from app.teaching_evaluation import (
    TeachingDataset,
    import_teaching,
    predict_teaching,
    teaching_metrics,
)


def load_cases():
    return TeachingDataset.model_validate_json((ROOT / "datasets/teaching.synthetic.json").read_bytes())


def test_teaching_dataset_and_demo_api(client, engine, indexed):  # noqa: F811
    cases = load_cases()
    with Session(engine) as db, db.begin():
        metadata = import_teaching(db, cases)
        assert import_teaching(db, cases) == metadata
    login(client, "teacher")
    launch = client.post(BASE, headers={"Origin": ORIGIN}, json={
        "dataset_version": cases.version, "demo": True, "mode": "ABC", "sample_count": 6,
    })
    assert launch.status_code == 202, launch.text
    result = client.get(BASE + "/" + launch.json()["id"]).json()
    assert result["status"] == "completed"
    assert result["dataset"]["annotation_source"] == "synthetic"
    assert result["config"]["task"] == "teaching"
    assert len(result["records"]) == 18
    assert all(row["diagnosis_macro_f1"] is None and row["score_mae"] is None for row in result["metrics"])
    assert all("reference" not in row["text"] and "annotations" not in row["text"] for row in result["records"])
    assert "annotation_source" in client.get(BASE + "/" + launch.json()["id"] + "/export?format=csv").text


def test_human_labels_and_prompt_privacy(engine, indexed, monkeypatch):  # noqa: F811
    cases = load_cases()
    with pytest.raises(ValidationError, match="two independent"):
        TeachingDataset.model_validate({**cases.model_dump(), "annotation_source": "human"})
    calls = []

    def fake_completion(self, messages, schema, limit, **kwargs):
        calls.extend(messages)
        if schema.__name__ == "RubricAssessment":
            return schema(met=[True, True], issue=None)
        return schema(score=100, error_label="correct", next_action="advance")

    monkeypatch.setattr(ModelGateway, "json_completion", fake_completion)
    gateway = ModelGateway(Settings(model_mode="LOCAL", model_name="unit-test"))
    with Session(engine) as db:
        for variant in ("A", "B", "C"):
            prediction = predict_teaching(db, variant, cases.items[0].input.model_dump_json(), gateway)
            assert prediction["prediction"]
            assert bool(prediction["evidence_ids"]) == (variant != "A")
            assert prediction["trace"][-1] == ("explainer" if variant == "C" else "classify")
    assert "reference" not in json.dumps(calls) and "annotations" not in json.dumps(calls)
    rows = [{
        "variant": "A", "prediction": cases.items[0].reference.model_dump_json(),
        "gold": cases.items[0].reference.model_dump_json(), "question_kind": "short_answer",
    }]
    synthetic = teaching_metrics(rows, {"model_mode": "LOCAL", "variants": ["A"]}, 1, "synthetic")[0]
    assert synthetic["reference_matches"] == 1 and synthetic["diagnosis_macro_f1"] is None
    human = teaching_metrics(rows, {"model_mode": "LOCAL", "variants": ["A"]}, 1, "human")[0]
    assert human["score_mae"] == 0 and human["action_accuracy"] == 1
    assert human["diagnosis_macro_f1"] == 0.2  # Five fixed labels, absent classes contribute zero.


def test_fallback_and_learning_question_exclusion(engine, indexed, monkeypatch):  # noqa: F811
    from app.practice_fixtures import FIXTURES

    cases = load_cases()
    changed = cases.model_copy(deep=True)
    changed.items[0].input.question.prompt = FIXTURES["preprocessing"][0].prompt
    with Session(engine) as db, pytest.raises(ValueError, match="learning bank"):
        import_teaching(db, changed)
    monkeypatch.setattr(ModelGateway, "json_completion", lambda *args, **kwargs: None)
    with Session(engine) as db:
        failed = predict_teaching(db, "C", cases.items[0].input.model_dump_json(),
                                  ModelGateway(Settings(model_mode="LOCAL", model_name="unavailable")))
    assert failed["prediction"] is None and failed["degraded"] and failed["actual_mode"] == "DEMO"
