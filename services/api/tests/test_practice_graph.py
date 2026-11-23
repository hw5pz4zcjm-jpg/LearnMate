import httpx

from app.config import Settings
from app.model_gateway import ModelGateway
from app.practice_fixtures import FIXTURES
from app.practice_graph import practice_graph


def test_offline_fallback_is_bounded_and_does_not_invent_evidence(monkeypatch):
    attempts = []

    def unavailable(url, **kwargs):
        attempts.append(url)
        raise httpx.ConnectTimeout("offline")

    monkeypatch.setattr(httpx, "post", unavailable)
    verdict = practice_graph.invoke({
        "question": FIXTURES["evaluation"][-1], "answer": "Predictions and ground truth labels",
        "locale": "en", "prior_mastery": 0, "wrong_streak": 0, "hints": 0,
        "fetch_evidence": lambda _query: [],
        "gateway": ModelGateway(Settings(model_mode="LOCAL", model_url="http://127.0.0.1:11434", model_name="test")),
    }, config={"recursion_limit": 8})["verdict"]
    assert len(attempts) == 2
    assert verdict.mode == "DEMO" and verdict.degraded
    assert verdict.score == 100
    assert verdict.evidence == []
