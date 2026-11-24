"""Versioned, source-checked learning modules with explicit question ownership."""

import json
import re
from functools import lru_cache
from hashlib import sha256

from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.course import ROOT
from app.public_bank import PublicBank, verify_upstream
from app.question_bank import Locale, LocalizedText, Slug, Topic

CURRENT_CURRICULUM = "nlp-foundations-v2"
CURRICULA = ROOT / "datasets/curriculum"


class ContentFile(BaseModel):
    file: str
    sha256: str


class SourceRange(BaseModel):
    path: str
    revision: str
    sha256: str
    start: int = Field(ge=1)
    end: int = Field(ge=1)
    excerpt_sha256: str
    note: str


class LearningModule(BaseModel):
    id: Slug
    topic: Topic
    title: LocalizedText
    summary: LocalizedText
    objectives: list[LocalizedText]
    prerequisites: list[Slug]
    order: int
    minutes: int
    question_ids: list[Slug]
    lessons: dict[Locale, ContentFile]
    sources: dict[Locale, list[SourceRange]]


class Curriculum(BaseModel):
    version: Slug
    question_bank_version: Slug
    question_bank: ContentFile
    pass_score: int = Field(ge=0, le=100)
    content_status: str
    modules: list[LearningModule]


def content_file(version: str, file: ContentFile) -> bytes:
    if not re.fullmatch(r"[a-z0-9_-]+", version) or not re.fullmatch(r"[a-z0-9_.-]+", file.file):
        raise ValueError("Invalid curriculum content path")
    raw = (CURRICULA / version / file.file).read_bytes()
    if sha256(raw).hexdigest() != file.sha256:
        raise ValueError("Curriculum content checksum mismatch")
    return raw


def verified_excerpt(source: SourceRange, raw: bytes | None = None) -> str:
    if not re.fullmatch(r"chapters/(en|zh-CN)/chapter\d+/\d+\.mdx", source.path):
        raise ValueError("Invalid source path")
    raw = raw if raw is not None else (ROOT / ".cache/hf-course" / source.path.replace("/", "_")).read_bytes()
    if sha256(raw).hexdigest() != source.sha256:
        raise ValueError("Course source checksum mismatch")
    lines = raw.decode("utf-8").splitlines()
    if not 1 <= source.start <= source.end <= len(lines):
        raise ValueError("Invalid course source range")
    excerpt = "\n".join(lines[source.start - 1:source.end])
    if sha256(excerpt.encode()).hexdigest() != source.excerpt_sha256:
        raise ValueError("Course excerpt checksum mismatch")
    return excerpt


def readable_markdown(value: str, initial: list[bool] | None = None) -> str:
    """Strip non-executable MDX wrappers while retaining prose and complete code fences."""
    # The pinned Chinese dynamic-padding page contains one duplicate opening fence.
    marker = chr(96) * 3
    value = value.replace(marker + "py:\n\n" + marker + "py", marker + "py")
    lines, framework = [], list(initial or [])
    fence, in_tag = False, False
    for line in value.splitlines():
        stripped = line.strip()
        if stripped.startswith("{#if "):
            framework.append('"pt"' in stripped or "'pt'" in stripped)
            continue
        if stripped.startswith("{:else}"):
            if framework:
                framework[-1] = not framework[-1]
            continue
        if stripped.startswith("{/if}"):
            if framework:
                framework.pop()
            continue
        if framework and not all(framework):
            continue
        if stripped.startswith(chr(96) * 3):
            fence = not fence
            lines.append(line)
            continue
        if fence:
            lines.append(line)
            continue
        # Some pinned translations contain duplicated, numbered fence markup.
        # Remove only a whole artifact line outside code; raw bytes stay verified.
        if re.fullmatch(r"\d+\s+`{3}[a-z]+\s+\d+\s+`{3}[a-z]+[:\uFF1A]", stripped):
            continue
        if in_tag:
            in_tag = not stripped.endswith(">")
            continue
        if stripped.startswith("<"):
            in_tag = not stripped.endswith(">")
            continue
        if stripped.startswith(("import ", "{#", "{:", "{/")):
            continue
        line = re.sub(r"\[\[[^\]]*\]\]", "", line)
        line = re.sub(r"\]\(/course/", "](https://huggingface.co/learn/llm-course/", line)
        lines.append(line)
    if fence:
        raise ValueError("Course excerpt cuts through a code block")
    return "\n".join(lines).strip()


def source_markdown(source: SourceRange) -> str:
    excerpt = verified_excerpt(source)
    lines = (ROOT / ".cache/hf-course" / source.path.replace("/", "_")).read_text(encoding="utf-8").splitlines()
    stack, fence = [], False
    for line in lines[:source.start - 1]:
        value = line.strip()
        if value.startswith(chr(96) * 3):
            fence = not fence
        elif not fence:
            if value.startswith("{#if "):
                stack.append('"pt"' in value or "'pt'" in value)
            elif value.startswith("{:else}") and stack:
                stack[-1] = not stack[-1]
            elif value.startswith("{/if}") and stack:
                stack.pop()
    if fence:
        raise ValueError("Course excerpt starts inside a code block")
    return readable_markdown(excerpt, stack)


def bank_for(catalog: Curriculum) -> PublicBank:
    bank = PublicBank.model_validate_json(content_file(catalog.version, catalog.question_bank))
    if bank.version != catalog.question_bank_version:
        raise ValueError("Curriculum question bank version mismatch")
    return bank


def verify_catalog(catalog: Curriculum) -> None:
    bank = bank_for(catalog)
    verify_upstream(bank)
    questions = {q.id: q for q in bank.questions}
    found, module_ids = set(), set()
    course_manifest = json.loads((ROOT / "datasets/course.json").read_text(encoding="utf-8"))
    approved_sources = {(s["path"], s["sha256"]) for s in course_manifest["files"]}
    for module in sorted(catalog.modules, key=lambda m: m.order):
        if module.id in module_ids or any(p not in module_ids for p in module.prerequisites):
            raise ValueError("Duplicate module or invalid prerequisite order")
        module_ids.add(module.id)
        if set(module.lessons) != {"zh", "en"} or set(module.sources) != {"zh", "en"}:
            raise ValueError("Missing bilingual module content")
        if not any(q.kind == "mcq" and q.id in module.question_ids for q in bank.questions):
            raise ValueError("Module requires a multiple-choice check")
        for qid in module.question_ids:
            if qid in found or qid not in questions or questions[qid].topic != module.topic:
                raise ValueError("Duplicate, unknown or cross-topic module question")
            found.add(qid)
        for locale in ("en", "zh"):
            content_file(catalog.version, module.lessons[locale])
            if not module.sources[locale]:
                raise ValueError("Module has no course sources")
            for source in module.sources[locale]:
                if (source.path, source.sha256) not in approved_sources or source.revision != course_manifest["revision"]:
                    raise ValueError("Module source is not in the pinned course manifest")
                source_markdown(source)
    if found != set(questions):
        raise ValueError("Some course questions do not belong to a learning module")


@lru_cache(maxsize=8)
def load_catalog(version: str = CURRENT_CURRICULUM) -> Curriculum:
    if not re.fullmatch(r"[a-z0-9_-]+", version):
        raise ValueError("Invalid curriculum version")
    catalog = Curriculum.model_validate_json((CURRICULA / version / "catalog.json").read_bytes())
    if catalog.version != version:
        raise ValueError("Curriculum version mismatch")
    verify_catalog(catalog)
    return catalog


def catalog_for_bank(bank_version: str) -> Curriculum | None:
    for path in sorted(CURRICULA.glob("*/catalog.json"), reverse=True):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("question_bank_version") == bank_version:
            return load_catalog(data["version"])
    return None


def get_module(module_id: str, version: str = CURRENT_CURRICULUM) -> LearningModule:
    module = next((m for m in load_catalog(version).modules if m.id == module_id), None)
    if module is None:
        raise ValueError("Unknown learning module")
    return module


def module_url(module: LearningModule, version: str = CURRENT_CURRICULUM) -> str:
    return f"/learn/{module.topic}/modules/{module.id}?curriculum={version}"


def module_lesson(module_id: str, locale: Locale, version: str = CURRENT_CURRICULUM) -> dict:
    module = get_module(module_id, version)
    return {
        "id": module.id, "topic": module.topic, "version": version,
        "title": getattr(module.title, locale), "summary": getattr(module.summary, locale),
        "objectives": [getattr(o, locale) for o in module.objectives],
        "markdown": content_file(version, module.lessons[locale]).decode("utf-8"),
        "sources": [{
            "id": f"source-{i}", "note": s.note, "markdown": source_markdown(s),
            "source_url": f"https://github.com/huggingface/course/blob/{s.revision}/{s.path}#L{s.start}-L{s.end}",
            "line_start": s.start, "line_end": s.end, "locale": locale,
        } for i, s in enumerate(module.sources[locale])],
    }


def register_catalog(db: Session, catalog: Curriculum) -> None:
    digest = sha256(catalog.model_dump_json().encode()).hexdigest()
    db.execute(text("INSERT INTO curriculum_versions (version, sha256) VALUES (:version, :digest) ON CONFLICT DO NOTHING"),
               {"version": catalog.version, "digest": digest})
    stored = db.scalar(text("SELECT sha256 FROM curriculum_versions WHERE version = :version"), {"version": catalog.version})
    if stored != digest:
        raise ValueError("Curriculum version is frozen")


def registered_catalog(db: Session, version: str = CURRENT_CURRICULUM) -> Curriculum:
    catalog = load_catalog(version)
    digest = db.scalar(text("SELECT sha256 FROM curriculum_versions WHERE version = :version"), {"version": version})
    if digest != sha256(catalog.model_dump_json().encode()).hexdigest():
        raise ValueError("Curriculum is unavailable or has changed")
    return catalog


if __name__ == "__main__":
    from sqlalchemy.orm import Session

    from app.config import Settings
    from app.db import make_engine
    from app.public_bank import import_public_bank

    catalog = load_catalog()
    with Session(make_engine(Settings())) as db, db.begin():
        import_public_bank(db, bank_for(catalog))
        register_catalog(db, catalog)
    print(f"Verified {len(catalog.modules)} modules and {len(bank_for(catalog).questions)} question bindings.")
