import os
import tempfile
from pathlib import Path
import pytest

_temp=tempfile.TemporaryDirectory(prefix="facade-tests-")
os.environ["DATABASE_URL"]="sqlite:///"+str(Path(_temp.name)/"test.db")
os.environ["IMAGE_STORAGE_PATH"]=str(Path(_temp.name)/"images")
os.environ["JWT_SECRET_KEY"]="test-secret-for-isolated-test-process"
os.environ["APP_ENV"]="development"
os.environ["VISION_PROVIDER"]="none"
os.environ["VISION_API_KEY"]=""
os.environ["LOCAL_INPAINT_ENABLED"]="false"
os.environ["SEGMENTATION_PROVIDER"]="none"
from fastapi.testclient import TestClient
from backend.app.main import app

@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
