from sqlalchemy import create_engine, event, text
from sqlalchemy.pool import NullPool
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from .config import DATABASE_URL

class Base(DeclarativeBase):
    pass

from .config import VERCEL

url = make_url(DATABASE_URL)
if url.drivername in ("postgres", "postgresql"):
    url = url.set(drivername="postgresql+psycopg")
options = {"connect_args": {"check_same_thread": False}} if url.get_backend_name() == "sqlite" else {}
if VERCEL and url.get_backend_name() == "postgresql":
    options = {"poolclass": NullPool, "connect_args": {"prepare_threshold": None, "sslmode": "require"}}
engine = create_engine(url, **options)
if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")
Session = sessionmaker(bind=engine, expire_on_commit=False)

def db():
    with Session() as session:
        yield session
