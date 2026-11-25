from app.curriculum import bank_for, load_catalog
from app.open_bank import load_open_bank
from app.question_bank import LocalizedContent


def test_sentence_pair_mistake_does_not_recommend_unrelated_nlp_task():
    from app.remediation import choose_recommendation

    original = next(q for q in bank_for(load_catalog()).questions if q.id == "mrpc-label")
    seed = next(q for q in load_open_bank().questions if q.skill == "nlp-tasks")
    unrelated = seed.model_copy(deep=True)
    unrelated.id = "unrelated-pos"
    unrelated.prompt = LocalizedContent(en="What is part-of-speech tagging?", zh="What is part-of-speech tagging?")
    unrelated.explanation = LocalizedContent(en="Assign a syntactic role to each word.", zh="Assign a syntactic role to each word.")
    general = unrelated.model_copy(deep=True)
    general.id, general.skill = "unrelated-generic", "classification"
    assert choose_recommendation(original, "wrong", [unrelated, general], set(), set()).status == "exhausted"
    related = seed.model_copy(deep=True)
    related.id = "related-paraphrase"
    related.prompt = LocalizedContent(en="Which sentence pair is a paraphrase?", zh="Which sentence pair is a paraphrase?")
    related.explanation = LocalizedContent(en="MRPC labels sentence pairs by equivalent meaning.", zh="MRPC labels sentence pairs by equivalent meaning.")
    assert choose_recommendation(original, "wrong", [unrelated, related], set(), set()).question_id == related.id
