from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.infrastructure.persistence.document_engine.data_source_table import (
    data_source_table,
)
from app.infrastructure.persistence.document_engine.document_metadata_table import (
    document_metadata_table,
)
from app.infrastructure.persistence.document_engine.generation_request_table import (
    generation_request_table,
)


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    document_metadata_table.create(engine)
    data_source_table.create(engine)
    generation_request_table.create(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()
