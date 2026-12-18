"""GET /matches/{id} from the web server: the tenant-host check behind the 403 prefetches.

The browser calls the shared API host with Origin set to its tenant page. The Next.js server
prefetch sent the session cookie with no Origin, so get_current_session ->
_validate_request_host answered 403 "Session invalid for this domain". The web server now sends
the tenant page Origin (apps/web/lib/server-api-headers.ts, buildServerSessionApiHeaders).
"""

import uuid
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import settings
from app.core.deps import COOKIE_NAME, get_db
from app.core.security import create_session_token
from app.db.enums import Role
from app.db.models import Membership, Organization, User
from app.main import app
from app.services import session_service
from tests.match_fixtures import seed_surrogate_match

BASE_DOMAIN = "surrogacy.example.com"
API_BASE_URL = f"https://api.{BASE_DOMAIN}"


@pytest.fixture
def platform_domain(monkeypatch):
    monkeypatch.setattr(settings, "PLATFORM_BASE_DOMAIN", BASE_DOMAIN)


@pytest.fixture
async def api_host_client(db, test_auth, platform_domain):
    """A client on the shared API host with the session cookie and no Origin, as the SSR fetch."""

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url=API_BASE_URL,
        cookies={test_auth.cookie_name: test_auth.token},
    ) as client:
        yield client
    app.dependency_overrides.clear()


def _origin(org) -> str:
    return f"https://{org.slug}.{BASE_DOMAIN}"


def _other_org_session(db):
    org = Organization(id=uuid.uuid4(), name="Other agency", slug=f"other-{uuid.uuid4().hex[:8]}")
    user = User(
        id=uuid.uuid4(),
        email=f"other-{uuid.uuid4().hex[:8]}@test.com",
        display_name="Other User",
        token_version=1,
        is_active=True,
    )
    db.add_all([org, user])
    db.flush()
    db.add(
        Membership(id=uuid.uuid4(), user_id=user.id, organization_id=org.id, role=Role.DEVELOPER)
    )
    db.flush()
    token = create_session_token(
        user_id=user.id,
        org_id=org.id,
        role=Role.DEVELOPER.value,
        token_version=user.token_version,
        mfa_verified=True,
        mfa_required=True,
    )
    session_service.create_session(db=db, user_id=user.id, org_id=org.id, token=token, request=None)
    return org, token


@pytest.mark.asyncio
async def test_server_prefetch_without_origin_gets_403_on_the_api_host(db, api_host_client):
    match = seed_surrogate_match(db, api_host_client)

    response = await api_host_client.get(f"/matches/{match.id}")

    assert response.status_code == 403
    assert response.json()["detail"] == "Session invalid for this domain"


@pytest.mark.asyncio
async def test_server_prefetch_with_tenant_origin_reads_the_match(db, test_auth, api_host_client):
    match = seed_surrogate_match(db, api_host_client)

    response = await api_host_client.get(
        f"/matches/{match.id}", headers={"Origin": _origin(test_auth.org)}
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(match.id)


@pytest.mark.asyncio
async def test_origin_of_another_tenant_is_denied(db, api_host_client):
    match = seed_surrogate_match(db, api_host_client)
    other_org, _ = _other_org_session(db)

    response = await api_host_client.get(
        f"/matches/{match.id}", headers={"Origin": _origin(other_org)}
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_match_of_another_organization_is_not_readable(db, test_auth, api_host_client):
    other_org, other_token = _other_org_session(db)
    foreign = seed_surrogate_match(db, SimpleNamespace(cookies={COOKIE_NAME: other_token}))
    foreign_id = foreign.id
    own_origin = _origin(test_auth.org)
    # Keep the foreign row out of the identity map so the read must pass the org filter.
    db.expunge(foreign)

    response = await api_host_client.get(f"/matches/{foreign_id}", headers={"Origin": own_origin})

    assert response.status_code == 404
    assert other_org.id != test_auth.org.id
