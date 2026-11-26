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
            "self_assessment": {"confidence": "medium", "reason": {"en": "Check the suggested activity against actual performance.", "zh": "结合实际练习结果检查建议是否合适。"}},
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
    assert low.trace == ["collect_state", "retrieve_evidence", "diagnose_plan", "validate_plan", "assess_recommendation"]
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


def test_vague_reason_cannot_make_clarification_block_an_available_activity():
    from app.personalized_graph import TeachingDecision, run_plan, valid_decision
    load, retrieve = tools(0.2)
    context, pool = load(), retrieve(load())
    context.student_reason = "I guessed randomly."
    clarify = TeachingDecision(action="clarify", reason={"en": "Explain first.", "zh": "先解释。"},
        hypothesis={"en": "Need more information.", "zh": "还需信息。"})
    assert not valid_decision(clarify, context, pool)
    class ClarifyingGateway(FakeGateway):
        def json_completion(self, *args, **kwargs):
            return clarify
    result = run_plan(lambda: context, lambda _: pool, ClarifyingGateway())
    assert result.decision.action != "clarify"
    assert result.decision.candidate_id or pool.lesson_url
    assert result.recommendation_assessment.probability is None
    assert result.recommendation_assessment.calibrated is False
    assert result.recommendation_assessment.invite_more_context is True


def test_no_new_question_can_still_recommend_own_answer_explanation():
    from app.personalized_graph import Retrieval, run_plan
    load, _ = tools(0.2)
    pool = Retrieval(candidates=[], evidence=[], answer_review_url="/practice/owned/results#review-original")
    run = run_plan(load, lambda _: pool, FakeGateway(invalid=True))
    assert run.decision.action == "review"
    assert run.retrieval.answer_review_url.endswith("#review-original")
    assert run.recommendation_assessment.probability is None


def test_model_effectiveness_assessment_is_not_a_calibrated_success_probability():
    from app.personalized_graph import run_plan
    class ConfidentGateway(FakeGateway):
        def json_completion(self, messages, schema, limit, *, validate, **kwargs):
            result = schema.model_validate({"action": "review", "candidate_id": None,
                "reason": {"en": "Review the supplied lesson.", "zh": "复习对应讲义。"},
                "hypothesis": {"en": "Check a possible misunderstanding.", "zh": "检验可能的误解。"},
                "evidence_ids": ["evidence-a"],
                "self_assessment": {"confidence": "high", "reason": {"en": "The lesson directly covers the saved error.", "zh": "讲义直接覆盖所列错题。"}}})
            return result if validate(result) else None
    run = run_plan(*tools(0.8), ConfidentGateway())
    assessment = run.recommendation_assessment
    assert run.decision_source == "local_model"
    assert assessment.confidence == "high" and assessment.invite_more_context is False
    assert assessment.probability is None and assessment.calibrated is False
    assert run.trace[-1] == "assess_recommendation"
