"""Run after Alembic migrations when preparing a deployment."""
from backend.app.db import Session
from backend.app.seed import seed_catalogue

with Session() as session:
    seed_catalogue(session)
