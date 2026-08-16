from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "EduNova ERP"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    DATABASE_URL: str
    TEST_DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    JWT_ISSUER: str = "EduNova"
    JWT_AUDIENCE: str = "EduNovaAPI"

    # CORS allow-list (comma-separated origins). Default = local Vite dev.
    # ADR-043: explicit allow-list; never wildcard-with-credentials.
    CORS_ORIGINS: str = "http://localhost:5173"

    # ADR-045 T0 — Document Engine storage foundation: filesystem base path
    # for generated document artifacts (Docker-volume-first direction).
    # Keys are always tenant-scoped; never a user-controlled path.
    DOCUMENT_STORAGE_PATH: str = "storage/documents"

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
    )


settings = Settings()  # type: ignore[call-arg]
