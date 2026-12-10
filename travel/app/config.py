from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    kiwi_api_key: str | None = None
    travelpayouts_token: str | None = None
    travelpayouts_marker: str | None = None  # affiliate id, added to booking links
    telegram_bot_token: str | None = None
    telegram_default_chat_id: str | None = None
    anthropic_api_key: str | None = None
    claude_model: str = "claude-opus-5-5"
    contact_email: str | None = None  # shown in the footer and legal pages

    alert_interval_min: int = 180
    db_path: str = "travel.db"
    currency: str = "ILS"

    # Self-transfer safety margins (minutes)
    min_self_transfer_min: int = 180
    max_self_transfer_min: int = 24 * 60


settings = Settings()
