from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    database_url: str
    cors_origins: list[str] = ["http://localhost:3000"]
    http_timeout: float = 15
    weather_ttl: int = 3 * 3600


settings = Settings()
