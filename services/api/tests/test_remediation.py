from fastapi.testclient import TestClient
from test_learning import ORIGIN, login, post, submit
from test_open_practice import open_settings  # noqa: F401

from app.main import create_app
from app.question_bank import LocalizedContent


def test_wrong_option_basis_changes_ranking_and_excludes_seen_and_same_stems():
    from app.open_bank import load_open_bank, stem_key
    from app.remediation import choose_recommendation

    seed = next(q for q in load_open_bank().questions if q.skill == "tokenization")
    def local(text):
        return LocalizedContent(en=text, zh=text)
    original = seed.model_copy(deep=True)
    original.id = "original"
    original.option_explanations = {
        "wrong-padding": local("Padding fills shorter sequences to a common batch length."),
        "wrong-vocabulary": local("A vocabulary maps known tokens to distinct integer identifiers."),
    }
    padding = seed.model_copy(deep=True)
    padding.id, padding.prompt, padding.explanation = "padding-new", local("How does padding set batch length?"), local("Shorter sequences receive padding.")
    vocab = seed.model_copy(deep=True)
    vocab.id, vocab.prompt, vocab.explanation = "vocab-new", local("How are integer identifiers assigned in a vocabulary?"), local("Each known token maps to one distinct identifier.")
    other = vocab.model_copy(deep=True)
    other.id, other.skill = "unrelated", "metrics"
    first = choose_recommendation(original, "wrong-padding", [padding, vocab, other], set(), set())
    second = choose_recommendation(original, "wrong-vocabulary", [padding, vocab, other], set(), set())
    assert first.question_id == padding.id and second.question_id == vocab.id
    assert first.match_basis == "option_explanation"
    assert first.diagnosis.en != second.diagnosis.en
    excluded = choose_recommendation(original, "wrong-padding", [padding, vocab], {padding.id}, {stem_key(vocab.prompt.en)})
    assert excluded.status == "exhausted" and excluded.question_id is None
    duplicate = padding.model_copy(deep=True)
    duplicate.id, duplicate.prompt = "same-stem-new-id", original.prompt
    assert choose_recommendation(original, "wrong-padding", [duplicate], set(), set()).status == "exhausted"
    weak = choose_recommendation(original, "no-why", [vocab], set(), set())
    assert weak.match_basis == "same_skill" and weak.diagnosis is None


def test_report_recommends_different_question_private_idempotent_and_not_full_score(open_settings, monkeypatch):  # noqa: F811
    from app.open_bank import load_open_bank

    with TestClient(create_app(open_settings), base_url=ORIGIN) as client:
        login(client, "student-a")
        started = post(client, "/api/sessions", topic="preprocessing", source="open_bank", skill="tokenization", kind="mcq").json()
        keys = {q.id: q.correct_option for q in load_open_bank().questions}
        question, seen = started["question"], set()
        while question:
            seen.add(question["id"])
            wrong = next(o["id"] for o in question["options"] if o["id"] != keys[question["id"]])
            response = submit(client, started["id"], question["id"], wrong)
            assert response.status_code == 200, response.text
            question = response.json()["next_question"]
        path = "/api/sessions/" + started["id"]
        # Two available variants make active-child reservation observable after one is finished.
        bank = load_open_bank()
        pool = [q for q in bank.questions if q.skill == "tokenization" and q.id not in seen][:2]
        monkeypatch.setattr("app.practice_review.stored_open_bank", lambda db, version=None: bank.model_copy(update={"questions": pool}))
        report = client.get(path + "/summary").json()
        item = next(i for i in report["items"] if i["recommendation"]["status"] == "available")
        recommendation = item["recommendation"]
        assert recommendation["question_id"] not in seen
        assert recommendation["prompt"]["en"] != item["prompt"]["en"]
        response = post(client, path + "/recommendation", question_id=item["question_id"])
        assert response.status_code == 201, response.text
        next_round = response.json()
        assert next_round["total"] == 1
        assert next_round["question"]["id"] == recommendation["question_id"]
        assert post(client, path + "/recommendation", question_id=item["question_id"]).json()["id"] == next_round["id"]
        assert client.get("/api/sessions/" + next_round["id"]).json()["question"]["id"] == recommendation["question_id"]
        retry = post(client, path + "/retry").json()
        assert retry["id"] != next_round["id"] and retry["total"] == len(seen)
        another = next(i for i in client.get(path + "/summary").json()["items"]
                       if i["question_id"] != item["question_id"] and i["recommendation"]["status"] == "available")
        second = post(client, path + "/recommendation", question_id=another["question_id"]).json()
        assert second["id"] != next_round["id"]
        assert submit(client, next_round["id"], recommendation["question_id"], keys[recommendation["question_id"]]).status_code == 200
        refreshed = client.get(path + "/summary").json()
        active = next(i for i in refreshed["items"] if i["question_id"] == another["question_id"])["recommendation"]
        assert active["status"] == "available" and active["resume_session_id"] == second["id"]
        assert post(client, path + "/recommendation", question_id=another["question_id"]).json()["id"] == second["id"]
        login(client, "student-b")
        assert post(client, path + "/recommendation", question_id=item["question_id"]).status_code == 404
        assert client.get(path + "/summary").status_code == 404
