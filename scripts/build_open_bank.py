"""Reproduce the selected public knowledge bank from a pinned upstream cache."""

import json
import re
import shutil
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services/api"))
from app.open_bank import OPEN_ROOT, OPEN_VERSION, OpenBank, bank_digest, stem_key  # noqa: E402

REVISION = "75dab4b8e0f0d65fff03404744ec45f0df7bc756"
REPOSITORY = "https://github.com/mtoan651/ml-recall"
CACHE = ROOT / ".cache/ml-recall-audit"
SELECTED = {
    "nlp": None, "llm": None,
    "dl": {"neural-networks", "training", "frameworks", "rnn", "transformers", "transfer-learning", "architectures", "xai"},
    "ml": {"ml-basics", "data-prep", "metrics", "linear-regression", "logistic-regression",
           "classification", "nonparametric", "svm", "probabilistic-models", "learning-theory", "dim-reduction", "clustering", "trees-ensembles"},
    "math": {"probability", "statistics", "information-theory", "linear-algebra", "optimization"},
    "practice": {"huggingface", "pytorch", "numpy"},
}
LICENSES = {
    "MIT": "https://opensource.org/license/mit",
    "Apache-2.0": "https://www.apache.org/licenses/LICENSE-2.0",
    "CC-BY-4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC-BY-SA-4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC-BY-SA-3.0": "https://creativecommons.org/licenses/by-sa/3.0/",
    "CC-BY-NC-SA-4.0": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
}


def text_value(value):
    return str(value)


def topic_for(domain, topic):
    if topic in {"tokenization", "text-representation", "data-prep", "numpy"}:
        return "preprocessing"
    if domain == "math" or topic in {"metrics", "learning-theory", "ml-basics", "alignment"}:
        return "evaluation"
    return "classification"


def main():
    base = CACHE / "src/content"
    if (CACHE / "revision.txt").read_text().strip() != REVISION:
        raise ValueError("Cache revision does not match the pinned source")
    sources = {s["id"]: s for s in yaml.safe_load((base / "sources.yaml").read_text(encoding="utf-8"))["sources"]}
    course = json.loads((ROOT / "datasets/public-course-bank.json").read_bytes())
    seen = {stem_key(q["prompt"]["en"]) for q in course["questions"]}
    questions, records, files, rejected = [], [], {}, Counter()
    previous_manifest = OPEN_ROOT / "history/open-ml-recall-v2/manifest.json"
    previous_files = set(json.loads(previous_manifest.read_bytes())["source_files"])
    # Existing source order wins duplicate stems so every frozen v2 question survives.
    paths = sorted((base / "quizzes").rglob("*.yaml"), key=lambda p: (p.relative_to(CACHE).as_posix() not in previous_files, p.as_posix()))
    for path in paths:
        raw = path.read_bytes()
        data = yaml.safe_load(raw)
        domain, topic = data["domain"], data["topic"]
        if domain not in SELECTED or SELECTED[domain] is not None and topic not in SELECTED[domain]:
            continue
        relative = path.relative_to(CACHE).as_posix()
        lines = raw.decode("utf-8").splitlines()
        for q in data["questions"]:
            source = sources[q["source"]["id"]]
            if q["type"] not in {"single", "true_false"}:
                rejected["not_single_answer"] += 1
                continue
            if source["usage"] not in {"adapt", "original"} or source["license"] not in LICENSES:
                rejected["unapproved_license_or_usage"] += 1
                continue
            if q.get("status") != "reviewed" or not q.get("references"):
                rejected["no_review_or_reference"] += 1
                continue
            correct = [str(i) for i, o in enumerate(q["options"]) if o.get("correct") is True]
            if len(correct) != 1 or len({text_value(o["text"]) for o in q["options"]}) != len(q["options"]):
                rejected["invalid_key_or_duplicate_option"] += 1
                continue
            if q.get("figure") or "![" in q["question"] or re.search(r"<img|includegraphics|(?:above|below|following) (?:figure|diagram)", q["question"], re.I):
                rejected["external_visual_context"] += 1
                continue
            key = stem_key(q["question"])
            if key in seen:
                rejected["duplicate_stem"] += 1
                continue
            seen.add(key)
            # JSON records preserve only selected licensed items, never private sibling questions.
            qid = "or-" + q["id"]
            starts = [i for i, line in enumerate(lines) if re.match(r"\s*- id: ['\"]?" + re.escape(q["id"]) + r"['\"]?\s*$", line)]
            if len(starts) != 1:
                raise ValueError("Question line range is not unique: " + q["id"])
            start = starts[0]
            end = next((i for i in range(start + 1, len(lines)) if re.match(r"  - id:", lines[i])), len(lines))
            source_url = q["source"].get("url") or source.get("url")
            if not source_url or not source_url.startswith("https://"):
                raise ValueError("Missing public source URL: " + qid)
            explanation = q["explanation"].strip()
            def local(s):
                return {"en": s, "zh": s}
            # Chinese UI explicitly displays English-original badge, never counts a translation.
            item = dict(
                id=qid, topic=topic_for(domain, topic), concept_id=topic,
                difficulty={"easy": "foundation", "medium": "standard", "hard": "advanced"}[q["difficulty"]],
                kind="mcq", prompt=local(q["question"]),
                options=[{"id": str(i), "text": local(text_value(o["text"]))} for i, o in enumerate(q["options"])],
                correct_option=correct[0], explanation=local(explanation),
                hint=local("Read the question constraints carefully and distinguish the concepts in each option."),
                option_explanations={str(i): local(o["why"].strip()) for i, o in enumerate(q["options"]) if o.get("why")},
                skill=topic, skill_title=data["title"],
                origin=dict(language="en", license=source["license"], source_id=source["id"],
                            source_url=source_url, snapshot_url=f"{REPOSITORY}/blob/{REVISION}/{relative}#L{start + 1}-L{end}",
                            review_status="upstream_ai_checked" if q.get("reviewed_by") == "claude" else "upstream_human_checked",
                            reviewed_by=q.get("reviewed_by", "unspecified"),
                            references=[{k: text_value(v) for k, v in r.items()} for r in q["references"]]),
            )
            questions.append(item)
            records.append({"id": qid, "path": relative, "line_start": start + 1, "line_end": end, "question": q})
            files[relative] = sha256(raw).hexdigest()
    bank = OpenBank(version=OPEN_VERSION, revision=REVISION, licenses=LICENSES, questions=questions)
    OPEN_ROOT.mkdir(parents=True, exist_ok=True)
    for name in ("LICENSE-CONTENT.md", "THIRD_PARTY_NOTICES.md", "src/content/sources.yaml"):
        target = OPEN_ROOT / Path(name).name
        if name.endswith(".md"):
            # Preserve the upstream notices and adapt links to our flat, case-sensitive layout.
            notice = (CACHE / name).read_bytes()
            notice = notice.replace(b"](LICENSE)", f"]({REPOSITORY}/blob/{REVISION}/LICENSE)".encode())
            notice = notice.replace(b"](src/content/sources.yaml)", b"](sources.yaml)")
            notice = notice.replace(b"](LICENSES/", b"](licenses/")
            target.write_bytes(notice)
        else:
            shutil.copyfile(CACHE / name, target)
    license_dir = OPEN_ROOT / "licenses"
    license_dir.mkdir(exist_ok=True)
    shutil.copyfile(CACHE / "LICENSES/Apache-2.0.txt", license_dir / "Apache-2.0.txt")
    for license_id, url in LICENSES.items():
        if license_id.startswith("CC-"):
            target = license_dir / (license_id + ".txt")
            if not target.exists():
                target.write_text(license_id + "\nCanonical license and legal code: " + url + "legalcode\nAttribution: see ../THIRD_PARTY_NOTICES.md and each question origin.\nChanges: format conversion only; see ../manifest.json.\n", encoding="utf-8")
    records_raw = json.dumps(records, ensure_ascii=False, indent=2).encode("utf-8")
    bank_raw = bank.model_dump_json(indent=2).encode("utf-8")
    (OPEN_ROOT / "source-records.json").write_bytes(records_raw)
    (OPEN_ROOT / "questions.json").write_bytes(bank_raw)
    manifest = dict(version=OPEN_VERSION, repository=REPOSITORY, revision=REVISION,
                    canonical_sha256=bank_digest(bank),
                    bank_sha256=sha256(bank_raw).hexdigest(), records_sha256=sha256(records_raw).hexdigest(),
                    license_files={str(p.relative_to(OPEN_ROOT)).replace("\\", "/"): sha256(p.read_bytes()).hexdigest()
                                   for p in [*license_dir.glob("*"), OPEN_ROOT / "LICENSE-CONTENT.md", OPEN_ROOT / "THIRD_PARTY_NOTICES.md", OPEN_ROOT / "sources.yaml"]},
                    source_files=files, selected=len(questions), course_unique=43,
                    total_unique=len(questions) + 43, rejected=dict(rejected),
                    review_note="Upstream predominantly AI-checked; independent local human review pending.")
    (OPEN_ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"selected": len(questions), "total_unique": len(questions) + 43, "rejected": rejected,
                      "skills": len({q.skill for q in bank.questions})}, ensure_ascii=False))


if __name__ == "__main__":
    main()
