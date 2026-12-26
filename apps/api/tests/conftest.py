"""
Test configuration and fixtures.

Provides:
- Database session with savepoint (rollback after each test)
- JWT token minting for authenticated tests
- HTTPX AsyncClient with proper headers
"""

import os
import uuid
from collections.abc import AsyncGenerator, Generator
from dataclasses import dataclass

import pytest
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from tests.support.worker_database import create_worker_database, use_worker_database

# Set test environment variables BEFORE any app imports
os.environ.setdefault("TESTING", "1")  # Enable test mode (in-memory rate limiter)
os.environ.setdefault("ENV", "test")
os.environ.setdefault("MATCH_CASE_EXPANSION_ENABLED", "true")
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-0123456789abcdef")
_test_fernet_key = os.environ.get("FERNET_KEY") or Fernet.generate_key().decode()
os.environ.setdefault("FERNET_KEY", _test_fernet_key)
os.environ.setdefault("META_ENCRYPTION_KEY", _test_fernet_key)
os.environ.setdefault("VERSION_ENCRYPTION_KEY", _test_fernet_key)
os.environ.setdefault("DATA_ENCRYPTION_KEY", _test_fernet_key)
os.environ.setdefault("PII_HASH_KEY", "test-pii-hash-key-0123456789abcdef")
os.environ.setdefault("ZOOM_CLIENT_ID", "test-zoom-client-id")
os.environ.setdefault("ZOOM_CLIENT_SECRET", "test-zoom-client-secret")
os.environ.setdefault("GOOGLE_CLIENT_ID", "test-google-client-id")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "test-google-client-secret")
os.environ.setdefault("WIF_OIDC_ISSUER", "https://test")

_oidc_private_key = os.environ.get("WIF_OIDC_PRIVATE_KEY")
if not _oidc_private_key:
    _test_oidc_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    _oidc_private_key = _test_oidc_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    os.environ.setdefault("WIF_OIDC_PRIVATE_KEY", _oidc_private_key)
os.environ.setdefault("WIF_OIDC_KEY_ID", "test-wif-key")

# =============================================================================
# Configuration
# =============================================================================


@pytest.hookimpl(optionalhook=True)
def pytest_configure_node(node):
    create_worker_database(node)


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    use_worker_database(config)


def pytest_collection_modifyitems(config, items):
    from tests.support.param_ids import oversized_param_ids

    offenders = oversized_param_ids(items)
    if offenders:
        raise pytest.UsageError(
            "Give large bytes/str parameters explicit short ids= values:\n" + "\n".join(offenders)
        )


# =============================================================================
# Database Fixtures
# =============================================================================


@pytest.fixture(scope="session")
def db_engine():
    """Yields the SQLAlchemy engine."""
    from app.db.session import engine

    yield engine


@pytest.fixture(scope="function")
def db(db_engine) -> Generator:
    """
    Creates a database session for tests.
    """
    from sqlalchemy import event

    from app.db.session import SessionLocal

    connection = db_engine.connect()
    transaction = connection.begin()
    session = SessionLocal(bind=connection)

    # Start a SAVEPOINT so application code can call session.commit()
    # without committing the outer test transaction.
    session.begin_nested()

    @event.listens_for(session, "after_transaction_end")
    def _restart_savepoint(session_, transaction_):  # type: ignore[no-redef]
        parent = getattr(transaction_, "_parent", None)
        if transaction_.nested and parent is not None and not parent.nested:
            # Guard against InvalidRequestError when code uses `with db.begin_nested():`
            # context managers that leave the session in a closed transaction context.
            try:
                if session_.in_transaction():
                    session_.begin_nested()
            except Exception:
                pass  # Savepoint restart failed, test will still rollback outer transaction

    yield session

    session.close()
    # Only rollback if the transaction is still active (not already rolled back due to error)
    if transaction.is_active:
        transaction.rollback()
    connection.close()


@pytest.fixture(scope="session", autouse=True)
def _use_temp_local_storage(tmp_path_factory):
    """Route test attachment storage to a temp directory."""
    from app.core.config import settings

    temp_dir = tmp_path_factory.mktemp("attachments")
    settings.STORAGE_BACKEND = "local"
    settings.LOCAL_STORAGE_PATH = str(temp_dir)
    yield


@pytest.fixture(autouse=True)
def _isolate_request_metrics(request, monkeypatch):
    """Keep unrelated HTTP tests from writing metrics outside their rollback transaction."""
    if request.node.get_closest_marker("request_metrics"):
        return
    from app import main

    monkeypatch.setattr(main, "_record_metrics", lambda *_args, **_kwargs: False)


# =============================================================================
# Entity Fixtures
# =============================================================================


@pytest.fixture(scope="function")
def test_org(db):
    """Create a test organization."""
    from app.db.models import Organization

    org = Organization(
        id=uuid.uuid4(),
        name="Test Organization",
        slug=f"test-org-{uuid.uuid4().hex[:8]}",
        ai_enabled=True,
    )
    db.add(org)
    db.flush()
    return org


@pytest.fixture(scope="function")
def default_stage(db, test_org):
    """Create a default pipeline and stage for the test organization.

    Required since Case.stage_id is NOT NULL after Pipeline Phase 2.
    """
    from app.db.models import Pipeline, PipelineStage

    pipeline = Pipeline(
        id=uuid.uuid4(),
        organization_id=test_org.id,
        name="Test Pipeline",
        is_default=True,
        current_version=1,
    )
    db.add(pipeline)
    db.flush()

    stage = PipelineStage(
        id=uuid.uuid4(),
        pipeline_id=pipeline.id,
        slug="new_unread",
        label="New Unread",
        color="#3B82F6",
        stage_type="intake",
        order=1,
        is_active=True,
        is_intake_stage=True,
    )
    db.add(stage)
    db.flush()

    return stage


@pytest.fixture(scope="function")
def test_user(db, test_org):
    """Create a test user with membership in test_org."""
    from app.db.enums import Role
    from app.db.models import Membership, User

    user = User(
        id=uuid.uuid4(),
        email=f"test-{uuid.uuid4().hex[:8]}@test.com",
        display_name="Test User",
        token_version=1,
        is_active=True,
    )
    db.add(user)
    db.flush()

    membership = Membership(
        id=uuid.uuid4(),
        user_id=user.id,
        organization_id=test_org.id,
        role=Role.DEVELOPER,
    )
    db.add(membership)
    db.flush()

    return user


# =============================================================================
# Auth Fixtures
# =============================================================================


@dataclass
class TestAuth:
    """Test authentication context."""

    user: object
    org: object
    token: str
    cookie_name: str


@pytest.fixture(scope="function")
def test_auth(db, test_user, test_org):
    """Create JWT token for test user."""
    from app.core.deps import COOKIE_NAME
    from app.core.security import create_session_token
    from app.db.enums import Role
    from app.services import session_service

    token = create_session_token(
        user_id=test_user.id,
        org_id=test_org.id,
        role=Role.DEVELOPER.value,
        token_version=test_user.token_version,
        mfa_verified=True,
        mfa_required=True,
    )
    session_service.create_session(
        db=db,
        user_id=test_user.id,
        org_id=test_org.id,
        token=token,
        request=None,
    )
    return TestAuth(
        user=test_user,
        org=test_org,
        token=token,
        cookie_name=COOKIE_NAME,
    )


# =============================================================================
# Client Fixtures
# =============================================================================


@pytest.fixture(scope="function")
async def client(db) -> AsyncGenerator:
    """
    Create unauthenticated AsyncClient for testing public endpoints.
    """
    from httpx import ASGITransport, AsyncClient

    from app.core.deps import get_db
    from app.main import app

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="https://test") as c:
        yield c

    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
async def authed_client(db, test_auth) -> AsyncGenerator:
    """
    Create authenticated AsyncClient with JWT cookie and CSRF header.
    """
    from httpx import ASGITransport, AsyncClient

    from app.core.csrf import CSRF_COOKIE_NAME, CSRF_HEADER, generate_csrf_token
    from app.core.deps import get_db
    from app.main import app

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    csrf_token = generate_csrf_token()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="https://test",
        cookies={test_auth.cookie_name: test_auth.token, CSRF_COOKIE_NAME: csrf_token},
        headers={CSRF_HEADER: csrf_token},
    ) as c:
        yield c

    app.dependency_overrides.clear()
