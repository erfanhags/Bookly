import os

# Must be set BEFORE the app is imported (settings are read at import time).
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-test-secret-key-0123456789"
os.environ["RATE_LIMIT_ENABLED"] = "false"

import pytest  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.dialects.postgresql import ExcludeConstraint  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core import model_registry  # noqa: E402,F401
from app.core.database import Base  # noqa: E402
from app.modules.bookings.models import BookingItem  # noqa: E402


@pytest.fixture()
def db():
    """
    In-memory SQLite session with the real models.

    SQLite has no EXCLUDE constraint, so the Postgres-only double-booking
    guard on booking_items is dropped here. That guard is not covered by these
    tests; test it against a real PostgreSQL database.
    """
    for constraint in list(BookingItem.__table__.constraints):
        if isinstance(constraint, ExcludeConstraint):
            BookingItem.__table__.constraints.discard(constraint)

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    session = sessionmaker(bind=engine, autoflush=False)()

    yield session

    session.close()
    engine.dispose()


@pytest.fixture()
def client(db):
    from fastapi.testclient import TestClient

    from app.core.database import get_db
    from app.main import app

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
