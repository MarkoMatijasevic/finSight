from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database (DB — the system that stores all data)
    DATABASE_URL: str
    SYNC_DATABASE_URL: str

    # AI (Artificial Intelligence) API key
    GOOGLE_AI_API_KEY: str

    # JWT (JSON Web Token — a standard for secure authentication tokens)
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Redis (in-memory data store used for background job queuing)
    REDIS_URL: str = "redis://localhost:6379/0"

    # App
    ENVIRONMENT: str = "development"
    API_VERSION: str = "v1"
    PROJECT_NAME: str = "finSight"

    class Config:
        env_file = ".env"
        case_sensitive = True


# Single instance used across the entire application
settings = Settings()