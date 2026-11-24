"""Local teaching examples. These never enter the reviewed or evaluation datasets."""

from app.question_bank import LocalizedText, Option, PracticeQuestion, Topic

TEST_VERSION = "local-test-v1"


class TestQuestion(PracticeQuestion):
    query: LocalizedText
    keywords: list[list[str]] = []


def localized(en: str, zh: str) -> LocalizedText:
    return LocalizedText(en=en, zh=zh)


def choice(topic: Topic, suffix, concept, difficulty, prompt, correct, distractor, query):
    return TestQuestion(
        id=f"test-{suffix}", topic=topic, concept_id=concept, difficulty=difficulty,
        kind="mcq", prompt=localized(*prompt), query=localized(*query),
        options=[Option(id="a", text=localized(*correct)), Option(id="b", text=localized(*distractor))],
        correct_option="a",
    )


def short(topic: Topic, suffix, concept, prompt, criteria, keywords, query):
    return TestQuestion(
        id=f"test-{suffix}", topic=topic, concept_id=concept, difficulty="advanced",
        kind="short_answer", prompt=localized(*prompt), query=localized(*query),
        rubric=[localized(*criterion) for criterion in criteria], keywords=keywords,
    )


PREP_QUERY = ("subword tokenization", "子词")
CLASS_QUERY = ("paraphrases MRPC", "句子")
EVAL_QUERY = ("accuracy predictions", "准确率")

FIXTURES = {
    "preprocessing": [
        choice("preprocessing", "prep-word", "subwords", "standard",
               ("How can a tokenizer handle a rare long word?", "分词器可以怎样处理罕见长词？"),
               ("Split it into known subwords", "拆成已知子词"), ("Convert it to a class label", "转换成类别标签"),
               PREP_QUERY),
        choice("preprocessing", "prep-vocab", "subwords", "standard",
               ("What makes a subword usable by a fixed tokenizer?", "固定分词器可使用什么样的子词？"),
               ("It has an entry in the vocabulary", "它在词表中有对应条目"),
               ("It is a predicted label", "它是预测标签"), PREP_QUERY),
        choice("preprocessing", "prep-basics", "subwords", "foundation",
               ("What is a token?", "词元是什么？"), ("A unit of text", "文本单位"),
               ("A dataset split", "数据集划分"), PREP_QUERY),
        short("preprocessing", "prep-explain", "subwords",
              ("Explain why a rare word can still be encoded.", "解释罕见词为何仍可编码。"),
              [("It can be split into smaller pieces.", "可以拆成较小片段。"),
               ("The pieces are in the vocabulary.", "这些片段在词表中。")],
              [["split", "pieces", "拆", "子词"], ["vocabulary", "known", "词表"]], PREP_QUERY),
    ],
    "classification": [
        choice("classification", "class-pair", "sentence-pairs", "standard",
               ("What does a paraphrase classifier label?", "释义分类器给什么标注标签？"),
               ("Whether the sentences mean the same thing", "两个句子是否含义相同"),
               ("Whether both sentences have equal length", "两个句子是否等长"), CLASS_QUERY),
        choice("classification", "class-input", "sentence-pairs", "standard",
               ("Which input keeps the relationship between two sentences?", "什么输入保留两个句子的关系？"),
               ("Both sentences as one pair", "将两个句子作为一对输入"),
               ("Only the first sentence", "只输入第一个句子"), CLASS_QUERY),
        choice("classification", "class-basics", "sentence-pairs", "foundation",
               ("What is a class label in this task?", "在此任务中，类别标签是什么？"),
               ("A category for the example", "样本所属类别"),
               ("The number of words", "单词数"), CLASS_QUERY),
        short("classification", "class-explain", "sentence-pairs",
              ("Describe the input and target for paraphrase classification.", "说明释义分类的输入和目标。"),
              [("The input pairs two sentences.", "输入是一对句子。"),
               ("The target says whether they share a meaning.", "目标是判断二者意思是否相同。")],
              [["pair", "sentences", "句对", "两个句子"], ["meaning", "paraphrase", "含义", "意思"]], CLASS_QUERY),
    ],
    "evaluation": [
        choice("evaluation", "eval-prediction", "metrics", "standard",
               ("What do class predictions need to be compared against?", "类别预测应与什么比较？"),
               ("Ground-truth labels", "真实标签"), ("Tokenizer vocabulary", "分词器词表"), EVAL_QUERY),
        choice("evaluation", "eval-holdout", "metrics", "standard",
               ("Which split evaluates a model during development?", "开发期间使用哪个划分评估模型？"),
               ("Validation split", "验证集"), ("Tokenizer vocabulary", "分词词表"), EVAL_QUERY),
        choice("evaluation", "eval-basics", "metrics", "foundation",
               ("What is one supervised classification metric?", "下列哪项是监督分类指标？"),
               ("Accuracy", "准确率"), ("Input length", "输入长度"), EVAL_QUERY),
        short("evaluation", "eval-explain", "metrics",
              ("Explain how to calculate accuracy from model outputs.", "解释如何用模型输出计算准确率。"),
              [("Derive a predicted class for every example.", "为每个样本确定预测类别。"),
               ("Compare with ground truth and report the correct proportion.", "与真实标签比较并计算正确比例。")],
              [["predicted", "prediction", "预测"], ["ground truth", "reference", "labels", "真实", "标签"]], EVAL_QUERY),
    ],
}


# Per-question explanations and manually selected source anchors; never broad retrieval.
def attach_support():
    import json
    from pathlib import Path

    support = json.loads((Path(__file__).resolve().parents[3] / "datasets/practice-support.json").read_text(encoding="utf-8"))
    for questions in FIXTURES.values():
        for question in questions:
            item = support[question.id]
            question.explanation = LocalizedText.model_validate(item["explanation"])
            question.hint = LocalizedText.model_validate(item["hint"])
            question.evidence_ids = item["evidence_ids"]


attach_support()
