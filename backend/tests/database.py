from sqlalchemy.orm import sessionmaker

import app.db.base  # noqa: F401
from app.core.config import settings
from app.db.session import (
    Base,
    create_engine_from_url,
)

# Test Engine
engine = create_engine_from_url(
    settings.TEST_DATABASE_URL,
)

TestingSessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def create_database() -> None:
    Base.metadata.create_all(bind=engine)


def drop_database() -> None:
    Base.metadata.drop_all(bind=engine)
