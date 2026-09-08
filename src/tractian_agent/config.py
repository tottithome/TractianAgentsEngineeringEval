from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
CASES_FILE = ROOT / "inteli-tractian-project" / "agent-input" / "cases.json"
RUNS_DIR = ROOT / ".run" / "investigations"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    openrouter_api_key: SecretStr = SecretStr("")
    openrouter_model: str = "google/gemini-2.5-flash"
    tractian_api_url: str = "http://127.0.0.1:8000"
    tractian_seed: str = "complete"
    max_steps: int = Field(default=12, ge=1, le=30)
    request_timeout: float = Field(default=30, gt=0, le=120)
