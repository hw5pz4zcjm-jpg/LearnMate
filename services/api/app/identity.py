from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from typing import Annotated, Literal
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import AuthSession, MasteryState, User
from app.seed import DEMO_ACCOUNTS

COOKIE = "learnmate_session"
router = APIRouter(prefix="/api")


class DemoLogin(BaseModel):
    handle: Literal["student-a", "student-b", "teacher"]


class Identity(BaseModel):
    id: UUID
    handle: str
    role: Literal["student", "teacher"]
    locale: str


class Mastery(BaseModel):
    concept_id: str
    score: int


class Progress(BaseModel):
    mastery: list[Mastery]
    attempts: list[dict]


def db_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine, expire_on_commit=False) as db:
        yield db


Database = Annotated[Session, Depends(db_session)]


def digest(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def verify_origin(request: Request) -> None:
    expected = request.app.state.settings.web_origin.rstrip("/")
    if request.headers.get("origin") != expected:
        raise HTTPException(403, "Origin not allowed")


def revoke_cookie_session(db: Session, request: Request, now: datetime) -> None:
    token = request.cookies.get(COOKIE)
    if token:
        db.execute(
            update(AuthSession)
            .where(AuthSession.token_digest == digest(token), AuthSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )


def active_user(db: Database, request: Request) -> User:
    token = request.cookies.get(COOKIE)
    if not token:
        raise HTTPException(401, "Sign in required")
    user = db.scalar(
        select(User).join(AuthSession, AuthSession.user_id == User.id).where(
            AuthSession.token_digest == digest(token),
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > datetime.now(UTC),
        )
    )
    if user is None:
        raise HTTPException(401, "Session expired or invalid")
    return user


CurrentUser = Annotated[User, Depends(active_user)]


def identity(user: User) -> Identity:
    return Identity(id=user.id, handle=user.handle, role=user.role, locale=user.locale)


def require_role(user: User, role: str) -> None:
    if user.role != role:
        raise HTTPException(403, "Access denied")


@router.post("/auth/demo-login", response_model=Identity)
def demo_login(payload: DemoLogin, db: Database, request: Request, response: Response):
    settings = request.app.state.settings
    origin = urlsplit(settings.web_origin)
    if not settings.demo_enabled or origin.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise HTTPException(404, "Demo login unavailable")
    verify_origin(request)
    user = db.get(User, DEMO_ACCOUNTS[payload.handle][0])
    if user is None or user.handle != payload.handle:
        raise HTTPException(503, "Demo accounts have not been initialized")
    now = datetime.now(UTC)
    lifetime = timedelta(minutes=settings.session_minutes)
    token = token_urlsafe(32)
    revoke_cookie_session(db, request, now)
    db.add(AuthSession(token_digest=digest(token), user_id=user.id, expires_at=now + lifetime))
    db.commit()
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(lifetime.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=origin.scheme == "https",
    )
    return identity(user)


@router.get("/auth/me", response_model=Identity)
def me(user: CurrentUser):
    return identity(user)


@router.post("/auth/logout", status_code=204)
def logout(db: Database, request: Request, response: Response):
    verify_origin(request)
    revoke_cookie_session(db, request, datetime.now(UTC))
    db.commit()
    response.delete_cookie(COOKIE, httponly=True, samesite="lax")


@router.get("/teacher/me", response_model=Identity)
def teacher_me(user: CurrentUser):
    require_role(user, "teacher")
    return identity(user)


@router.get("/students/me/progress", response_model=Progress)
def student_progress(db: Database, user: CurrentUser):
    require_role(user, "student")
    states = db.scalars(
        select(MasteryState).where(MasteryState.user_id == user.id).order_by(MasteryState.concept_id)
    )
    return Progress(
        mastery=[Mastery(concept_id=state.concept_id, score=state.score) for state in states],
        attempts=[],
    )
