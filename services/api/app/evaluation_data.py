import csv
import io
import json
import re
from hashlib import sha256

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings
from app.course import ROOT, download_checked
from app.db import make_engine

MANIFEST = ROOT / "datasets/banking77.json"
DATASET_CACHE = ROOT / ".cache/banking77"


def normalized(value: str) -> str:
    return " ".join(re.findall(r"\w+", value.casefold()))


def import_banking77(db: Session) -> dict:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    version, revision = manifest["version"], manifest["revision"]
    repository = manifest["repository"]
    base = f"https://raw.githubusercontent.com/{repository}/{revision}"
    files = {path: download_checked(base, path, digest, DATASET_CACHE) for path, digest in manifest["files"].items()}
    if "Attribution 4.0 International" not in files["LICENSE"]:
        raise ValueError("Unexpected BANKING77 license")
    labels = json.loads(files["banking_data/categories.json"])
    if len(labels) != 77 or len(set(labels)) != 77:
        raise ValueError("Unexpected BANKING77 labels")
    valid_labels = set(labels)
    records = []
    counts = {}
    for split, expected in (("train", 10003), ("test", 3080)):
        rows = list(csv.DictReader(io.StringIO(files[f"banking_data/{split}.csv"])))
        if len(rows) != expected or any(row["category"] not in valid_labels or not row["text"].strip() for row in rows):
            raise ValueError(f"Unexpected BANKING77 {split} split")
        counts[split] = len(rows)
        records.extend(
            {"version": version, "split": split, "number": index, "body": row["text"],
             "normalized": normalized(row["text"]), "label": row["category"]}
            for index, row in enumerate(rows, 1)
        )
    digest = sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    metadata = {"name": "BANKING77", "version": version, "revision": revision, "license": manifest["license"],
                "source_url": f"https://github.com/{repository}/tree/{revision}/banking_data",
                "labels": labels, "counts": counts, "digest": digest}
    inserted = db.execute(text("""
        INSERT INTO evaluation_datasets (version, digest, metadata)
        VALUES (:version, :digest, CAST(:meta AS jsonb)) ON CONFLICT DO NOTHING RETURNING version
    """), {"version": version, "digest": digest, "meta": json.dumps(metadata)}).scalar_one_or_none()
    if inserted is None:
        existing = db.scalar(text("SELECT digest FROM evaluation_datasets WHERE version = :version"),
                             {"version": version})
        if existing != digest:
            raise ValueError("This dataset version already has a different digest")
        return metadata
    db.execute(text("""
        INSERT INTO evaluation_items (version, split, number, body, normalized, label)
        VALUES (:version, :split, :number, :body, :normalized, :label)
    """), records)
    return metadata


if __name__ == "__main__":
    with Session(make_engine(Settings())) as db, db.begin():
        data = import_banking77(db)
    print(f"{data['name']} {data['version']}: {data['counts']} ({len(data['labels'])} labels)")
