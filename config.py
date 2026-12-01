from pathlib import Path
import os

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
ENVIRONMENT = os.getenv("FLASK_ENV", "development").strip().lower()
if ENVIRONMENT == "production" and not os.getenv("SECRET_KEY"):
    raise RuntimeError("SECRET_KEY is required when FLASK_ENV=production")

UPLOAD_FOLDER = Path(os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "uploads")))
if not UPLOAD_FOLDER.is_absolute():
    UPLOAD_FOLDER = BASE_DIR / UPLOAD_FOLDER
OUTPUT_FOLDER = BASE_DIR / "outputs"
PRODUCTS_FILE = BASE_DIR / "data" / "products.json"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}
MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", str(5 * 1024 * 1024)))
SECRET_KEY = os.getenv("SECRET_KEY", "change-me")
FLASK_ENV = ENVIRONMENT
DEBUG = ENVIRONMENT == "development"
INSTANCE_FOLDER = BASE_DIR / "instance"
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
SQLALCHEMY_DATABASE_URI = DATABASE_URL or "sqlite:///" + str(INSTANCE_FOLDER / "app.db")
SQLALCHEMY_TRACK_MODIFICATIONS = False
SQLALCHEMY_ENGINE_OPTIONS = {
    "pool_pre_ping": True,
    "pool_recycle": 280,
}
SESSION_COOKIE_HTTPONLY = os.getenv("SESSION_COOKIE_HTTPONLY", "True").lower() == "true"
SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
SESSION_COOKIE_SECURE = ENVIRONMENT == "production" or os.getenv("SESSION_COOKIE_SECURE", "False").lower() == "true"

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
INSTANCE_FOLDER.mkdir(parents=True, exist_ok=True)
