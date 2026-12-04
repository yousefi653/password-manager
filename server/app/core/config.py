from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    EMAIL_HOST_USER: str = ""
    EMAIL_HOST: str = ""
    EMAIL_HOST_PASSWORD: str = ""
    EMAIL_HOST_PORT: int = 587

    REDIS_HOST: str = "127.0.0.1"
    REDIS_PORT: int = 6379

    DB_VAULT_APP_USERNAME: str = ""
    DB_VAULT_APP_PASSWORD: str = ""
    DB_NAME: str = ""

    DUMMY_HASH: str = ""

    VAULT_OWNER_PASSWORD: str = ""
    VAULT_OWNER_USER: str = ""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )


settings = Settings()
