from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    RATE_LIMIT_AMOUNT: int = 5
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    MODEL_NAME: str = "distilbert-base-uncased-finetuned-sst-2-english"
    CACHE_TTL_SECONDS: int = 300

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
