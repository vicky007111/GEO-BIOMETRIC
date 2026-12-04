"""
Application configuration using Pydantic Settings.
All settings loaded from environment variables (.env file).
"""
from functools import lru_cache
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # =========================================================================
    # Application
    # =========================================================================
    APP_ENV: str = Field(default="development", description="Environment: development, staging, production")
    APP_HOST: str = Field(default="0.0.0.0")
    APP_PORT: int = Field(default=8000)
    APP_WORKERS: int = Field(default=1)

    # =========================================================================
    # Database
    # =========================================================================
    DB_HOST: str = Field(default="localhost")
    DB_PORT: int = Field(default=5432)
    DB_NAME: str = Field(default="attendance")
    DB_USER: str = Field(default="app")
    DB_PASSWORD: str = Field(default="changeme")
    DB_POOL_SIZE: int = Field(default=10)
    DB_MAX_OVERFLOW: int = Field(default=20)

    @property
    def DATABASE_URL(self) -> str:
        """Construct async PostgreSQL URL."""
        return (
            f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    # =========================================================================
    # Redis
    # =========================================================================
    REDIS_HOST: str = Field(default="localhost")
    REDIS_PORT: int = Field(default=6379)
    REDIS_DB: int = Field(default=0)
    REDIS_PASSWORD: str = Field(default="")

    @property
    def REDIS_URL(self) -> str:
        """Construct Redis URL."""
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # =========================================================================
    # JWT Authentication
    # =========================================================================
    JWT_SECRET_KEY: str = Field(default="your-super-secret-jwt-key-change-in-production-min-32-chars")
    JWT_ALGORITHM: str = Field(default="HS256")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15)
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=30)

    # =========================================================================
    # AWS Configuration
    # =========================================================================
    AWS_REGION: str = Field(default="ap-south-1")
    AWS_DEFAULT_REGION: str = Field(default="ap-south-1")
    AWS_ACCESS_KEY_ID: str = Field(default="")
    AWS_SECRET_ACCESS_KEY: str = Field(default="")

    S3_ENROLLMENT_BUCKET: str = Field(default="geo-biometric-enrollments")
    S3_LIVENESS_BUCKET: str = Field(default="geo-biometric-liveness")
    S3_AUDIT_BUCKET: str = Field(default="geo-biometric-audit")

    REKOGNITION_LIVENESS_THRESHOLD: float = Field(default=0.75)
    REKOGNITION_MATCH_THRESHOLD: float = Field(default=0.80)

    COGNITO_IDENTITY_POOL_ID: str = Field(default="")
    COGNITO_USER_POOL_ID: str = Field(default="")
    COGNITO_APP_CLIENT_ID: str = Field(default="")

    # =========================================================================
    # Firebase Cloud Messaging
    # =========================================================================
    FIREBASE_PROJECT_ID: str = Field(default="")
    FIREBASE_SERVICE_ACCOUNT_KEY_PATH: str = Field(default="")
    FIREBASE_SERVICE_ACCOUNT_KEY_JSON: str = Field(default="")

    # =========================================================================
    # CORS
    # =========================================================================
    CORS_ORIGINS: str = Field(default="http://localhost:3000,http://localhost:3001")

    @property
    def CORS_ORIGINS_LIST(self) -> List[str]:
        """Parse comma-separated origins."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    # =========================================================================
    # Face Verification Provider
    # =========================================================================
    FACE_PROVIDER: str = Field(default="aws")

    # =========================================================================
    # Rate Limiting
    # =========================================================================
    RATE_LIMIT_REQUESTS: int = Field(default=100)
    RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60)

    # =========================================================================
    # Logging
    # =========================================================================
    LOG_LEVEL: str = Field(default="INFO")
    LOG_FORMAT: str = Field(default="json")

    # =========================================================================
    # Admin Panel
    # =========================================================================
    ADMIN_PANEL_URL: str = Field(default="http://localhost:3000")


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()