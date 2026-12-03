"""Application settings loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    log_level: str = "INFO"
    app_timezone: str = "America/Sao_Paulo"
    postgres_user: str = "jobtrack"
    postgres_password: str = ""
    postgres_db: str = "jobtrack"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    # When set, takes precedence over the POSTGRES_* values (used in tests).
    database_url: str | None = None

    @property
    def sqlalchemy_url(self) -> str:
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
