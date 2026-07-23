from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


def create_engine_from_url(url: str) -> Engine:
    """
    Create a SQLAlchemy engine from a database URL.
    Used by both production and test environments.
    """
    return create_engine(
        url,
        echo=settings.DEBUG,
        future=True,
    )


# Production Engine
engine = create_engine_from_url(
    settings.DATABASE_URL,
)


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    class_=Session,
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
