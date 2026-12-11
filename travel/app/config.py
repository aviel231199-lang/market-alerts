from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("*", mode="before")
    @classmethod
    def _strip(cls, v):
        """Keys pasted on a phone often carry a space or a line break; drop them (and quotes around them)."""
        return v.strip().strip('"').strip("'").strip() if isinstance(v, str) else v

    kiwi_api_key: str | None = None
    kiwi_live: bool = True  # Kiwi.com live search via its free public MCP server (no key)
    serpapi_key: str | None = None  # Google Flights live prices (serpapi.com, free monthly allowance)
    google_flights_daily_limit: int = 4
    travelpayouts_token: str | None = None
    travelpayouts_marker: str | None = None  # affiliate id, added to booking links
    telegram_bot_token: str | None = None
    telegram_default_chat_id: str | None = None
    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None  # free tier at aistudio.google.com; used before Claude when set
    gemini_model: str | None = None  # optional; by default the newest stable Flash model is picked
    claude_model: str = "claude-opus-5-5"
    ai_daily_limit: int = 150  # max Claude calls per day; after that the free rule-based parser is used
    contact_email: str | None = "aviel231199@gmail.com"  # shown in the footer and legal pages

    alert_interval_min: int = 180
    db_path: str = "travel.db"
    public_url: str = ""  # the site address for links in Telegram; Railway's own domain is used when empty
    database_url: str = ""  # PostgreSQL URL; when set it is used instead of the SQLite file
    currency: str = "ILS"

    # Self-transfer safety margins (minutes)
    min_self_transfer_min: int = 180
    max_self_transfer_min: int = 24 * 60


settings = Settings()
