from collections.abc import Callable
from typing import Literal, NotRequired, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from app.course import Evidence, terms
from app.model_gateway import ModelGateway, ModelIssue, ModelMode
from app.practice_fixtures import TestQuestion
from app.question_bank import (
    Locale,
    LocalizedContent,
    LocalizedText,
    PracticeQuestion,
    grade_mcq,
)

ErrorLabel = Literal["correct", "concept_confusion", "missing_key_point", "unsupported_claim", "ambiguous"]
Action = Literal["hint", "foundation", "similar", "advance", "clarify"]


class Criterion(BaseModel):
    text: LocalizedText
    met: bool


class Verdict(BaseModel):
    explanation: LocalizedContent | LocalizedText | None = None
    selected_explanation: LocalizedContent | LocalizedText | None = None
    score: int
    correct: bool
    criteria: list[Criterion] = []
    correct_option: str | None = None
    evidence: list[Evidence]
    error_label: ErrorLabel
    misconception: LocalizedContent | LocalizedText | None = None
    next_action: Action
    mode: ModelMode
    degraded: bool
    mastery: int
    trace: list[str]


class PracticeState(TypedDict):
    question: PracticeQuestion
    answer: str
    locale: Locale
    prior_mastery: int
    wrong_streak: int
    hints: int
    fetch_evidence: Callable[[str], list[Evidence]]
    gateway: ModelGateway
    trace: NotRequired[list[str]]
    evidence: NotRequired[list[Evidence]]
    score: NotRequired[int]
    correct: NotRequired[bool]
    correct_option: NotRequired[str | None]
    criteria: NotRequired[list[Criterion]]
    misconception: NotRequired[LocalizedContent | LocalizedText | None]
    model_issue: NotRequired[ModelIssue | None]
    error_label: NotRequired[ErrorLabel]
    next_action: NotRequired[Action]
    mode: NotRequired[ModelMode]
    degraded: NotRequired[bool]
    mastery: NotRequired[int]
    verdict: NotRequired[Verdict]


def intake(state: PracticeState):
    return {"trace": ["intake"]}


def retriever(state: PracticeState):
    question = state["question"]
    field = question.query if isinstance(question, TestQuestion) else question.prompt
    query = getattr(field, state["locale"])
    return {"evidence": state["fetch_evidence"](query), "trace": [*state["trace"], "retriever"]}


def fallback_matches(question: PracticeQuestion, answer: str, locale: Locale) -> list[bool]:
    if isinstance(question, TestQuestion):
        normalized = answer.casefold()
        return [any(term in normalized for term in group) for group in question.keywords]
    answer_terms = terms(answer)
    found = []
    for criterion in question.rubric:
        required = terms(getattr(criterion, locale))
        matched = len(required & answer_terms)
        found.append(bool(required) and matched >= max(1, (len(required) + 1) // 2))
    return found


def grader(state: PracticeState):
    question, answer, locale = state["question"], state["answer"], state["locale"]
    mode: ModelMode = state["gateway"].settings.model_mode
    trace = [*state["trace"], "grader"]
    if question.kind == "mcq":
        correct = grade_mcq(question, answer)
        return {"score": int(correct) * 100, "correct": correct, "correct_option": question.correct_option,
                "criteria": [], "mode": mode, "degraded": False, "trace": trace}

    result = state["gateway"].assess(answer, [getattr(item, locale) for item in question.rubric],
                                     [item.body[:900] for item in state["evidence"]])
    met = result.met if result else fallback_matches(question, answer, locale)
    score = round(100 * sum(met) / len(question.rubric))
    return {"score": score, "correct": score == 100,
            "criteria": [Criterion(text=item, met=matched) for item, matched in zip(question.rubric, met, strict=True)],
            "mode": mode if result else "DEMO", "degraded": mode != "DEMO" and result is None,
            "model_issue": result.issue if result else None, "trace": trace}


def diagnostician(state: PracticeState):
    label: ErrorLabel
    if state["correct"]:
        label = "correct"
    elif state["question"].kind == "mcq":
        label = "concept_confusion"
    elif state.get("model_issue"):
        label = state["model_issue"]
    elif not state["score"] and len(state["answer"].strip()) < 8:
        label = "ambiguous"
    else:
        label = "missing_key_point"
    return {"error_label": label, "misconception": state["question"].option_explanations.get(state["answer"]) if not state["correct"] else None, "trace": [*state["trace"], "diagnostician"]}


def planner(state: PracticeState):
    action: Action
    prior, hints = state["prior_mastery"], state["hints"]
    if state["error_label"] == "ambiguous":
        action, mastery = "clarify", prior
    elif state["correct"]:
        action = "advance" if not hints else "similar"
        mastery = min(100, prior + (20 if not hints else 10))
    elif state["wrong_streak"] >= 1:
        action, mastery = "foundation", max(0, prior - 5)
    else:
        action, mastery = ("hint" if hints else "similar"), max(0, prior - 5)
    return {"next_action": action, "mastery": mastery, "trace": [*state["trace"], "planner"]}


def explainer(state: PracticeState):
    trace = [*state["trace"], "explainer"]
    return {"verdict": Verdict(
        explanation=state["question"].explanation,
        selected_explanation=state["question"].option_explanations.get(state["answer"]),
        score=state["score"], correct=state["correct"], criteria=state["criteria"],
        correct_option=state.get("correct_option"), evidence=state["evidence"],
        misconception=state.get("misconception"), error_label=state["error_label"], next_action=state["next_action"], mode=state["mode"],
        degraded=state["degraded"], mastery=state["mastery"], trace=trace,
    )}


builder = StateGraph(PracticeState)
for node in (intake, retriever, grader, diagnostician, planner, explainer):
    builder.add_node(node.__name__, node)
builder.add_edge(START, "intake")
builder.add_edge("intake", "retriever")
builder.add_edge("retriever", "grader")
builder.add_edge("grader", "diagnostician")
builder.add_edge("diagnostician", "planner")
builder.add_edge("planner", "explainer")
builder.add_edge("explainer", END)
practice_graph = builder.compile()
