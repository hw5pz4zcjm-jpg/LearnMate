import json
import shutil

import pytest

from app.course import ROOT
from app.release_init import verify_offline_sources


def test_release_checks_all_required_course_and_experiment_sources():
    result = verify_offline_sources(ROOT)
    course = json.loads((ROOT / "datasets/course.json").read_bytes())
    banking = json.loads((ROOT / "datasets/banking77.json").read_bytes())
    assert result == len(course["files"]) + 1 + len(banking["files"])


@pytest.mark.parametrize("damage", ["missing", "changed"])
def test_release_refuses_missing_or_damaged_offline_data_without_downloading(tmp_path, damage, monkeypatch):
    (tmp_path / "datasets").mkdir()
    for name in ("course.json", "banking77.json"):
        shutil.copyfile(ROOT / "datasets" / name, tmp_path / "datasets" / name)
    for name in ("hf-course", "banking77"):
        shutil.copytree(ROOT / ".cache" / name, tmp_path / ".cache" / name)
    source = next(p for p in (tmp_path / ".cache/hf-course").iterdir() if p.is_file() and p.name.endswith(".mdx"))
    if damage == "missing":
        source.unlink()
    else:
        source.write_bytes(b"changed source")
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: pytest.fail("Release startup must not download"))
    with pytest.raises(ValueError, match="Offline source"):
        verify_offline_sources(tmp_path)
