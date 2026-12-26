import os
import importlib.util
import secrets
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
VERCEL = os.getenv("VERCEL") == "1"
DATA = Path(os.getenv("IMAGE_STORAGE_PATH", "/tmp/renovascope-images" if VERCEL else str(ROOT / "data" / "images"))).resolve()
DATA.mkdir(parents=True, exist_ok=True)
ENV = os.getenv("APP_ENV", "production" if VERCEL else "development")
SECRET = os.getenv("JWT_SECRET_KEY")
if not SECRET:
    if ENV == "production":
        raise RuntimeError("JWT_SECRET_KEY is required in production")
    secret_file = DATA.parent / ".jwt-secret"
    if not secret_file.exists():
        secret_file.write_text(secrets.token_urlsafe(48))
        secret_file.chmod(0o600)
    SECRET = secret_file.read_text()
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'data' / 'studio.db'}")
if VERCEL and not os.getenv("DATABASE_URL"):
    raise RuntimeError("Vercel requires a Neon DATABASE_URL")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
MAX_UPLOAD = int(os.getenv("MAX_UPLOAD_MB", "3" if VERCEL else "15")) * 1024 * 1024
DEMO_MODE = os.getenv("DEMO_MODE", "true" if ENV != "production" else "false").lower() == "true"
PUBLIC_WORKSPACE = os.getenv("PUBLIC_WORKSPACE", "true" if VERCEL else "false").lower() == "true"
# Free-tier vision is opt-in. Rendering stays on the local machine.
VISION_PROVIDER = os.getenv("VISION_PROVIDER", "none").lower()
VISION_KEY = os.getenv("VISION_API_KEY", "")
VISION_MODEL = os.getenv("VISION_MODEL", "")
LOCAL_INPAINT = os.getenv("LOCAL_INPAINT_ENABLED", "false").lower() == "true"
LOCAL_INPAINT_MODEL = os.getenv("LOCAL_INPAINT_MODEL", "stable-diffusion-v1-5/stable-diffusion-inpainting")

def local_detection_ready():
    return all(importlib.util.find_spec(name) for name in ("torch", "transformers"))

def ai_ready():
    return True

def detection_provider():
    if VISION_PROVIDER in ("gemini", "groq") and VISION_KEY:
        return VISION_PROVIDER
    return "local"

def detection_ready():
    return detection_provider() != "local" or local_detection_ready()


ALLOWED_ORIGINS = [FRONTEND_URL] if ENV == "production" else list(set([FRONTEND_URL, "http://localhost:5173", "http://127.0.0.1:5173"]))
