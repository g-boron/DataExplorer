from pathlib import Path
from functools import lru_cache

from pydantic import (
  Field
)
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
  app_env: str = Field(validation_alias="APP_ENV")
  log_level: str = Field(validation_alias="LOG_LEVEL")
  backend_port: int = Field(validation_alias="BACKEND_PORT")

  data_dir: Path = Field(validation_alias="DATA_DIR")
  max_upload_size_mb: int = Field(validation_alias="MAX_UPLOAD_SIZE_MB")

  cache_ttl_seconds: int = Field(validation_alias="CACHE_TTL_SECONDS")
  cache_max_items: int = Field(validation_alias="CACHE_MAX_ITEMS")

  cors_origins: str = Field(validation_alias="CORS_ORIGINS")

  model_config = SettingsConfigDict(env_file=".env")


@lru_cache
def get_settings() -> Settings:
  return Settings()
