from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = 'AI Carousel Generator'
    api_prefix: str = '/api'
    debug: bool = False

    database_url: str = Field(
        default='postgresql+asyncpg://postgres:postgres@postgres:5432/carousel'
    )
    redis_url: str = 'redis://redis:6379/0'

    openai_api_key: str = ''
    openai_model: str = 'gpt-4.1-mini'
    openai_transcription_model: str = 'whisper-1'

    figma_token: str = ''
    figma_file_key: str = ''

    minio_endpoint: str = 'minio:9000'
    minio_access_key: str = 'minioadmin'
    minio_secret_key: str = 'minioadmin'
    minio_secure: bool = False
    minio_bucket: str = 'carousel-exports'
    minio_public_url: str = 'http://localhost:9000'

    export_workdir: str = '/tmp/carousel_exports'

    cors_origins: str = 'http://localhost:3000'
    auth_required: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
