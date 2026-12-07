from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from backend.app.core.config import settings

_db_url = make_url(settings.DATABASE_URL)
_connect_args: dict = {"connect_timeout": 10}
# Neon's -pooler uses PgBouncer in transaction mode; disable psycopg3 server-side prepared statements.
if _db_url.drivername == "postgresql+psycopg":
    _connect_args["prepare_threshold"] = None

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
    pool_size=5,
    max_overflow=10,
    connect_args=_connect_args,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def check_database_connection() -> None:
    """Verify PostgreSQL connectivity using a lightweight SELECT 1 query."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
