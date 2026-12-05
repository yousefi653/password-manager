from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    EMAIL_HOST_USER: str = ""
    EMAIL_HOST: str = ""
    EMAIL_HOST_PASSWORD: SecretStr
    EMAIL_HOST_PORT: int = 587

    REDIS_HOST: str = "127.0.0.1"
    REDIS_PORT: int = 6379

    DB_VAULT_APP_USERNAME: str = Field(min_length=1)
    DB_VAULT_APP_PASSWORD: SecretStr = Field(min_length=1)
    DB_NAME: str = Field(min_length=1)

    DUMMY_HASH: str = ""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
