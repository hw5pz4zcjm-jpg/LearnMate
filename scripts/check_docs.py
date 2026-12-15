"""Check local Markdown targets against the case-sensitive Git index."""
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\]\(([^)\s]+)\)")
FENCE = re.compile(r"^\s*(?:\x60{3}|~{3})")


def check():
    output = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    files = set(output.decode("utf-8").split("\0")) - {""}
    targets = files | {parent.as_posix() for f in files for parent in Path(f).parents}
    docs = sorted(path for path in files if path.lower().endswith(".md"))
    errors = []
    count = 0
    for name in docs:
        fenced = False
        for i, line in enumerate((ROOT / name).read_text(encoding="utf-8-sig").splitlines(), 1):
            if FENCE.match(line):
                fenced = not fenced
                continue
            if fenced:
                continue
            for href in LINK.findall(line):
                url = urlsplit(href.strip("<>"))
                if url.scheme or url.netloc or not url.path:
                    continue
                path = unquote(url.path)
                base = "" if path.startswith("/") else posixpath.dirname(name)
                target = posixpath.normpath(posixpath.join(base, path.lstrip("/")))
                count += 1
                if target not in targets:
                    errors.append(f"{name}:{i} -> {target}")
    print(f"{len(docs)} documents, {count} local links, {len(errors)} invalid")
    for error in errors:
        print(error)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(check())
