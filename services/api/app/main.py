from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.ai_settings import SessionAI
from app.ai_settings import router as ai_settings_router
from app.config import Settings
from app.content import router as content_router
from app.db import make_engine
from app.evaluation_routes import router as evaluation_router
from app.identity import router
from app.learning_routes import router as learning_router
from app.model_gateway import ModelMode
from app.open_practice import router as open_practice_router
from app.personalized_routes import router as personalized_router
from app.practice import router as practice_router
from app.practice_review import router as practice_review_router
from app.review_routes import router as review_router
from app.study_home import router as study_home_router
from app.teacher_profiles import router as teacher_profiles_router
from app.teacher_progress import router as teacher_progress_router

VERSION = "0.1.0"


class Health(BaseModel):
    version: str
    database: Literal["ready", "unavailable", "migration_required"]
    model: ModelMode = "DEMO"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = make_engine(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        try:
            try:
                with Session(engine) as db, db.begin():
                    db.execute(text("""
                        UPDATE experiment_runs SET status = 'failed', error = 'Interrupted by service restart'
                        WHERE status IN ('queued', 'running')
                    """))
            except SQLAlchemyError:
                pass  # Startup remains available for health checks before migration or DB recovery.
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="LearnMate", version=VERSION, lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = engine
    app.state.ai_settings = SessionAI()

    @app.exception_handler(OperationalError)
    async def database_unavailable(_request: Request, _exc: OperationalError):
        return JSONResponse(status_code=503, content={"detail": "Database unavailable"})

    @app.get("/api/health", responses={503: {"model": Health}})
    def health(response: Response) -> Health:
        try:
            with engine.connect() as connection:
                migrated = connection.scalar(text("""
                    SELECT to_regclass('public.alembic_version') IS NOT NULL
                       AND to_regclass('public.users') IS NOT NULL
                       AND to_regclass('public.auth_sessions') IS NOT NULL
                       AND to_regclass('public.mastery_states') IS NOT NULL
                       AND to_regclass('public.learning_sessions') IS NOT NULL
                       AND to_regclass('public.attempts') IS NOT NULL
                       AND to_regclass('public.experiment_runs') IS NOT NULL
                       AND to_regclass('public.question_reviews') IS NOT NULL
                       AND EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')
                """))
        except SQLAlchemyError:
            response.status_code = 503
            return Health(version=VERSION, model=settings.model_mode, database="unavailable")
        if not migrated:
            response.status_code = 503
            return Health(version=VERSION, model=settings.model_mode, database="migration_required")
        return Health(version=VERSION, model=settings.model_mode, database="ready")

    app.include_router(router)
    app.include_router(ai_settings_router)
    app.include_router(content_router)
    app.include_router(learning_router)
    app.include_router(practice_router)
    app.include_router(personalized_router)
    app.include_router(open_practice_router)
    app.include_router(practice_review_router)
    app.include_router(evaluation_router)
    app.include_router(review_router)
    app.include_router(teacher_progress_router)
    app.include_router(teacher_profiles_router)
    app.include_router(study_home_router)
    return app


app = create_app()
