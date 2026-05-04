from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # DB
    database_url: str = "postgresql+asyncpg://reuser:changeme@localhost:5432/real_estate"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # App
    secret_key: str = "dev-secret"
    environment: str = "development"
    admin_api_key: str = "admin-key-changeme"

    # Cache TTL (seconds)
    cache_ttl_list: int = 600       # 목록 10분
    cache_ttl_stats: int = 1800     # 통계 30분
    cache_ttl_map: int = 300        # 지도 5분

    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
