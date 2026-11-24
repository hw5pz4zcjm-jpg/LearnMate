import pytest

from app.curriculum import bank_for, load_catalog
from app.public_bank import verify_upstream


def test_base_model_question_keeps_the_same_scope_in_both_languages():
    bank = bank_for(load_catalog())
    question = next(q for q in bank.questions if q.id == "hf-c2-q2")
    assert "base Transformer" in question.prompt.en
    assert "基础" in question.prompt.zh and "隐藏状态" in question.prompt.zh


def test_upstream_explanation_cannot_drift_from_the_pinned_source():
    bank = bank_for(load_catalog()).model_copy(deep=True)
    question = next(q for q in bank.questions if q.source_kind == "upstream_quiz")
    question.option_explanations[question.correct_option].en = "An unrelated explanation."
    with pytest.raises(ValueError, match="explanation"):
        verify_upstream(bank)

def test_original_code_markup_artifacts_are_removed_without_changing_code():
    from app.curriculum import module_lesson, readable_markdown

    source = "Explanation\n264\t" + chr(96) * 3 + "python\t\t265\t" + chr(96) * 3 + "python：\n\n"
    code = chr(96) * 3 + "python\nprint(outputs.logits.shape)\n" + chr(96) * 3
    rendered = readable_markdown(source + code)
    assert "264" not in rendered and "265" not in rendered
    assert code in rendered and "Explanation" in rendered
    lesson = module_lesson("representations-heads", "zh")
    assert all("264\t" not in s["markdown"] for s in lesson["sources"])
