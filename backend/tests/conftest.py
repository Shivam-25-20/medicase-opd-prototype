"""Pytest fixtures providing isolated per-test SQLite databases and FastAPI test clients."""

from collections.abc import Generator
from pathlib import Path
import secrets

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.rate_limit import rate_limiter
from app.db.base import Base
from app.db.seed import seed_synthetic_demo_data
from app.db.session import build_engine, get_db
from app.main import create_app
import app.models  # noqa: F401


@pytest.fixture(autouse=True)
def _reset_rate_limiter() -> Generator[None, None, None]:
    rate_limiter.reset()
    yield
    rate_limiter.reset()


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    """Create isolated test settings with temporary SQLite DB and upload directory."""
    db_file = tmp_path / "test_medicase.db"
    upload_dir = tmp_path / "uploads"
    return Settings(
        APP_ENV="testing",
        DEBUG=False,
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        SECRET_KEY=secrets.token_hex(32),
        UPLOAD_DIR=str(upload_dir),
        GEMINI_API_KEY="",
    )


@pytest.fixture()
def db_engine(test_settings: Settings) -> Generator[Engine, None, None]:
    """Create and tear down an isolated per-test SQLite engine."""
    engine = build_engine(test_settings.DATABASE_URL)
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def session_factory(db_engine: Engine) -> sessionmaker[Session]:
    """Provide a thread-safe SQLAlchemy sessionmaker bound to the test engine."""
    return sessionmaker(bind=db_engine, autoflush=False, autocommit=False, expire_on_commit=False)


@pytest.fixture()
def db_session(session_factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    """Provide a clean SQLAlchemy session per test."""
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def demo_credentials() -> dict[str, str]:
    """Generate ephemeral per-test credentials for seeded synthetic staff fixtures."""
    return {
        "password": secrets.token_urlsafe(12),
        "staff_pin": "654321",
    }


@pytest.fixture()
def seeded_db(db_session: Session, demo_credentials: dict[str, str]) -> Session:
    """Provide a database session seeded with catalogs and synthetic test fixtures."""
    seed_synthetic_demo_data(
        db_session,
        demo_password=demo_credentials["password"],
        staff_pin=demo_credentials["staff_pin"],
    )
    return db_session


@pytest.fixture()
def fastapi_app(
    test_settings: Settings,
    session_factory: sessionmaker[Session],
    seeded_db: Session,
):
    """Provide a FastAPI app instance wired to the isolated test DB."""
    _ = seeded_db
    app = create_app(settings_override=test_settings)

    def _override_get_db() -> Generator[Session, None, None]:
        req_session = session_factory()
        try:
            yield req_session
        finally:
            req_session.close()

    app.dependency_overrides[get_db] = _override_get_db
    return app


@pytest.fixture()
def client(fastapi_app) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient wired to fresh per-request sessions on the seeded DB."""
    with TestClient(fastapi_app) as test_client:
        yield test_client
