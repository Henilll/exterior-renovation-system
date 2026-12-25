"""Start an isolated, migrated API for Playwright; clean up on shutdown."""
import os
import sys
import tempfile
from pathlib import Path

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
with tempfile.TemporaryDirectory(prefix="facade-e2e-") as temp:
    os.environ["DATABASE_URL"]="sqlite:///"+str(Path(temp)/"studio.db")
    os.environ["IMAGE_STORAGE_PATH"]=str(Path(temp)/"images")
    os.environ["JWT_SECRET_KEY"]="e2e-only-secret"
    os.environ["FRONTEND_URL"]="http://127.0.0.1:5174"
    os.environ["APP_ENV"]="development"
    os.environ["DEMO_MODE"]="true"
    os.environ["AI_IMAGE_PROVIDER"]="none"
    os.environ["SEGMENTATION_PROVIDER"]="none"
    from alembic import command
    from alembic.config import Config
    import uvicorn
    command.upgrade(Config(str(root/"backend/alembic.ini")),"head")
    uvicorn.run("backend.app.main:app",host="127.0.0.1",port=8001)
