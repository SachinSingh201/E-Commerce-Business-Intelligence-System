import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parents[3]  # ecommerce-bi-system/
REPO_ROOT = PROJECT_DIR.parent
DATA_RAW_DIR = PROJECT_DIR / "data" / "raw"
DEFAULT_SQLITE_PATH = PROJECT_DIR / "data" / "olist_bi.db"

# Load .env from ecommerce-bi-system/ or repo root if present
for env_candidate in (PROJECT_DIR / ".env", REPO_ROOT / ".env"):
    if env_candidate.exists():
        load_dotenv(env_candidate, override=False)


class Settings:
    PROJECT_NAME: str = os.getenv("PROJECT_NAME", "Olist E-Commerce BI System")
    COMPANY_NAME: str = os.getenv("COMPANY_NAME", "Olist Brazil Marketplace")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    # Database settings: prefer explicit DATABASE_URL; otherwise build Postgres URL if DB_ENGINE=postgres,
    # or fall back to local SQLite for zero-config local/CI execution.
    DB_ENGINE: str = os.getenv("DB_ENGINE", "sqlite").lower()
    DB_USER: str = os.getenv("DB_USER", "ecommerce_user")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "root123")
    DB_HOST: str = os.getenv("DB_HOST", "localhost")
    DB_PORT: str = os.getenv("DB_PORT", "5432")
    DB_NAME: str = os.getenv("DB_NAME", "ecommerce_bi")

    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")
    FORECAST_CACHE_TTL_SECONDS: int = int(os.getenv("FORECAST_CACHE_TTL_SECONDS", "3600"))

    @property
    def DATABASE_URL(self) -> str:
        explicit = os.getenv("DATABASE_URL")
        if explicit:
            return explicit
        if self.DB_ENGINE in ("postgres", "postgresql"):
            return (
                f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}"
                f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
            )
        return f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"

    @property
    def cors_origins_list(self) -> list[str]:
        if self.CORS_ORIGINS.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
