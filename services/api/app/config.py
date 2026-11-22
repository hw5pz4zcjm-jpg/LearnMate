from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="LEARNMATE_",
        env_file=Path(__file__).resolve().parents[3] / ".env",
        extra="ignore",
    )

    database_url: str = "postgresql://learnmate:learnmate_local@127.0.0.1:55432/learnmate"
    web_origin: str = "http://127.0.0.1:3100"
    demo_enabled: bool = False
    session_minutes: int = 480
