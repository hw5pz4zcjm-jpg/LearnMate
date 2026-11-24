import pytest
from test_content import indexed  # noqa: F401
from test_evaluation import login


@pytest.mark.usefixtures("indexed")
def test_reading_sources_pages_and_scope(client):
    path = "/api/topics/preprocessing/materials"
    assert client.get(path).status_code == 401
    login(client, "student-a")
    response = client.get(path, params={"locale": "en"})
    assert response.status_code == 200
    sources = response.json()
    assert len(sources) >= 2
    assert all(source["locale"] == "en" and source["topic"] == "preprocessing" for source in sources)
    source = sources[0]
    passages = path + "/" + source["id"] + "/passages"
    first = client.get(passages, params={"locale": "en", "limit": 6}).json()
    second = client.get(passages, params={"locale": "en", "limit": 6, "offset": 6}).json()
    assert first["total"] == source["evidence_count"]
    assert len(first["items"]) == 6 and second["items"]
    assert first["items"][-1]["line_end"] < second["items"][0]["line_start"]
    assert len({item["id"] for item in first["items"] + second["items"]}) == 12
    assert first == client.get(passages, params={"locale": "en", "limit": 6}).json()
    assert all("#L" in item["source_url"] for item in first["items"])
    assert client.get(passages, params={"locale": "zh"}).status_code == 404
    assert client.get(passages.replace("/preprocessing/", "/evaluation/"), params={"locale": "en"}).status_code == 404
    assert client.get(passages, params={"locale": "en", "offset": -1}).status_code == 422
    assert client.get(passages, params={"locale": "en", "offset": 10000}).json()["items"] == []
