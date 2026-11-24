import json

import pytest

from app.course import ROOT


def test_curriculum_binds_every_question_and_preserves_source_code():
    from app.curriculum import (
        load_catalog,
        module_lesson,
        verified_excerpt,
        verify_catalog,
    )

    catalog = load_catalog()
    verify_catalog(catalog)
    assert len(catalog.modules) == 10
    bank = json.loads((ROOT / "datasets/public-course-bank.json").read_text(encoding="utf-8"))
    mapped = [qid for module in catalog.modules for qid in module.question_ids]
    assert len(mapped) == len(set(mapped)) == len(bank["questions"]) == 43
    for module in catalog.modules:
        for locale in ("en", "zh"):
            lesson = module_lesson(module.id, locale)
            assert lesson["objectives"] and lesson["markdown"] and lesson["sources"]
            assert all(source["markdown"].strip() for source in lesson["sources"])
    token = module_lesson("token-vocabulary", "en")
    assert any("```" in s["markdown"] for s in token["sources"])
    source = catalog.modules[0].sources["en"][0]
    with pytest.raises(ValueError, match="checksum"):
        verified_excerpt(source, raw=b"unexpected source")


def test_curriculum_rejects_cross_topic_and_duplicate_questions():
    from app.curriculum import load_catalog, verify_catalog

    catalog = load_catalog().model_copy(deep=True)
    catalog.modules[0].question_ids.append(catalog.modules[-1].question_ids[0])
    with pytest.raises(ValueError):
        verify_catalog(catalog)
