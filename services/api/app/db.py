from sqlalchemy import create_engine

from app.config import Settings


def make_engine(settings: Settings):
    url = settings.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 2})
