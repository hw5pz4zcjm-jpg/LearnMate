import re
from collections.abc import Iterator
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import make_engine

ROOT = Path(__file__).resolve().parents[3]
DIMENSIONS = 256
TOPICS = ("preprocessing", "classification", "evaluation")
TOKEN_PATTERN = re.compile(r"[a-z][a-z0-9_-]+|[\u3400-\u9fff]+")
COMMON_TERMS = frozenset("the and are for with from this that what how can about you into your".split())
HEADING = re.compile(r"^#{1,6}\s+(.+)")
SOURCE_PATH = re.compile(r"chapters/(?:en|zh-CN)/chapter\d+/\d+\.mdx")


class Evidence(BaseModel):
    id: str
    title: str
    heading: str
    body: str
    source_url: str
    line_start: int
    line_end: int
    locale: str


def terms(value: str) -> set[str]:
    result = set()
    for token in TOKEN_PATTERN.findall(value.lower()):
        if token.isascii():
            if token not in COMMON_TERMS:
                result.add(token)
        else:
            result.update(token[i:i + 2] for i in range(max(1, len(token) - 1)))
    return result


def vector(tokens: set[str]) -> str:
    buckets = [0] * DIMENSIONS
    for token in tokens:
        bucket = int.from_bytes(sha256(token.encode()).digest()[:4]) % DIMENSIONS
        buckets[bucket] += 1
    return "[" + ",".join(map(str, buckets)) + "]"


def prose_chunks(content: str) -> Iterator[tuple[str, str, int, int]]:
    heading = ""
    paragraph: list[str] = []
    first = 1
    fence: str | None = None
    quiz_depth: int | None = None
    comment_end: str | None = None
    in_tag = False

    for index, raw in enumerate([*content.splitlines(), ""], 1):
        line = raw.strip()
        marker = HEADING.match(line) if not (fence or comment_end or in_tag) else None
        boundary = not line or bool(marker) or line.startswith(("```", "~~~", "<", "{/*", "import "))
        if paragraph and (boundary or len(paragraph) >= 12):
            yield heading, "\n".join(paragraph), first, index - 1
            paragraph = []
        if comment_end:
            if comment_end in line:
                comment_end = None
            continue
        if fence:
            if line.startswith(fence):
                fence = None
            continue
        if in_tag:
            if line.endswith(">"):
                in_tag = False
            continue
        if marker:
            depth = len(line) - len(line.lstrip("#"))
            if quiz_depth is None or depth <= quiz_depth:
                heading = marker[1].split("[[")[0].strip()
                quiz_depth = depth if any(
                    name in heading.lower() for name in ("quiz", "测验", "小测")
                ) else None
            continue
        if quiz_depth:
            continue
        if line.startswith(("<!--", "{/*")):
            ending = "-->" if line.startswith("<!--") else "*/}"
            comment_end = None if ending in line else ending
        elif line.startswith(("```", "~~~")):
            fence = line[:3]
        elif line.startswith("<"):
            in_tag = not line.endswith(">")
        elif not boundary:
            if not paragraph:
                first = index
            paragraph.append(raw)


def download_checked(base_url: str, path: str, expected: str, cache: Path) -> str:
    local = cache / path.replace("/", "_")
    if local.is_file():
        data = local.read_bytes()
    else:
        with urlopen(f"{base_url}/{path}", timeout=15) as response:
            data = response.read(1_000_001)
    if len(data) > 1_000_000 or sha256(data).hexdigest() != expected:
        raise ValueError(f"Course file checksum mismatch: {path}")
    cache.mkdir(parents=True, exist_ok=True)
    if not local.is_file():
        local.write_bytes(data)
    return data.decode("utf-8")


def import_course(db: Session, manifest: dict, cache: Path) -> int:
    revision = manifest["revision"]
    if manifest["repository"] != "huggingface/course" or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Unknown course revision")
    base_url = f"https://raw.githubusercontent.com/huggingface/course/{revision}"
    license_text = download_checked(base_url, "LICENSE", manifest["license_sha256"], cache)
    if "Apache License" not in license_text or manifest["license"] != "Apache-2.0":
        raise ValueError("Course license differs from manifest")

    count = 0
    for source in manifest["files"]:
        path = source["path"]
        if not SOURCE_PATH.fullmatch(path):
            raise ValueError(f"Unexpected course path: {path}")
        content = download_checked(base_url, path, source["sha256"], cache)
        source_id = sha256(f"{revision}:{path}".encode()).hexdigest()[:24]
        title = next((heading for heading, *_ in prose_chunks(content) if heading), path)
        source_url = f"https://github.com/huggingface/course/blob/{revision}/{path}"
        db.execute(text("""
            INSERT INTO materials (id, topic, locale, title, source_path, source_url, revision, license, sha256)
            VALUES (:id, :topic, :locale, :title, :path, :source_url, :revision, :license, :sha256)
            ON CONFLICT (id) DO NOTHING
        """), {**source, "id": source_id, "title": title, "source_url": source_url,
               "revision": revision, "license": manifest["license"]})
        active_ids = []
        for heading, body, start, end in prose_chunks(content):
            tokens = terms(heading + " " + body)
            if len(tokens) < 3:
                continue
            evidence_id = sha256(f"{source_id}:{start}:{end}".encode()).hexdigest()[:24]
            db.execute(text("""
                INSERT INTO chunks (id, material_id, heading, body, line_start, line_end, terms, embedding)
                VALUES (:id, :material_id, :heading, :body, :start, :end, :terms, CAST(:vector AS vector))
                ON CONFLICT (id) DO NOTHING
            """), {"id": evidence_id, "material_id": source_id, "heading": heading, "body": body,
                   "start": start, "end": end, "terms": sorted(tokens), "vector": vector(tokens)})
            active_ids.append(evidence_id)
            count += 1
        db.execute(text("""
            DELETE FROM chunks WHERE material_id = :id AND id != ALL(CAST(:active_ids AS text[]))
        """), {"id": source_id, "active_ids": active_ids})
    return count


def exact_evidence(db: Session, evidence_id: str) -> Evidence | None:
    row = db.execute(text("""
        SELECT c.id, m.title, c.heading, c.body, c.line_start, c.line_end, m.locale,
               CASE WHEN m.raw_content IS NULL THEN m.source_url || '#L' || c.line_start || '-L' || c.line_end
                    ELSE m.source_url || '?start=' || c.line_start || '&end=' || c.line_end END AS source_url
        FROM chunks c JOIN materials m ON c.material_id = m.id
        WHERE c.id = :id
    """), {"id": evidence_id}).mappings().first()
    return Evidence.model_validate(row) if row else None


def retrieve(db: Session, topic: str, locale: str, query: str, limit: int = 5) -> list[Evidence]:
    query_terms = terms(query)
    if not query_terms:
        return []
    rows = db.execute(text("""
        SELECT c.id, m.title, c.heading, c.body, c.line_start, c.line_end, m.locale,
               CASE WHEN m.raw_content IS NULL THEN m.source_url || '#L' || c.line_start || '-L' || c.line_end
                    ELSE m.source_url || '?start=' || c.line_start || '&end=' || c.line_end END AS source_url
        FROM chunks c JOIN materials m ON c.material_id = m.id
        WHERE m.topic = :topic AND m.locale = :locale AND c.terms && CAST(:terms AS text[])
        ORDER BY c.embedding <=> CAST(:vector AS vector), c.id
        LIMIT :limit
    """), {"topic": topic, "locale": locale, "terms": sorted(query_terms),
           "vector": vector(query_terms), "limit": limit}).mappings()
    return [Evidence.model_validate(row) for row in rows]


if __name__ == "__main__":
    import json

    manifest = json.loads((ROOT / "datasets/course.json").read_text(encoding="utf-8"))
    with Session(make_engine(Settings())) as db, db.begin():
        evidence_count = import_course(db, manifest, ROOT / ".cache/hf-course")
    print(f"Indexed {evidence_count} course passages.")
