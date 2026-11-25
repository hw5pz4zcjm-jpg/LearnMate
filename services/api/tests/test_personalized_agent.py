import json

from app.config import Settings
from app.course import Evidence
from app.knowledge import KnowledgeState, Preferences


class FakeGateway:
    settings = Settings(model_mode="LOCAL", model_name="functional-test-fixture")
    def __init__(self, invalid=False):
        self.inputs = []
        self.invalid = invalid
    def json_completion(self, messages, schema, limit, *, validate, **kwargs):
        assert "candidate_id" in schema.model_json_schema()["required"]
        data = json.loads(messages[-1]["content"])
        self.inputs.append(data)
        if self.invalid:
            return None
        strong = data["student"]["mastery"] > 0.8
        choice = "q-advanced" if strong else None
        result = schema.model_validate({
            "action": "advance" if strong else "review",
            "candidate_id": choice,
            "reason": {"zh": "根据你的独立练习记录安排下一步。", "en": "The next activity uses your independent practice evidence."},
            "hypothesis": {"zh": "这是一项待验证的学习建议。", "en": "This is a hypothesis to check."},
            "evidence_ids": ["evidence-a"],
        })
        return result if validate(result) else None


def tools(mastery):
    from app.personalized_graph import Candidate, Retrieval, StudentContext
    state = StudentContext(
        student=KnowledgeState(skill="tokenization", mastery=mastery, independent_count=4),
        preferences=Preferences(), question_id="original", question="Explain subword tokens.",
        difficulty="standard", correct=False, selected_explanation="An unknown word can be split into subwords.",
        student_reason="I thought every word needed a whole token.",
    )
    pool = Retrieval(
        candidates=[Candidate(id="q-advanced", version="open-test", topic="preprocessing", difficulty="advanced", prompt="How does BPE merge tokens?", language="en")],
        evidence=[Evidence(id="evidence-a", title="Checked source", heading="Subwords", body="Rare words can be split.", source_url="https://example.com/source", line_start=1, line_end=2, locale="en")],
        lesson_url="/learn/preprocessing/modules/token-vocabulary#lesson",
    )
    return lambda: state, lambda _student: pool


def test_graph_really_uses_each_student_state_and_saves_model_basis():
    from app.personalized_graph import run_plan
    gateway = FakeGateway()
    low = run_plan(*tools(0.2), gateway)
    high = run_plan(*tools(0.9), gateway)
    assert low.decision.action == "review" and high.decision.action == "advance"
    assert high.decision.candidate_id == "q-advanced"
    assert low.decision_source == high.decision_source == "local_model"
    assert low.trace == ["collect_state", "retrieve_evidence", "diagnose_plan", "validate_plan"]
    assert gateway.inputs[0]["student"]["mastery"] != gateway.inputs[1]["student"]["mastery"]
    assert gateway.inputs[0]["student_reason"]


def test_invalid_or_unavailable_model_is_explicit_fallback():
    from app.personalized_graph import TeachingDecision, run_plan, valid_decision
    load, retrieve = tools(0.2)
    pool = retrieve(load())
    forged = TeachingDecision(action="similar", candidate_id="invented", reason={"zh": "测试", "en": "Fixture"},
                              hypothesis={"zh": "测试", "en": "Fixture"}, evidence_ids=["invented"])
    assert not valid_decision(forged, load(), pool)
    result = run_plan(load, retrieve, FakeGateway(invalid=True))
    assert result.decision_source == "rule_fallback" and result.degraded
    assert result.decision.candidate_id == "q-advanced"


def test_demo_mode_does_not_attempt_external_inference():
    from app.personalized_graph import run_plan
    gateway = FakeGateway()
    gateway.settings = Settings(model_mode="DEMO")
    result = run_plan(*tools(0.2), gateway)
    assert not gateway.inputs and result.decision_source == "rule_fallback"
