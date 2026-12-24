"""Settings, each with a working default. backend/.env.example says how to change them."""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MONJIN_", env_file=REPO_ROOT / "backend" / ".env", extra="ignore"
    )

    # Host, user and password are fixed in compose.yaml. A free choice of server would let the backups,
    # which go through that container, save another database than the one in use.
    db_port: int = 8772
    # Only the demo and the tests use another one. The container creates no more than this.
    db_name: str = "monjin"
    # .claude/rules/privacy.md
    local_dir: Path = REPO_ROOT / "local"
    anki_url: str = "http://127.0.0.1:8775"
    frontend_port: int = 8771

    @field_validator("local_dir")
    @classmethod
    def _absolute(cls, value: Path) -> Path:
        # Taken as written, "~/x" would become a folder named "~" inside backend/.
        return REPO_ROOT / value.expanduser()

    def url_of(self, db_name: str) -> str:
        return f"postgresql+psycopg://monjin:monjin@127.0.0.1:{self.db_port}/{db_name}"

    @property
    def db_url(self) -> str:
        return self.url_of(self.db_name)


settings = Settings()
