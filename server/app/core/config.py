from functools import lru_cache
from pathlib import Path
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_PATH = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    APP_NAME: str = "Cloud FinOps Dashboard"
    ENVIRONMENT: str = "development"
    SIMULATOR_MODE: bool = True
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    DATABASE_URL: str = "postgresql+asyncpg://finops_user:finops_local_pass@localhost:5432/finops_db"
    SYNC_DATABASE_URL: str = "postgresql+psycopg2://finops_user:finops_local_pass@localhost:5432/finops_db"

    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    ANALYTICS_CACHE_TTL: int = 300

    JWT_SECRET_KEY: str = "change-this-to-a-long-random-secret-key-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 480
    FERNET_ENCRYPTION_KEY: str = "ZmDfcTF7_60GrrY167zsiPd67pEvs0aGOv2oasOM1Pg="

    LIVE_PRICING_API_URL: str = "https://prices.azure.com/api/retail/prices"

    model_config = SettingsConfigDict(
        env_file=str(ROOT_ENV_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_startup_config(self) -> "Settings":
        if not self.DATABASE_URL.startswith("postgresql+asyncpg://"):
            raise ValueError("DATABASE_URL must start with 'postgresql+asyncpg://'. Check your .env file.")
        if not self.REDIS_URL.startswith(("redis://", "rediss://")):
            raise ValueError("REDIS_URL must start with 'redis://' or 'rediss://'. Check your .env file.")
        if self.ENVIRONMENT.lower() == "production":
            if "change-this" in self.JWT_SECRET_KEY or len(self.JWT_SECRET_KEY) < 32:
                raise ValueError("JWT_SECRET_KEY must be a strong 32+ char secret when ENVIRONMENT=production.")
            if self.FERNET_ENCRYPTION_KEY == "ZmDfcTF7_60GrrY167zsiPd67pEvs0aGOv2oasOM1Pg=":
                raise ValueError("FERNET_ENCRYPTION_KEY must be rotated when ENVIRONMENT=production.")
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
