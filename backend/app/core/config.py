"""Settings, each with a working default. backend/.env.example says how to change them."""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MONJIN_", env_file=REPO_ROOT / "backend" / ".env", extra="ignore"
    )

    # .claude/rules/privacy.md
    local_dir: Path = REPO_ROOT / "local"
    anki_url: str = "http://127.0.0.1:8775"
    frontend_port: int = 8771

    @field_validator("local_dir")
    @classmethod
    def _absolute(cls, value: Path) -> Path:
        # Taken as written, "~/x" would become a folder named "~" inside backend/.
        return REPO_ROOT / value.expanduser()

    @property
    def db_path(self) -> Path:
        return self.local_dir / "monjin.db"

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path}"


settings = Settings()
