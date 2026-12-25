"""Settings, each with a working default. backend/.env.example says how to change them."""

from pathlib import Path
from urllib.parse import urlsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]
LOCAL_HOSTS = ("127.0.0.1", "localhost")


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
    # Empty: this computer, at frontend_port.
    public_url: str = ""

    @field_validator("local_dir")
    @classmethod
    def _absolute(cls, value: Path) -> Path:
        # Taken as written, "~/x" would become a folder named "~" inside backend/.
        return REPO_ROOT / value.expanduser()

    @field_validator("public_url")
    @classmethod
    def _origin(cls, value: str) -> str:
        """Written the way a browser names the origin of a request."""
        if not value:
            return value
        url = urlsplit(value)
        if not url.hostname or url.path.strip("/") or url.query or url.fragment or url.username:
            raise ValueError("Give only the address, like https://monjin.example.com")
        if not url.hostname.isascii():
            raise ValueError("Write the address the way browsers send it, starting with xn--")
        if url.scheme != "https" and not (url.scheme == "http" and url.hostname in LOCAL_HOSTS):
            raise ValueError("Only https is allowed: passwords would travel unprotected")
        default = {"https": 443, "http": 80}[url.scheme]
        port = "" if url.port in (None, default) else f":{url.port}"
        return f"{url.scheme}://{url.hostname}{port}"

    @property
    def address(self) -> str:
        return self.public_url or f"http://{LOCAL_HOSTS[0]}:{self.frontend_port}"

    @property
    def origins(self) -> set[str]:
        if self.public_url:
            return {self.public_url}
        return {f"http://{host}:{self.frontend_port}" for host in LOCAL_HOSTS}

    @property
    def hosts(self) -> list[str]:
        return list({*LOCAL_HOSTS, urlsplit(self.address).hostname or ""})

    @property
    def https(self) -> bool:
        return self.address.startswith("https://")

    def url_of(self, db_name: str) -> str:
        return f"postgresql+psycopg://monjin:monjin@127.0.0.1:{self.db_port}/{db_name}"

    @property
    def db_url(self) -> str:
        return self.url_of(self.db_name)


settings = Settings()
