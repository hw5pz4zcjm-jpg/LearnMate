from hashlib import sha256
from typing import Annotated

from fastapi import HTTPException, Request
from pydantic import BaseModel, StringConstraints, ValidationError
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.course import prose_chunks, terms, vector
from app.question_bank import Locale, Topic

MAX_UPLOAD_BYTES = 128 * 1024


class TextUpload(BaseModel):
    filename: Annotated[str, StringConstraints(max_length=180, min_length=1)]
    title: Annotated[str, StringConstraints(strip_whitespace=True, max_length=180, min_length=1)]
    topic: Topic
    locale: Locale
    content: Annotated[str, StringConstraints(min_length=1, max_length=MAX_UPLOAD_BYTES)]


async def read_upload(request: Request) -> TextUpload:
    if request.headers.get("content-type", "").partition(";")[0].strip() != "application/json":
        raise HTTPException(415, "JSON text upload required")
    payload = bytearray()
    async for part in request.stream():
        if len(payload) + len(part) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, "File exceeds 128 KiB")
        payload.extend(part)
    try:
        upload = TextUpload.model_validate_json(payload)
    except ValidationError as exc:
        raise HTTPException(422, "Invalid text upload") from exc
    if not upload.filename.lower().endswith((".md", ".txt")):
        raise HTTPException(415, "Only Markdown and plain text are supported")
    return upload


def add_text_source(db: Session, upload: TextUpload) -> tuple[str, int]:
    checksum = sha256(upload.content.encode()).hexdigest()
    key = f"{upload.topic}:{upload.locale}:{upload.title}:{checksum}"
    material_id = sha256(key.encode()).hexdigest()[:24]
    paragraphs = [
        (heading, body, start, end, tokens)
        for heading, body, start, end in prose_chunks(upload.content)
        if len(tokens := terms(heading + " " + body)) >= 3
    ]
    if not paragraphs:
        raise HTTPException(422, "No indexable passages")
    db.execute(text("""
        INSERT INTO materials (
            id, topic, locale, title, source_path, source_url, revision, license, sha256, raw_content
        )
        VALUES (
            :id, :topic, :locale, :title, :filename, :source_url, :revision, :license, :sha256, :body
        ) ON CONFLICT (id) DO NOTHING
    """), {"id": material_id, "topic": upload.topic, "locale": upload.locale, "title": upload.title,
           "filename": upload.filename, "source_url": f"/api/materials/{material_id}/source",
           "revision": checksum[:40], "license": "Teacher-provided", "sha256": checksum, "body": upload.content})
    for heading, body, start, end, tokens in paragraphs:
        evidence_id = sha256(f"{material_id}:{start}:{end}".encode()).hexdigest()[:24]
        db.execute(text("""
            INSERT INTO chunks (id, material_id, heading, body, line_start, line_end, terms, embedding)
            VALUES (:id, :material_id, :heading, :body, :start, :end, :terms, CAST(:vector AS vector))
            ON CONFLICT (id) DO NOTHING
        """), {"id": evidence_id, "material_id": material_id, "heading": heading, "body": body,
               "start": start, "end": end, "terms": sorted(tokens), "vector": vector(tokens)})
    db.commit()
    return material_id, len(paragraphs)
