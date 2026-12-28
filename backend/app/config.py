from functools import lru_cache
from pathlib import Path
import os

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./chat.db"
    api_key: str = Field("", validation_alias=AliasChoices("API_KEY", "DEEPSEEK_API_KEY"))
    model_name: str = Field("deepseek-chat", validation_alias=AliasChoices("MODEL_NAME", "DEEPSEEK_MODEL"))
    base_url: str = Field(
        "https://api.deepseek.com",
        validation_alias=AliasChoices("BASE_URL", "DEEPSEEK_BASE_URL"),
    )

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def database_path(self) -> Path:
        prefix = "sqlite:///"
        if self.database_url.startswith(prefix):
            return Path(self.database_url[len(prefix):])
        return Path("chat.db")


@lru_cache
def get_settings() -> Settings:
    return Settings()
