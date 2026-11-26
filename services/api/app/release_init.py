"""Initialize the portable release from verified, bundled public data only."""

import json
from hashlib import sha256
from pathlib import Path

from app.course import ROOT


def verify_offline_sources(root: Path = ROOT) -> int:
    course = json.loads((root / "datasets/course.json").read_bytes())
    banking = json.loads((root / "datasets/banking77.json").read_bytes())
    sources = [("hf-course", "LICENSE", course["license_sha256"])]
    sources += [("hf-course", item["path"], item["sha256"]) for item in course["files"]]
    sources += [("banking77", path, digest) for path, digest in banking["files"].items()]
    for directory, path, expected in sources:
        source = root / ".cache" / directory / path.replace("/", "_")
        if not source.is_file() or sha256(source.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Offline source missing or checksum mismatch: {directory}/{path}")
    return len(sources)


def initialize() -> dict:
    from alembic import command
    from alembic.config import Config
    from sqlalchemy.orm import Session

    from app.config import Settings
    from app.course import import_course
    from app.curriculum import bank_for, load_catalog, register_catalog
    from app.db import make_engine
    from app.evaluation_data import import_banking77
    from app.open_bank import import_open_bank, load_open_bank
    from app.public_bank import import_public_bank
    from app.seed import seed_demo
    from app.teaching_evaluation import TeachingDataset, import_teaching

    source_count = verify_offline_sources()
    command.upgrade(Config(str(ROOT / "services/api/alembic.ini")), "head")
    engine = make_engine(Settings())
    try:
        with Session(engine) as db, db.begin():
            seed_demo(db)
            course = json.loads((ROOT / "datasets/course.json").read_bytes())
            passages = import_course(db, course, ROOT / ".cache/hf-course")
            catalog = load_catalog()
            core = bank_for(catalog)
            import_public_bank(db, core)
            register_catalog(db, catalog)
            bank = load_open_bank()
            import_open_bank(db, bank)
            import_banking77(db)
            teaching = TeachingDataset.model_validate_json((ROOT / "datasets/teaching.synthetic.json").read_bytes())
            import_teaching(db, teaching)
        return {"verified_source_files": source_count, "materials": len(course["files"]),
                "passages": passages, "questions": len(core.questions) + len(bank.questions),
                "modules": len(catalog.modules)}
    finally:
        engine.dispose()


if __name__ == "__main__":
    print(json.dumps(initialize()), flush=True)
