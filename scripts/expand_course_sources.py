"""Add pinned official course text; validate git blobs before recording SHA-256."""

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services/api"))
from app.course import prose_chunks  # noqa: E402

REVISION = "8b893f0ede6c781045692a7f892f25a0c92b4805"
SECTIONS = {1: range(2, 10), 5: range(2, 7), 6: range(2, 9), 7: (2, 3), 8: range(2, 6)}
TOPICS = {1: "classification", 5: "preprocessing", 6: "preprocessing", 7: "classification", 8: "evaluation"}


def read_url(url, maximum):
    with urlopen(Request(url, headers={"User-Agent": "LearnMate-pinned-content-import"}), timeout=25) as response:
        raw = response.read(maximum + 1)
    if len(raw) > maximum:
        raise ValueError("Source exceeds bounded download size")
    return raw


def download_directory(item):
    language, chapter = item
    directory = f"chapters/{language}/chapter{chapter}"
    listing = json.loads(read_url(f"https://api.github.com/repos/huggingface/course/contents/{directory}?ref={REVISION}", 500_000))
    by_name = {entry["name"]: entry for entry in listing}
    result = []
    # The English first chapter was reorganized upstream: section 7 is a quiz,
    # while Chinese sections 7-9 still contain model and limitations lessons.
    sections = range(2, 7) if language == "en" and chapter == 1 else SECTIONS[chapter]
    for section in sections:
        filename = f"{section}.mdx"
        metadata = by_name[filename]
        path = f"{directory}/{filename}"
        cache = ROOT / ".cache/hf-course" / path.replace("/", "_")
        raw = cache.read_bytes() if cache.exists() else read_url(f"https://raw.githubusercontent.com/huggingface/course/{REVISION}/{path}", 1_000_000)
        git_blob = sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        if git_blob != metadata["sha"]:
            raise ValueError(f"Pinned Git blob mismatch: {path}")
        text = raw.decode("utf8")
        chunks = list(prose_chunks(text))
        title = next((line.lstrip("# ") for line in text.splitlines() if line.startswith("#")), "")
        if not chunks or re.search(r"\bquiz\b|测验|小测", title, re.I):
            raise ValueError(f"Selected page is not readable course prose: {path}")
        cache.parent.mkdir(parents=True, exist_ok=True)
        if not cache.exists():
            cache.write_bytes(raw)
        result.append({"path": path, "topic": TOPICS[chapter], "locale": "en" if language == "en" else "zh",
                       "sha256": sha256(raw).hexdigest()})
    return result


def main():
    path = ROOT / "datasets/course.json"
    manifest = json.loads(path.read_bytes())
    if manifest["repository"] != "huggingface/course" or manifest["revision"] != REVISION or manifest["license"] != "Apache-2.0":
        raise ValueError("Unexpected base source or license")
    original = {entry["path"]: entry for entry in manifest["files"]}
    jobs = [(language, chapter) for language in ("en", "zh-CN") for chapter in SECTIONS]
    with ThreadPoolExecutor(max_workers=3) as workers:
        batches = list(workers.map(download_directory, jobs))
    added = 0
    for batch in batches:
        for entry in batch:
            if entry["path"] in original:
                if original[entry["path"]] != entry:
                    raise ValueError("Existing source would change")
            else:
                manifest["files"].append(entry)
                original[entry["path"]] = entry
                added += 1
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(json.dumps({"added_documents": added, "total_documents": len(manifest["files"])}))


if __name__ == "__main__":
    main()
