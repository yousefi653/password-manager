from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent


class MigrationSettings(BaseSettings):
    VAULT_OWNER_USER: str = Field(min_length=1)
    VAULT_OWNER_PASSWORD: SecretStr = Field(min_length=1)
    DB_NAME: str

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


migration_settings = MigrationSettings()
