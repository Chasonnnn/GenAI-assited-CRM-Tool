"""Stored emails that the current validator rejects still read; new input stays strict."""

import uuid

import pytest
from email_validator import EmailNotValidError, validate_email

from app.db.models import Donor, Surrogate
from tests.test_donors import _client_for_org, _create_donor
from tests.test_surrogate_delivery_date import _create_surrogate

# A right-to-left label next to a label that breaks the IDNA Bidi Rule (RFC 5893).
BIDI_BREAKING = "partner@1.\u05d0\u05d1.com"
# Longer than 253 characters before IDNA encoding (NFD accents compose to fewer characters).
OVERLONG_DOMAIN = "partner@" + ".".join(["e\u0301" * 25] * 5) + ".com"
STORED = pytest.mark.parametrize("stored", [BIDI_BREAKING, OVERLONG_DOMAIN], ids=["bidi", "long"])


@STORED
def test_current_validator_rejects_the_stored_values(stored):
    with pytest.raises(EmailNotValidError):
        validate_email(stored, check_deliverability=False)


@STORED
@pytest.mark.asyncio
async def test_donor_profile_reads_stored_partner_email(db, test_org, stored):
    async with _client_for_org(db, test_org) as client:
        donor_id = (await _create_donor(client))["id"]
        donor = db.get(Donor, uuid.UUID(donor_id))
        donor.partner_email = stored
        db.flush()
        db.expire_all()

        profile = await client.get(f"/donors/{donor_id}/profile")
        assert profile.status_code == 200, profile.text
        assert profile.json()["partner_email"] == stored
        detail = await client.get(f"/donors/{donor_id}")
        assert detail.status_code == 200, detail.text

        update = await client.patch(f"/donors/{donor_id}", json={"partner_email": stored})
        assert update.status_code == 422, update.text
        create = await client.post(
            "/donors",
            json={"donor_type": "egg", "full_name": "Strict Donor", "email": stored},
        )
        assert create.status_code == 422, create.text


@STORED
@pytest.mark.asyncio
async def test_surrogate_reads_stored_emails(authed_client, db, stored):
    surrogate_id = (await _create_surrogate(authed_client))["id"]
    surrogate = db.get(Surrogate, uuid.UUID(surrogate_id))
    surrogate.partner_email = stored
    db.flush()
    db.expire_all()

    read = await authed_client.get(f"/surrogates/{surrogate_id}")
    assert read.status_code == 200, read.text
    assert read.json()["partner_email"] == stored

    update = await authed_client.patch(
        f"/surrogates/{surrogate_id}", json={"partner_email": stored}
    )
    assert update.status_code == 422, update.text
    create = await authed_client.post(
        "/surrogates", json={"full_name": "Strict Surrogate", "email": stored}
    )
    assert create.status_code == 422, create.text
