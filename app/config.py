from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Uptime Sentinel"
    database_url: str = "sqlite:///./uptime_sentinel.db"
    debug: bool = True

    # Alerting
    alert_webhook_url: str | None = None   # e.g. Slack/Discord/generic webhook

    # Email (SMTP) — leave empty to disable
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from: str | None = None
    alert_email_to: str | None = None


settings = Settings()