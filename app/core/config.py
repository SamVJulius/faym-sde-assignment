from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env.local", extra="ignore")
    database_host: str = "localhost"
    database_port: int = 5432
    database_name: str = "payouts"
    database_user: str = "payouts"
    database_password: str = "payouts"
    mock_gateway_result: str = "SUCCESS"
    advance_payout_interval_minutes: int = 60

    @property
    def database_url(self) -> str:
        return f"postgresql+psycopg://{self.database_user}:{self.database_password}@{self.database_host}:{self.database_port}/{self.database_name}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
