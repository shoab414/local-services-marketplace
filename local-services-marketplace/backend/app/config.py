"""Application settings loaded from environment variables / backend/.env."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    app_name: str = "SewaSetu"
    database_url: str = "postgresql+psycopg://postgres@localhost:5432/local_services_db"
    jwt_secret_key: str = "dev-only-insecure-secret-change-me-1234567890"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    frontend_origin: str = "http://127.0.0.1:5500"
    # "test" = simulated payments only. Razorpay is a later phase.
    payment_mode: str = "test"
    default_city: str = "Haldwani"
    vendor_registration_fee_paise: int = 10000
    contact_unlock_package_paise: int = 10000
    contact_unlock_package_profiles: int = 3

    @property
    def cors_origins(self) -> list[str]:
        origins = {self.frontend_origin, "http://localhost:5500", "http://127.0.0.1:5500"}
        return sorted(origins)


@lru_cache
def get_settings() -> Settings:
    return Settings()
