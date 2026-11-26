from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr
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
    test_practice_enabled: bool = False
    model_mode: Literal["DEMO", "LOCAL", "API"] = "DEMO"
    model_protocol: Literal["ollama", "openai-compatible"] = "ollama"
    model_revision: str = ""
    allow_api_evaluation: bool = False
    model_url: str = ""
    model_name: str = ""
    model_key: SecretStr | None = None
    local_model_timeout: float = Field(default=0, ge=0, le=90)
    personalization_model_url: str = ""
    personalization_model_name: str = ""
    personalization_model_revision: str = ""


    @property
    def test_practice_available(self) -> bool:
        return (self.demo_enabled and self.test_practice_enabled
                and urlsplit(self.web_origin).hostname in {"127.0.0.1", "localhost", "::1"})
