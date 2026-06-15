from pydantic_settings import BaseSettings
from typing import Optional
from pathlib import Path

_ENV_FILE = Path(__file__).resolve().parent / ".env"


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./sentiment_monitor.db"
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL: str = "deepseek-chat"
    RSSHUB_BASE_URL: str = "http://localhost:1200"
    SMTP_HOST: str = "smtp.qq.com"
    SMTP_PORT: int = 465
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_SSL: bool = True
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:80"
    DEFAULT_POLL_INTERVAL_MINUTES: int = 30

    class Config:
        env_file = str(_ENV_FILE)
        extra = "ignore"


settings = Settings()
