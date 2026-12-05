from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """
    All configuration lives here.

    Values are read from environment variables or from `backend/.env`
    (a `.env` in the current working directory is also accepted).
    Never read os.environ directly elsewhere: pydantic-settings does not
    export .env values into os.environ, so os.getenv() would silently miss them.
    """

    app_name: str = "Bookly"
    database_url: str

    # --- auth ---
    # Required to run the API (checked in auth/security.py); left optional here
    # so `alembic upgrade` works with only DATABASE_URL set.
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # --- web ---
    # Comma-separated list of allowed browser origins.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    rate_limit_enabled: bool = True

    # --- business rules ---
    # True: new businesses are visible immediately.
    # False: they stay "pending" until you set status = 'active' in the database.
    business_auto_approve: bool = True
    # Unpaid "pending" bookings release their slot after this many minutes.
    pending_booking_ttl_minutes: int = 30
    # A booking whose payment was started but never finished is released after this.
    abandoned_payment_ttl_minutes: int = 120
    booking_min_lead_minutes: int = 15
    booking_max_days_ahead: int = 90

    # --- payments (Zibal) ---
    zibal_merchant: str = ""
    bookly_payment_callback_url: str = ""
    bookly_frontend_url: str = "http://localhost:5173/payment/result"

    model_config = SettingsConfigDict(
        # Later files override earlier ones.
        env_file=(Path(".env"), BASE_DIR / ".env"),
        # utf-8-sig tolerates the BOM that Windows editors/PowerShell add.
        env_file_encoding="utf-8-sig",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
