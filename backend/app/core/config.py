from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict




class Settings(BaseSettings):
    # ----- App -----
    APP_NAME: str = "ASETT"
    APP_ENV: str = "development"
    APP_PORT: int = 4000
    APP_HOST: str = "0.0.0.0"
    APP_URL: str = "http://localhost:4000"
    APP_DEBUG: bool = True
    APP_TIMEZONE: str = "UTC"
    API_V1_PREFIX: str = "/api/v1"

    # ----- Database -----
    DB_HOST: str
    DB_PORT: int = 3306
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    # ----- JWT / Sessions -----
    JWT_SECRET: str
    JWT_REFRESH_SECRET: str
    JWT_GUEST_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_EXPIRES_MINUTES: int = 15
    JWT_REFRESH_EXPIRES_DAYS: int = 7
    JWT_GUEST_EXPIRES_MINUTES: int = 30

    # ----- Password / Security -----
    BCRYPT_ROUNDS: int = 12              # kept for compatibility; we use Argon2
    MAX_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_MINUTES: int = 15
    PASSWORD_MIN_LENGTH: int = 12

    # ----- MFA / Verification -----
    MFA_CODE_LENGTH: int = 6
    MFA_CODE_EXPIRY_MINUTES: int = 10
    EMAIL_VERIFICATION_EXPIRY_HOURS: int = 24
    PASSWORD_RESET_EXPIRY_MINUTES: int = 30
    GUEST_VERIFICATION_EXPIRY_MINUTES: int = 30

    # ----- Email (SMTP) -----
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = False
    SMTP_FROM_EMAIL: str = "noreply@asett.local"
    SMTP_FROM_NAME: str = "ASETT Notifications"

    # ----- CORS / Frontend -----
    FRONTEND_URL: str = "http://localhost:3000"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # ----- File Uploads -----
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE_MB: int = 25
    ALLOWED_FILE_EXTENSIONS: str = ".dat,.docx,.pdf,.txt,.xlsx,.zip,.edi"

    # ----- Logging -----
    LOG_LEVEL: str = "DEBUG"
    LOG_FILE: str = "./logs/app.log"

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"mysql+asyncmy://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
        )

    @property
    def CORS_ORIGINS_LIST(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def ALLOWED_FILE_EXTENSIONS_LIST(self) -> list[str]:
        return [e.strip() for e in self.ALLOWED_FILE_EXTENSIONS.split(",") if e.strip()]

    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()