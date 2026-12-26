import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from alembic import context
from sqlalchemy import engine_from_config, pool
from sqlalchemy.engine import make_url
from app.db import Base
from app.config import DATABASE_URL
url = make_url(DATABASE_URL)
if url.drivername in ("postgres", "postgresql"):
    url = url.set(drivername="postgresql+psycopg")
from app import models
config=context.config
target_metadata=Base.metadata
if context.is_offline_mode():
    context.configure(url=url,target_metadata=target_metadata,literal_binds=True)
    with context.begin_transaction(): context.run_migrations()
else:
    from sqlalchemy import create_engine
    connectable=create_engine(url,poolclass=pool.NullPool,connect_args={"prepare_threshold":None,"sslmode":"require"} if url.get_backend_name()=="postgresql" else {})
    with connectable.connect() as connection:
        context.configure(connection=connection,target_metadata=target_metadata,render_as_batch=DATABASE_URL.startswith("sqlite"))
        with context.begin_transaction(): context.run_migrations()
