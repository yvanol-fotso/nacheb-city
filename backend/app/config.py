import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT = BACKEND_DIR.parent
load_dotenv(BACKEND_DIR / ".env")
load_dotenv()


def _bool(v: str | None, default=False) -> bool:
    return default if v is None else v.strip().lower() in ("1", "true", "yes", "on")


def _database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        u = quote_plus(os.getenv("POSTGRES_USER", "nacheb"))
        p = quote_plus(os.getenv("POSTGRES_PASSWORD", "nacheb"))
        h = os.getenv("POSTGRES_HOST", "localhost")
        port = os.getenv("POSTGRES_PORT", "5432")
        d = os.getenv("POSTGRES_DB", "nacheb")
        return f"postgresql+psycopg2://{u}:{p}@{h}:{port}/{d}"
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    return url


class Settings:
    database_url = _database_url()
    secret_key = os.getenv("SECRET_KEY", "change-me-in-production")
    token_minutes = int(os.getenv("TOKEN_MINUTES", "720"))
    app_name = os.getenv("APP_NAME", "Nacheb City").strip() or "Nacheb City"
    admin_username = os.getenv("ADMIN_USERNAME", "admin_demo")
    admin_password = os.getenv("ADMIN_PASSWORD", "admin1234")
    superadmin_email = os.getenv("SUPERADMIN_EMAIL", "").strip().lower()
    reset_superadmin_password = _bool(os.getenv("RESET_SUPERADMIN_PASSWORD"))
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
    reset_minutes = int(os.getenv("RESET_LINK_MINUTES", "30"))
    mail_provider = os.getenv("MAIL_PROVIDER", "auto").strip().lower()
    resend_api_key = os.getenv("RESEND_API_KEY", "").strip()
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    smtp_security = os.getenv("SMTP_SECURITY", "starttls").strip().lower()
    mail_from = os.getenv("MAIL_FROM", "").strip() or smtp_user or "onboarding@resend.dev"
    cors_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
    seed_demo = _bool(os.getenv("SEED_DEMO"), True)
    upload_dir = Path(os.getenv("UPLOAD_DIR", str(ROOT / "uploads")))
    max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "10"))
    r2_account_id = os.getenv("R2_ACCOUNT_ID", "").strip()
    r2_access_key_id = os.getenv("R2_ACCESS_KEY_ID", "").strip()
    r2_secret_access_key = os.getenv("R2_SECRET_ACCESS_KEY", "").strip()
    r2_bucket = os.getenv("R2_BUCKET", "").strip()
    r2_endpoint_url = os.getenv("R2_ENDPOINT_URL", "").strip()


settings = Settings()
