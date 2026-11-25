import os

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import make_engine
from app.main import create_app
from app.models import MasteryState
from app.seed import DEMO_ACCOUNTS, seed_demo

ORIGIN = "http://127.0.0.1:3100"


@pytest.fixture(scope="session")
def settings():
    url = os.environ.get("LEARNMATE_TEST_DATABASE_URL")
    if not url or not url.endswith("/learnmate_test"):
        pytest.fail("Set LEARNMATE_TEST_DATABASE_URL to the isolated learnmate_test database")
    return Settings(database_url=url, demo_enabled=True, web_origin=ORIGIN, test_practice_enabled=False, model_mode="DEMO")


@pytest.fixture(scope="session")
def engine(settings):
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("LEARNMATE_DATABASE_URL", settings.database_url)
        command.upgrade(Config("alembic.ini"), "head")
    engine = make_engine(settings)
    with Session(engine) as session, session.begin():
        seed_demo(session)
        seed_demo(session)
        # Reset only this project's explicitly isolated test database, never application data.
        assert engine.url.database == "learnmate_test"
        users = [DEMO_ACCOUNTS[handle][0] for handle in ("student-a", "student-b")]
        session.execute(text("DELETE FROM learning_sessions WHERE user_id = ANY(:users)"), {"users": users})
        session.execute(text("DELETE FROM module_readings WHERE user_id = ANY(:users)"), {"users": users})
        session.execute(text("DELETE FROM mastery_states WHERE user_id = ANY(:users)"), {"users": users})
        session.execute(text("DELETE FROM knowledge_states WHERE user_id = ANY(:users)"), {"users": users})
        session.merge(MasteryState(user_id=DEMO_ACCOUNTS["student-a"][0], concept_id="tokenize", score=30))
        session.merge(MasteryState(user_id=DEMO_ACCOUNTS["student-b"][0], concept_id="evaluation", score=90))
    yield engine
    engine.dispose()


@pytest.fixture
def client(settings, engine):
    with TestClient(create_app(settings), base_url=ORIGIN) as client:
        yield client


@pytest.fixture
def practice_settings(settings, engine):
    with Session(engine) as db, db.begin():
        db.execute(text("DELETE FROM learning_sessions WHERE user_id = ANY(:users)"), {
            "users": [DEMO_ACCOUNTS["student-a"][0], DEMO_ACCOUNTS["student-b"][0]],
        })
    with Session(engine) as db, db.begin():
        assert engine.url.database == "learnmate_test"
        db.execute(text("DELETE FROM knowledge_states WHERE user_id = ANY(:users)"), {"users": [DEMO_ACCOUNTS["student-a"][0], DEMO_ACCOUNTS["student-b"][0]]})
        db.execute(text("DELETE FROM learner_preferences WHERE user_id = ANY(:users)"), {"users": [DEMO_ACCOUNTS["student-a"][0], DEMO_ACCOUNTS["student-b"][0]]})
        db.execute(text("DELETE FROM teacher_insights WHERE student_id = ANY(:users)"), {"users": [DEMO_ACCOUNTS["student-a"][0], DEMO_ACCOUNTS["student-b"][0]]})
    return settings.model_copy(update={"test_practice_enabled": True})
