import json

import httpx
import pytest
from pydantic import BaseModel

from app.config import Settings
from app.model_gateway import FREE_ORIGIN, OpenRouterGateway


class Decision(BaseModel):
    candidate_id: str


def gateway():
    return OpenRouterGateway(Settings(model_mode="API", model_url=FREE_ORIGIN,
                                      model_name="openrouter/free", model_key="fake-test-key"))


@pytest.mark.parametrize("candidate", ["allowed", "not_in_catalog"])
def test_schema_route_can_recover_with_validated_json(monkeypatch, candidate):
    attempts = []

    def post(url, **kwargs):
        payload = kwargs["json"]
        attempts.append(payload)
        req = httpx.Request("POST", url)
        if payload["response_format"]["type"] == "json_schema":
            return httpx.Response(404, request=req, json={"error": {"message": "No endpoints found"}})
        assert payload["response_format"] == {"type": "json_object"}
        assert "candidate_id" in payload["messages"][0]["content"]
        return httpx.Response(200, request=req, json={"model": "test/mock:free", "choices": [
            {"message": {"content": json.dumps({"candidate_id": candidate})}},
        ]})

    monkeypatch.setattr(httpx, "post", post)
    adapter = gateway()
    result = adapter.json_completion([], Decision, 50, validate=lambda value: value.candidate_id == "allowed")
    if candidate == "allowed":
        assert result and result.candidate_id == "allowed"
    else:
        assert result is None and adapter.failure == "invalid_response"
    assert len(attempts) == 2 and attempts[0]["provider"] == attempts[1]["provider"]
    assert attempts[1]["provider"]["data_collection"] == "deny"
    assert all(price == 0 for price in attempts[1]["provider"]["max_price"].values())


@pytest.mark.parametrize(("status", "limit_source", "failure", "count"), [
    (401, "", "rejected", 1), (402, "", "account_blocked", 1), (429, "", "limited", 1),
    (429, "upstream_provider_shared_pool", "provider_throttled", 1),
    (429, "openrouter_free_tier_per_minute", "minute_limit", 1), (404, "", "no_endpoint", 2),
])
def test_terminal_error_diagnostics_and_retry_limit(monkeypatch, status, limit_source, failure, count):
    calls = []

    def post(url, **kwargs):
        calls.append(url)
        return httpx.Response(status, request=httpx.Request("POST", url),
                              json={"error": {"message": "provider error with private details",
                                              "metadata": {"limit_source": limit_source}}})

    monkeypatch.setattr(httpx, "post", post)
    adapter = gateway()
    assert adapter.json_completion([], Decision, 30) is None
    assert adapter.failure == failure and len(calls) == count
