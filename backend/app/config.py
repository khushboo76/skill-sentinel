from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Resolve the local env file from the backend package, not the process cwd.
    # This keeps SMTP/OAuth settings loaded when Uvicorn is started from the
    # repository root as well as from the backend directory.
    model_config = SettingsConfigDict(env_file=Path(__file__).resolve().parents[1] / ".env", extra="ignore")

    environment: str = "development"  # set to "production" when deploying
    database_url: str = "sqlite:///./skill_sentinel.db"
    secret_key: str = "dev-secret-change-me"
    # The public address people open in the browser. Used for email links and the GitHub callback.
    base_url: str = "http://localhost:5173"

    session_cookie_name: str = "ss_session"
    # Sessions are renewed on authenticated profile checks, so active users
    # stay signed in while an inactive session still expires.
    session_days: int = 30
    cookie_secure: Optional[bool] = None  # default: on for production or https base_url
    require_email_verification: bool = False
    cors_origins: str = ""  # only needed if the frontend is served from a different origin
    static_dir: str = ""  # built frontend; the Docker image sets this

    google_client_id: str = ""
    github_client_id: str = ""
    github_client_secret: str = ""
    github_token: str = ""  # optional server-wide token, used only for accounts without their own

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "Skill Sentinel <no-reply@localhost>"
    smtp_security: str = "starttls"  # starttls | ssl | none

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def secure_cookies(self) -> bool:
        if self.cookie_secure is not None:
            return self.cookie_secure
        return self.is_production or self.base_url.startswith("https://")

    @property
    def github_enabled(self) -> bool:
        return bool(self.github_client_id and self.github_client_secret)


settings = Settings()
