"""
Tests for Campaigns Module.

Tests the campaign model creation and service logic.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Query

from app.core.encryption import hash_email
from app.services import (
    campaign_audience,
    campaign_execution_service,
    campaign_run_service,
    campaign_suppression_service,
)
from app.utils.normalization import normalize_email

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def test_template(db, test_org):
    """Create a test email template."""
    from app.db.models import EmailTemplate

    template = EmailTemplate(
        id=uuid4(),
        organization_id=test_org.id,
        name="Test Campaign Template",
        subject="Hello {{full_name}}",
        body="<p>Test email body</p>",
        is_active=True,  # Correct field name
    )
    db.add(template)
    db.flush()
    return template


@pytest.fixture
def test_campaign(db, test_org, test_user, test_template):
    """Create a test campaign."""
    from app.db.models import Campaign

    campaign = Campaign(
        id=uuid4(),
        organization_id=test_org.id,
        name="Test Campaign",
        description="A test campaign",
        email_template_id=test_template.id,
        recipient_type="case",
        filter_criteria={"stage_id": str(uuid4())},
        status="draft",
        created_by_user_id=test_user.id,
    )
    db.add(campaign)
    db.flush()
    return campaign


def _configure_resend_provider(db, org_id):
    """Configure org-level Resend settings for campaign sends."""
    from app.services import resend_settings_service

    resend_settings_service.get_or_create_resend_settings(db, org_id, org_id)
    resend_settings_service.update_resend_settings(
        db,
        org_id,
        org_id,
        email_provider="resend",
        api_key="re_test_key",
        from_email="no-reply@example.com",
        verified_domain="example.com",
    )


# =============================================================================
# Campaign Service Tests
# =============================================================================


def test_campaign_service_get(db, test_org, test_campaign):
    """Test campaign service get function."""
    from app.services import campaign_service

    campaign = campaign_service.get_campaign(db, test_org.id, test_campaign.id)

    assert campaign is not None
    assert campaign.name == "Test Campaign"


def test_campaign_service_create(db, test_org, test_user, test_template):
    """Test campaign service create function."""
    from app.schemas.campaign import CampaignCreate
    from app.services import campaign_service

    create_data = CampaignCreate(
        name="New Service Campaign",
        email_template_id=test_template.id,
        recipient_type="case",
        filter_criteria={},
    )

    campaign = campaign_service.create_campaign(db, test_org.id, test_user.id, create_data)

    assert campaign is not None
    assert campaign.name == "New Service Campaign"
    assert campaign.status == "draft"


def test_campaign_service_create_rejects_past_scheduled_at(db, test_org, test_user, test_template):
    """Campaign create should reject scheduled_at in the past."""
    from app.schemas.campaign import CampaignCreate
    from app.services import campaign_service

    past_time = datetime.now(UTC) - timedelta(minutes=5)
    create_data = CampaignCreate(
        name="Past Scheduled Campaign",
        email_template_id=test_template.id,
        recipient_type="case",
        filter_criteria={},
        scheduled_at=past_time,
    )

    with pytest.raises(ValueError, match="scheduled_at must be in the future"):
        campaign_service.create_campaign(db, test_org.id, test_user.id, create_data)


def test_campaign_service_update_rejects_past_scheduled_at(db, test_org, test_user, test_campaign):
    """Campaign update should reject scheduled_at in the past."""
    from app.schemas.campaign import CampaignUpdate
    from app.services import campaign_service

    past_time = datetime.now(UTC) - timedelta(minutes=5)
    update_data = CampaignUpdate(scheduled_at=past_time)

    with pytest.raises(ValueError, match="scheduled_at must be in the future"):
        campaign_service.update_campaign(
            db, org_id=test_org.id, campaign_id=test_campaign.id, data=update_data
        )


def test_campaign_preview_filters_intended_parent_status(db, test_org):
    from app.db.enums import IntendedParentStatus
    from app.db.models import IntendedParent
    from app.services import pipeline_service

    email_new = normalize_email("ip.new@example.com")
    email_matched = normalize_email("ip.matched@example.com")
    pipeline = pipeline_service.get_or_create_default_pipeline(
        db,
        test_org.id,
        entity_type="intended_parent",
    )
    new_stage = pipeline_service.get_stage_by_key(db, pipeline.id, IntendedParentStatus.NEW.value)
    matched_stage = pipeline_service.get_stage_by_key(
        db,
        pipeline.id,
        IntendedParentStatus.MATCHED.value,
    )
    assert new_stage is not None
    assert matched_stage is not None

    ip_new = IntendedParent(
        id=uuid4(),
        organization_id=test_org.id,
        intended_parent_number="I10001",
        full_name="IP New",
        email=email_new,
        email_hash=hash_email(email_new),
        stage_id=new_stage.id,
        status=IntendedParentStatus.NEW.value,
    )
    ip_matched = IntendedParent(
        id=uuid4(),
        organization_id=test_org.id,
        intended_parent_number="I10002",
        full_name="IP Matched",
        email=email_matched,
        email_hash=hash_email(email_matched),
        stage_id=matched_stage.id,
        status=IntendedParentStatus.MATCHED.value,
    )
    db.add_all([ip_new, ip_matched])
    db.flush()

    preview = campaign_audience.preview_recipients(
        db,
        test_org.id,
        "intended_parent",
        {"stage_slugs": [IntendedParentStatus.MATCHED.value]},
    )

    assert preview.total_count == 1
    assert preview.sample_recipients[0].entity_id == ip_matched.id


def _intended_parent_stage(db, org_id, key):
    from app.services import pipeline_service

    pipeline = pipeline_service.get_or_create_default_pipeline(
        db, org_id, entity_type="intended_parent"
    )
    return pipeline_service.get_stage_by_key(db, pipeline.id, key)


async def test_intended_parent_campaign_rejects_a_removed_status(
    authed_client, db, test_org, test_template
):
    from app.db.models import Campaign

    new, matched = (_intended_parent_stage(db, test_org.id, key) for key in ("new", "matched"))
    payload = {
        "name": "Parents",
        "email_template_id": str(test_template.id),
        "recipient_type": "intended_parent",
        "filter_criteria": {"stage_ids": [str(matched.id)]},
    }
    created = await authed_client.post("/campaigns", json=payload)
    assert created.status_code == 201, created.text
    assert created.json()["selected_stage_ids"] is None
    assert created.json()["unresolved_stage_slugs"] is None
    campaign_id = created.json()["id"]
    matched.is_active = False
    db.flush()

    # Each request must fail. A dropped stage would select every intended parent.
    for criteria in (payload["filter_criteria"], {"stage_slugs": ["not-a-status"]}):
        data = {**payload, "name": f"Parents {uuid4()}", "filter_criteria": criteria}
        assert (await authed_client.post("/campaigns", json=data)).status_code == 400
        changed = await authed_client.patch(
            f"/campaigns/{campaign_id}", json={"filter_criteria": criteria}
        )
        assert changed.status_code == 400, changed.text
    assert db.query(Campaign).filter(Campaign.organization_id == test_org.id).count() == 1
    assert db.query(Campaign).one().filter_criteria["stage_ids"] == [str(matched.id)]

    allowed = await authed_client.patch(
        f"/campaigns/{campaign_id}", json={"filter_criteria": {"stage_ids": [str(new.id)]}}
    )
    assert allowed.status_code == 200, allowed.text


async def test_rejected_status_does_not_save_other_campaign_changes(
    authed_client, db, test_campaign
):
    test_campaign.recipient_type = "intended_parent"
    db.commit()
    name = test_campaign.name

    # The organization has no intended parent pipeline yet, so the request also creates it.
    response = await authed_client.patch(
        f"/campaigns/{test_campaign.id}",
        json={"name": "Changed", "filter_criteria": {"stage_slugs": ["not-a-status"]}},
    )

    assert response.status_code == 400, response.text
    db.refresh(test_campaign)
    assert test_campaign.name == name


@pytest.mark.parametrize(
    ("ids", "slugs", "shown"),
    [
        ([], ["matched"], ["matched"]),
        (["new", "matched"], ["matched"], ["matched"]),
        (["new"], ["matched"], []),
        ([], ["not-a-status"], []),
    ],
)
async def test_older_slug_filter_is_returned_unchanged_beside_its_current_stages(
    authed_client, db, test_org, test_campaign, ids, slugs, shown
):
    from app.core.encryption import hash_email
    from app.db.models import IntendedParent, Organization

    other = Organization(id=uuid4(), name="Other", slug=f"other-{uuid4().hex[:8]}")
    db.add(other)
    db.flush()
    foreign = _intended_parent_stage(db, other.id, "matched")
    stages = {key: _intended_parent_stage(db, test_org.id, key) for key in ("new", "matched")}
    test_campaign.recipient_type = "intended_parent"
    test_campaign.filter_criteria = {
        "stage_ids": [str(stages[key].id) for key in ids],
        "stage_slugs": slugs,
    }
    saved = dict(test_campaign.filter_criteria)
    for number, (key, stage) in enumerate(stages.items()):
        email = f"older-filter-{key}@example.com"
        db.add(
            IntendedParent(
                organization_id=test_org.id,
                intended_parent_number=f"I2000{number}",
                full_name=key,
                email=email,
                email_hash=hash_email(email),
                stage_id=stage.id,
                status=key,
            )
        )
    db.flush()

    response = await authed_client.get(f"/campaigns/{test_campaign.id}")

    assert response.status_code == 200, response.text
    assert response.json()["filter_criteria"] == saved
    assert response.json()["selected_stage_ids"] == [str(stages[key].id) for key in shown]
    unresolved = [slug for slug in slugs if slug not in stages]
    assert response.json()["unresolved_stage_slugs"] == unresolved
    # The returned filter selects the same people as the saved campaign.
    campaign_preview = await authed_client.get(f"/campaigns/{test_campaign.id}/preview")
    filter_preview = await authed_client.post(
        "/campaigns/preview-filters",
        json={
            "recipient_type": "intended_parent",
            "filter_criteria": response.json()["filter_criteria"],
        },
    )
    assert filter_preview.status_code == 200, filter_preview.text
    for preview in (campaign_preview.json(), filter_preview.json()):
        assert [item["name"] for item in preview["sample_recipients"]] == shown
        assert preview["total_count"] == len(shown)
    denied = await authed_client.patch(
        f"/campaigns/{test_campaign.id}",
        json={"filter_criteria": {"stage_ids": [str(foreign.id)]}},
    )
    assert denied.status_code == 400, denied.text


@pytest.mark.parametrize("repeat_filter", [False, True], ids=["omitted", "equal"])
@pytest.mark.parametrize("disjoint", [False, True], ids=["unresolved", "disjoint"])
async def test_campaign_patch_preserves_unchanged_legacy_audience(
    authed_client, db, test_org, test_campaign, repeat_filter, disjoint
):
    from app.db.models import IntendedParent

    stage = _intended_parent_stage(db, test_org.id, "new")
    email = "parent@example.com"
    db.add(
        IntendedParent(
            organization_id=test_org.id,
            intended_parent_number="I30001",
            full_name="Parent",
            email=email,
            email_hash=hash_email(email),
            stage_id=stage.id,
            status="new",
        )
    )
    saved = (
        {
            "stage_ids": [str(stage.id)],
            "stage_slugs": ["matched"],
            "created_before": "2100-01-01T00:00:00+00:00",
        }
        if disjoint
        else {"stage_slugs": ["unknown"]}
    )
    test_campaign.recipient_type = "intended_parent"
    test_campaign.filter_criteria = saved
    db.flush()
    url = f"/campaigns/{test_campaign.id}"
    payload = {"name": "Updated", "recipient_type": "intended_parent"}
    if repeat_filter:
        payload["filter_criteria"] = saved

    response = await authed_client.patch(url, json=payload)

    assert response.status_code == 200, response.text
    db.refresh(test_campaign)
    assert test_campaign.name == "Updated"
    assert test_campaign.filter_criteria == saved
    preview = await authed_client.get(f"{url}/preview")
    assert preview.status_code == 200, preview.text
    assert preview.json()["total_count"] == 0
    assert preview.json()["sample_recipients"] == []


async def test_campaign_patch_replaces_unreadable_saved_filter(authed_client, db, test_campaign):
    test_campaign.filter_criteria = {"created_before": "invalid"}
    db.flush()

    response = await authed_client.patch(
        f"/campaigns/{test_campaign.id}", json={"filter_criteria": {"states": ["CA"]}}
    )

    assert response.status_code == 200, response.text
    assert response.json()["filter_criteria"]["states"] == ["CA"]


@pytest.mark.parametrize("recipient_type", ["intended_parent", "egg_donor", "sperm_donor"])
async def test_campaign_patch_validates_removed_stage_only_when_submitted(
    authed_client, db, test_org, test_campaign, recipient_type
):
    from app.services import pipeline_service

    pipeline = pipeline_service.get_or_create_default_pipeline(
        db, test_org.id, entity_type=recipient_type
    )
    stage = pipeline_service.get_stage_by_key(db, pipeline.id, "new")
    saved = {"stage_ids": [str(stage.id)], "stage_keys": ["new"], "has_email": True}
    test_campaign.recipient_type = recipient_type
    test_campaign.filter_criteria = saved
    stage.is_active = False
    db.flush()
    url = f"/campaigns/{test_campaign.id}"

    rejected = await authed_client.patch(url, json={"name": "Changed", "filter_criteria": saved})
    assert rejected.status_code == 400, rejected.text
    assert "Stage filter not found" in rejected.text
    db.refresh(test_campaign)
    assert test_campaign.name != "Changed"

    renamed = await authed_client.patch(url, json={"name": "Renamed"})
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["name"] == "Renamed"
    assert renamed.json()["filter_criteria"] == saved


@pytest.mark.parametrize("recipient_type", ["intended_parent", "egg_donor", "sperm_donor"])
async def test_campaign_channel_change_rejects_equal_removed_stage_id(
    authed_client, db, test_org, test_user, test_campaign, recipient_type
):
    from app.services import pipeline_service
    from tests.test_campaign_workflow_messaging import _published_message_template

    pipeline = pipeline_service.get_or_create_default_pipeline(
        db, test_org.id, entity_type=recipient_type
    )
    stage = pipeline_service.get_stage_by_key(db, pipeline.id, "new")
    stage.is_active = False
    saved = {"stage_ids": [str(stage.id)]}
    test_campaign.recipient_type = recipient_type
    test_campaign.filter_criteria = saved
    template = _published_message_template(
        db, test_org, test_user, purpose="promotional", body="Test message"
    )
    # Switch to email so donor messaging restrictions cannot mask the stage error.
    email_template_id = test_campaign.email_template_id
    test_campaign.channel = "messaging"
    test_campaign.email_template_id = None
    test_campaign.message_template_version_id = template.id
    db.flush()

    response = await authed_client.patch(
        f"/campaigns/{test_campaign.id}",
        json={
            "channel": "email",
            "email_template_id": str(email_template_id),
            "filter_criteria": saved,
        },
    )

    assert response.status_code == 400, response.text
    assert "Stage filter not found" in response.text
    db.refresh(test_campaign)
    assert test_campaign.channel == "messaging"


async def test_campaign_channel_change_preserves_equal_legacy_slugs(
    authed_client, db, test_org, test_user, test_campaign
):
    from tests.test_campaign_workflow_messaging import _published_message_template

    template = _published_message_template(
        db, test_org, test_user, purpose="promotional", body="Test message"
    )
    saved = {"stage_slugs": ["unknown"]}
    test_campaign.recipient_type = "intended_parent"
    test_campaign.filter_criteria = saved
    db.flush()

    response = await authed_client.patch(
        f"/campaigns/{test_campaign.id}",
        json={
            "channel": "messaging",
            "message_template_version_id": str(template.id),
            "filter_criteria": saved,
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["channel"] == "messaging"
    assert response.json()["filter_criteria"] == saved


async def test_older_surrogate_filter_is_returned_unchanged(
    authed_client, db, test_campaign, default_stage
):
    criteria = {"stage_ids": [str(default_stage.id)], "stage_slugs": ["not-a-stage"]}
    test_campaign.recipient_type = "case"
    test_campaign.filter_criteria = criteria
    db.flush()

    response = await authed_client.get(f"/campaigns/{test_campaign.id}")

    assert response.status_code == 200, response.text
    returned = response.json()["filter_criteria"]
    assert {key: returned.get(key) for key in criteria} == criteria
    assert response.json()["selected_stage_ids"] is None
    assert response.json()["unresolved_stage_slugs"] is None


async def test_older_slug_filter_excludes_soft_deleted_status(
    authed_client, db, test_org, test_campaign
):
    stage = _intended_parent_stage(db, test_org.id, "matched")
    test_campaign.recipient_type = "intended_parent"
    test_campaign.filter_criteria = {"stage_slugs": [stage.slug]}
    stage.is_active = False
    db.flush()

    response = await authed_client.get(f"/campaigns/{test_campaign.id}")

    assert response.status_code == 200, response.text
    assert response.json()["filter_criteria"] == {"stage_slugs": [stage.slug]}
    assert response.json()["selected_stage_ids"] == []
    assert response.json()["unresolved_stage_slugs"] == [stage.slug]


async def test_older_slug_filter_returns_unresolved_slugs_in_saved_order(
    authed_client, db, test_org, test_campaign
):
    current = _intended_parent_stage(db, test_org.id, "new")
    removed = _intended_parent_stage(db, test_org.id, "matched")
    removed.is_active = False
    test_campaign.recipient_type = "intended_parent"
    slugs = ["unknown", current.slug, removed.slug]
    test_campaign.filter_criteria = {"stage_slugs": slugs.copy()}
    db.flush()

    response = await authed_client.get(f"/campaigns/{test_campaign.id}")

    assert response.status_code == 200, response.text
    assert response.json()["filter_criteria"] == {"stage_slugs": slugs}
    assert response.json()["selected_stage_ids"] == [str(current.id)]
    assert response.json()["unresolved_stage_slugs"] == ["unknown", removed.slug]


async def test_reading_an_older_filter_does_not_create_a_pipeline(
    authed_client, db, test_org, test_campaign
):
    from app.db.models import Pipeline

    test_campaign.recipient_type = "intended_parent"
    test_campaign.filter_criteria = {"stage_slugs": ["matched"]}
    db.flush()

    response = await authed_client.get(f"/campaigns/{test_campaign.id}")

    assert response.status_code == 200, response.text
    assert response.json()["filter_criteria"]["stage_slugs"] == ["matched"]
    assert response.json()["unresolved_stage_slugs"] == ["matched"]
    assert db.query(Pipeline).filter(Pipeline.entity_type == "intended_parent").count() == 0


def test_campaign_service_list_skips_count_for_short_first_page(
    db, test_org, test_campaign, monkeypatch
):
    from app.services import campaign_service

    original_count = Query.count

    def _count_should_not_be_called(self, *args, **kwargs):
        if self.column_descriptions and self.column_descriptions[0].get("name") == "Campaign":
            raise AssertionError("list_campaigns should not call Query.count()")
        return original_count(self, *args, **kwargs)

    monkeypatch.setattr(Query, "count", _count_should_not_be_called)

    campaigns, total = campaign_service.list_campaigns(db, test_org.id, limit=50, offset=0)

    assert total == 1
    assert [campaign.id for campaign in campaigns] == [test_campaign.id]


def test_campaign_preview_skips_count_for_short_first_page(db, test_org, test_user, monkeypatch):
    from app.schemas.surrogate import SurrogateCreate
    from app.services import surrogate_service

    surrogate = surrogate_service.create_surrogate(
        db,
        test_org.id,
        test_user.id,
        SurrogateCreate(
            full_name="Preview Count Skip",
            email=f"preview-count-skip-{uuid4().hex[:8]}@example.com",
        ),
    )
    db.flush()

    original_count = Query.count

    def _count_should_not_be_called(self, *args, **kwargs):
        if self.column_descriptions and self.column_descriptions[0].get("name") == "Surrogate":
            raise AssertionError("preview_recipients should not call Query.count()")
        return original_count(self, *args, **kwargs)

    monkeypatch.setattr(Query, "count", _count_should_not_be_called)

    preview = campaign_audience.preview_recipients(db, test_org.id, "case", {}, limit=50)

    assert preview.total_count == 1
    assert [recipient.entity_id for recipient in preview.sample_recipients] == [surrogate.id]


def test_campaign_preview_reports_full_audience_counts_beyond_sample_limit(db, test_org, test_user):
    """Eligible/suppressed counts must cover the whole audience, not the sampled page."""
    from app.db.models import EmailSuppression
    from app.schemas.surrogate import SurrogateCreate
    from app.services import surrogate_service

    suppressed_email = normalize_email(f"preview-suppressed-{uuid4().hex[:8]}@example.com")
    surrogate_ids = set()
    for index in range(4):
        surrogate = surrogate_service.create_surrogate(
            db,
            test_org.id,
            test_user.id,
            SurrogateCreate(
                full_name=f"Preview Full Count {index}",
                email=f"preview-full-count-{index}-{uuid4().hex[:8]}@example.com",
            ),
        )
        surrogate_ids.add(surrogate.id)
    suppressed_surrogate = surrogate_service.create_surrogate(
        db,
        test_org.id,
        test_user.id,
        SurrogateCreate(full_name="Preview Suppressed", email=suppressed_email),
    )
    db.add(
        EmailSuppression(
            id=uuid4(),
            organization_id=test_org.id,
            email=suppressed_email,
            reason="opt_out",
        )
    )
    db.flush()

    preview = campaign_audience.preview_recipients(db, test_org.id, "case", {}, limit=2)

    assert preview.total_count == 5
    assert preview.eligible_count == 4
    assert preview.suppressed_count == 1
    assert len(preview.sample_recipients) == 2
    sampled_ids = {recipient.entity_id for recipient in preview.sample_recipients}
    assert suppressed_surrogate.id not in sampled_ids
    assert sampled_ids <= surrogate_ids


def test_campaign_preview_handles_more_than_65535_tenant_suppressions(
    db, db_engine, test_org, test_user
):
    """Large tenant suppression lists use one PostgreSQL array bind and stay scoped."""
    from sqlalchemy import event as sqlalchemy_event

    from app.db.models import EmailSuppression, Organization
    from app.schemas.surrogate import SurrogateCreate
    from app.services import surrogate_service

    suppressed_email = normalize_email(f"preview-scale-suppressed-{uuid4().hex}@example.com")
    foreign_suppressed_email = normalize_email(f"preview-scale-foreign-{uuid4().hex}@example.com")
    suppressed_surrogate = surrogate_service.create_surrogate(
        db,
        test_org.id,
        test_user.id,
        SurrogateCreate(full_name="Preview Scale Suppressed", email=suppressed_email),
    )
    eligible_surrogate = surrogate_service.create_surrogate(
        db,
        test_org.id,
        test_user.id,
        SurrogateCreate(full_name="Preview Scale Eligible", email=foreign_suppressed_email),
    )
    foreign_org = Organization(
        id=uuid4(),
        name="Preview Scale Foreign Organization",
        slug=f"preview-scale-foreign-{uuid4().hex}",
    )
    db.add_all(
        [
            foreign_org,
            EmailSuppression(
                id=uuid4(),
                organization_id=test_org.id,
                email=suppressed_email,
                reason="bounced",
            ),
            EmailSuppression(
                id=uuid4(),
                organization_id=foreign_org.id,
                email=foreign_suppressed_email,
                reason="bounced",
            ),
        ]
    )
    db.flush()
    db.execute(
        text(
            """
            INSERT INTO email_suppressions (organization_id, email, reason)
            SELECT :organization_id,
                   'preview-scale-' || value || '@example.com',
                   'bounced'
            FROM generate_series(1, 65535) AS value
            """
        ),
        {"organization_id": test_org.id},
    )

    suppression_statements: list[tuple[str, dict]] = []

    def capture_suppression_array_bind(
        _conn, _cursor, statement, parameters, _context, _executemany
    ):
        if isinstance(parameters, dict) and "suppressed_email_hashes" in parameters:
            suppression_statements.append((statement, parameters))

    sqlalchemy_event.listen(db_engine, "before_cursor_execute", capture_suppression_array_bind)
    try:
        preview = campaign_audience.preview_recipients(db, test_org.id, "case", {}, limit=10)
    finally:
        sqlalchemy_event.remove(db_engine, "before_cursor_execute", capture_suppression_array_bind)

    assert preview.total_count == 2
    assert preview.eligible_count == 1
    assert preview.suppressed_count == 1
    assert [recipient.entity_id for recipient in preview.sample_recipients] == [
        eligible_surrogate.id
    ]
    assert suppressed_surrogate.id not in {
        recipient.entity_id for recipient in preview.sample_recipients
    }
    assert len(suppression_statements) == 2
    assert all(" = ANY (" in statement for statement, _ in suppression_statements)
    assert all(len(parameters) < 20 for _, parameters in suppression_statements)
    assert all(
        len(parameters["suppressed_email_hashes"]) == 65536
        for _, parameters in suppression_statements
    )


def test_campaign_preview_full_counts_for_donor_recipients(db, test_org, test_user):
    """Donor previews count the full subtype audience and exclude the other subtype."""
    from app.db.models import EmailSuppression
    from app.schemas.donor import DonorCreate
    from app.services import donor_service

    suppressed_email = normalize_email(f"donor-suppressed-{uuid4().hex[:8]}@example.com")
    egg_donor_ids = set()
    for index in range(2):
        donor = donor_service.create_donor(
            db,
            test_org.id,
            test_user.id,
            DonorCreate(
                donor_type="egg",
                full_name=f"Preview Egg Donor {index}",
                email=f"preview-egg-{index}-{uuid4().hex[:8]}@example.com",
            ),
        )
        egg_donor_ids.add(donor.id)
    suppressed_donor = donor_service.create_donor(
        db,
        test_org.id,
        test_user.id,
        DonorCreate(donor_type="egg", full_name="Preview Suppressed Egg", email=suppressed_email),
    )
    donor_service.create_donor(
        db,
        test_org.id,
        test_user.id,
        DonorCreate(
            donor_type="sperm",
            full_name="Preview Sperm Donor",
            email=f"preview-sperm-{uuid4().hex[:8]}@example.com",
        ),
    )
    db.add(
        EmailSuppression(
            id=uuid4(),
            organization_id=test_org.id,
            email=suppressed_email,
            reason="bounced",
        )
    )
    db.flush()

    preview = campaign_audience.preview_recipients(db, test_org.id, "egg_donor", {}, limit=1)

    assert preview.total_count == 3
    assert preview.eligible_count == 2
    assert preview.suppressed_count == 1
    assert len(preview.sample_recipients) == 1
    assert preview.sample_recipients[0].entity_id in egg_donor_ids
    assert suppressed_donor.id not in {r.entity_id for r in preview.sample_recipients}


def test_list_suppressions_skips_count_for_short_first_page(db, test_org, monkeypatch):
    from app.db.models import EmailSuppression

    suppression = EmailSuppression(
        id=uuid4(),
        organization_id=test_org.id,
        email="suppressed-short-page@example.com",
        reason="opt_out",
    )
    db.add(suppression)
    db.flush()

    original_count = Query.count

    def _count_should_not_be_called(self, *args, **kwargs):
        if (
            self.column_descriptions
            and self.column_descriptions[0].get("name") == "EmailSuppression"
        ):
            raise AssertionError("list_suppressions should not call Query.count()")
        return original_count(self, *args, **kwargs)

    monkeypatch.setattr(Query, "count", _count_should_not_be_called)

    items, total = campaign_suppression_service.list_suppressions(
        db, test_org.id, limit=50, offset=0
    )

    assert total == 1
    assert [item.id for item in items] == [suppression.id]


def test_is_email_suppressed(db, test_org):
    """Test suppression checking function."""
    from app.db.models import EmailSuppression

    # Not suppressed yet
    assert (
        campaign_suppression_service.is_email_suppressed(db, test_org.id, "test@example.com")
        is False
    )

    # Add suppression
    suppression = EmailSuppression(
        id=uuid4(),
        organization_id=test_org.id,
        email="test@example.com",
        reason="bounced",
    )
    db.add(suppression)
    db.flush()

    # Now suppressed
    assert (
        campaign_suppression_service.is_email_suppressed(db, test_org.id, "test@example.com")
        is True
    )


def test_add_to_suppression(db, test_org, test_user):
    """Test adding email to suppression list."""

    result = campaign_suppression_service.add_to_suppression(
        db, test_org.id, "newsuppressed@example.com", "opt_out", test_user.id
    )

    assert result is not None
    assert result.email == "newsuppressed@example.com"
    assert result.reason == "opt_out"


def test_add_to_suppression_uses_one_atomic_precedence_upsert(
    db,
    test_org,
):
    """Concurrent webhook evidence must not race through SELECT then INSERT."""
    from sqlalchemy import event as sqlalchemy_event

    statements: list[str] = []

    def capture_sql(conn, cursor, statement, parameters, context, executemany):
        del conn, cursor, parameters, context, executemany
        statements.append(statement.lower())

    engine = db.get_bind()
    sqlalchemy_event.listen(engine, "before_cursor_execute", capture_sql)
    try:
        suppression = campaign_suppression_service.add_to_suppression(
            db,
            test_org.id,
            "atomic-suppression@example.com",
            "complaint",
            "provider_webhook",
            uuid4(),
        )
    finally:
        sqlalchemy_event.remove(engine, "before_cursor_execute", capture_sql)

    assert suppression.reason == "complaint"
    writes = [statement for statement in statements if "email_suppressions" in statement]
    assert any(
        "insert into email_suppressions" in statement
        and "on conflict" in statement
        and "do update" in statement
        for statement in writes
    )
    assert not any(statement.lstrip().startswith("select") for statement in writes)


def test_concurrent_suppression_upserts_preserve_the_strongest_evidence(db_engine):
    """Two webhook workers must converge on one non-regressing row."""
    from threading import Barrier, Thread

    from app.db.models import EmailSuppression, Organization
    from app.db.session import SessionLocal

    organization_id = uuid4()
    setup = SessionLocal(bind=db_engine)
    try:
        setup.add(
            Organization(
                id=organization_id,
                name="Concurrent Suppression",
                slug=f"concurrent-suppression-{uuid4().hex[:8]}",
            )
        )
        setup.commit()
    finally:
        setup.close()

    ready = Barrier(2)
    errors: list[BaseException] = []

    def upsert(reason: str, source_type: str) -> None:
        session = SessionLocal(bind=db_engine)
        try:
            ready.wait(timeout=5)
            campaign_suppression_service.add_to_suppression(
                session,
                organization_id,
                "race@example.com",
                reason,
                source_type,
                uuid4(),
            )
            session.commit()
        except BaseException as exc:  # pragma: no cover - asserted below
            errors.append(exc)
            session.rollback()
        finally:
            session.close()

    workers = [
        Thread(target=upsert, args=("opt_out", "unsubscribe")),
        Thread(target=upsert, args=("complaint", "provider_webhook")),
    ]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(timeout=10)

    verification = SessionLocal(bind=db_engine)
    try:
        rows = (
            verification.query(EmailSuppression)
            .filter(
                EmailSuppression.organization_id == organization_id,
                EmailSuppression.email == "race@example.com",
            )
            .all()
        )
        assert errors == []
        assert len(rows) == 1
        assert rows[0].reason == "complaint"
        assert rows[0].source_type == "provider_webhook"
    finally:
        verification.query(Organization).filter(Organization.id == organization_id).delete()
        verification.commit()
        verification.close()


def test_is_email_suppressed_can_ignore_opt_out(db, test_org):
    """Suppression checks should support ignoring opt-outs when explicitly configured."""
    from app.db.models import EmailSuppression

    db.add(
        EmailSuppression(
            id=uuid4(),
            organization_id=test_org.id,
            email="optedout@example.com",
            reason="opt_out",
        )
    )
    db.flush()

    assert campaign_suppression_service.is_email_suppressed(
        db, test_org.id, "optedout@example.com", ignore_opt_out=False
    )
    assert (
        campaign_suppression_service.is_email_suppressed(
            db, test_org.id, "optedout@example.com", ignore_opt_out=True
        )
        is False
    )


# =============================================================================
# Job Type Tests
# =============================================================================


def test_campaign_send_job_creation(db, test_org, test_user, test_campaign):
    """Enqueuing campaign send should create a job with correct type."""
    from app.db.enums import JobType
    from app.db.models import Job

    _configure_resend_provider(db, test_org.id)

    # Enqueue campaign
    message, run_id, scheduled_at = campaign_run_service.enqueue_campaign_send(
        db=db,
        org_id=test_org.id,
        campaign_id=test_campaign.id,
        user_id=test_user.id,
        send_now=True,
    )

    assert run_id is not None
    assert "queued" in message.lower()

    # Verify job was created with correct type
    job = (
        db.query(Job)
        .filter(
            Job.organization_id == test_org.id,
            Job.job_type == JobType.CAMPAIGN_SEND.value,
        )
        .first()
    )

    assert job is not None
    assert job.payload["campaign_id"] == str(test_campaign.id)
    assert job.payload["run_id"] == str(run_id)


def test_campaign_send_job_scheduled_run_at(db, test_org, test_user, test_campaign):
    """Scheduled campaigns should create a job with run_at set to scheduled_at."""
    from datetime import datetime, timedelta

    from app.db.enums import JobType
    from app.db.models import Job

    _configure_resend_provider(db, test_org.id)

    scheduled_at = datetime.now(UTC) + timedelta(hours=2)
    test_campaign.scheduled_at = scheduled_at
    db.flush()

    message, run_id, returned_scheduled = campaign_run_service.enqueue_campaign_send(
        db=db,
        org_id=test_org.id,
        campaign_id=test_campaign.id,
        user_id=test_user.id,
        send_now=False,
    )

    assert run_id is not None
    assert "scheduled" in message.lower()
    assert returned_scheduled == scheduled_at

    job = (
        db.query(Job)
        .filter(
            Job.organization_id == test_org.id,
            Job.job_type == JobType.CAMPAIGN_SEND.value,
        )
        .first()
    )

    assert job is not None
    assert job.payload["campaign_id"] == str(test_campaign.id)
    assert job.payload["run_id"] == str(run_id)
    assert job.run_at.replace(tzinfo=None) == scheduled_at.replace(tzinfo=None)


def test_campaign_send_requires_scheduled_at_when_send_now_false(
    db, test_org, test_user, test_campaign
):
    """send_now=False should require campaign.scheduled_at."""

    _configure_resend_provider(db, test_org.id)

    with pytest.raises(ValueError, match="scheduled_at"):
        campaign_run_service.enqueue_campaign_send(
            db=db,
            org_id=test_org.id,
            campaign_id=test_campaign.id,
            user_id=test_user.id,
            send_now=False,
        )


def test_campaign_send_rejects_past_scheduled_at(db, test_org, test_user, test_campaign):
    """send_now=False should reject scheduled_at in the past."""

    _configure_resend_provider(db, test_org.id)

    past_time = datetime.now(UTC) - timedelta(minutes=5)
    test_campaign.scheduled_at = past_time
    db.commit()

    with pytest.raises(ValueError, match="scheduled_at must be in the future"):
        campaign_run_service.enqueue_campaign_send(
            db,
            org_id=test_org.id,
            campaign_id=test_campaign.id,
            user_id=test_user.id,
            send_now=False,
        )


# =============================================================================
# Campaign Execution Tests
# =============================================================================


def test_execute_campaign_run_with_no_recipients(db, test_org, test_user, test_template):
    """Executing campaign with no matching recipients should complete without errors."""
    from uuid import uuid4

    from app.db.models import CampaignRun
    from app.schemas.campaign import CampaignCreate
    from app.services import campaign_service

    # Create campaign with filter that matches nothing
    create_data = CampaignCreate(
        name="Empty Campaign",
        email_template_id=test_template.id,
        recipient_type="case",
        filter_criteria={"stage_ids": [str(uuid4())]},  # Non-existent stage
    )

    campaign = campaign_service.create_campaign(db, test_org.id, test_user.id, create_data)

    # Create a run
    run = CampaignRun(
        id=uuid4(),
        organization_id=test_org.id,
        campaign_id=campaign.id,
        status="pending",
        total_count=0,
        sent_count=0,
        failed_count=0,
        skipped_count=0,
    )
    db.add(run)
    db.flush()

    # Execute
    result = campaign_execution_service.execute_campaign_run(
        db=db,
        org_id=test_org.id,
        campaign_id=campaign.id,
        run_id=run.id,
    )

    assert result["sent_count"] == 0
    assert result["failed_count"] == 0
    assert result["total_count"] == 0


def test_execute_campaign_run_skips_opt_out_by_default(
    db, test_org, test_user, test_template, default_stage
):
    """Opt-outs should be excluded from campaign sends by default."""
    from app.db.models import Campaign, CampaignRecipient, CampaignRun, EmailSuppression, Surrogate

    email = normalize_email("optout-default@example.com")
    case = Surrogate(
        id=uuid4(),
        organization_id=test_org.id,
        stage_id=default_stage.id,
        full_name="Opt Out Default",
        status_label=default_stage.label,
        email=email,
        email_hash=hash_email(email),
        source="manual",
        surrogate_number=f"S{uuid4().int % 90000 + 10000:05d}",
        owner_type="user",
        owner_id=test_user.id,
    )
    db.add(case)
    db.flush()

    db.add(
        EmailSuppression(
            id=uuid4(),
            organization_id=test_org.id,
            email=email,
            reason="opt_out",
        )
    )
    db.flush()

    campaign = Campaign(
        id=uuid4(),
        organization_id=test_org.id,
        name="Opt-out Default Campaign",
        email_template_id=test_template.id,
        recipient_type="case",
        filter_criteria={"stage_ids": [str(default_stage.id)]},
        status="draft",
        created_by_user_id=test_user.id,
    )
    db.add(campaign)
    db.flush()

    run = CampaignRun(
        id=uuid4(),
        organization_id=test_org.id,
        campaign_id=campaign.id,
        status="pending",
        total_count=0,
        sent_count=0,
        failed_count=0,
        skipped_count=0,
    )
    db.add(run)
    db.flush()

    campaign_execution_service.execute_campaign_run(
        db=db,
        org_id=test_org.id,
        campaign_id=campaign.id,
        run_id=run.id,
    )

    recipient = db.query(CampaignRecipient).filter(CampaignRecipient.run_id == run.id).first()
    assert recipient is not None
    assert recipient.status == "skipped"
    assert recipient.skip_reason == "suppressed"
    assert recipient.external_message_id is None


def test_execute_campaign_run_can_include_opt_out_when_configured(
    db, test_org, test_user, test_template, default_stage
):
    """Campaigns can optionally include opt-outs (still excluding bounces/complaints)."""
    from app.db.enums import EmailStatus
    from app.db.models import (
        Campaign,
        CampaignRecipient,
        CampaignRun,
        EmailLog,
        EmailSuppression,
        Surrogate,
    )

    _configure_resend_provider(db, test_org.id)
    email = normalize_email("optout-include@example.com")
    case = Surrogate(
        id=uuid4(),
        organization_id=test_org.id,
        stage_id=default_stage.id,
        full_name="Opt Out Included",
        status_label=default_stage.label,
        email=email,
        email_hash=hash_email(email),
        source="manual",
        surrogate_number=f"S{uuid4().int % 90000 + 10000:05d}",
        owner_type="user",
        owner_id=test_user.id,
    )
    db.add(case)
    db.flush()

    db.add(
        EmailSuppression(
            id=uuid4(),
            organization_id=test_org.id,
            email=email,
            reason="opt_out",
        )
    )
    db.flush()

    campaign = Campaign(
        id=uuid4(),
        organization_id=test_org.id,
        name="Opt-out Included Campaign",
        email_template_id=test_template.id,
        recipient_type="case",
        filter_criteria={"stage_ids": [str(default_stage.id)]},
        status="draft",
        created_by_user_id=test_user.id,
        include_unsubscribed=True,
    )
    db.add(campaign)
    db.flush()

    run = CampaignRun(
        id=uuid4(),
        organization_id=test_org.id,
        campaign_id=campaign.id,
        status="pending",
        total_count=0,
        sent_count=0,
        failed_count=0,
        skipped_count=0,
    )
    db.add(run)
    db.flush()

    campaign_execution_service.execute_campaign_run(
        db=db,
        org_id=test_org.id,
        campaign_id=campaign.id,
        run_id=run.id,
    )

    recipient = db.query(CampaignRecipient).filter(CampaignRecipient.run_id == run.id).first()
    assert recipient is not None
    assert recipient.status == "pending"
    assert recipient.email_log_id
    assert recipient.external_message_id is None

    email_log = db.query(EmailLog).filter(EmailLog.id == recipient.email_log_id).first()
    assert email_log is not None
    assert email_log.status == EmailStatus.PENDING.value


def test_campaign_run_skips_existing_recipient(
    db, test_org, test_user, test_template, default_stage
):
    """Runs should be idempotent when a recipient already exists."""
    from app.db.models import CampaignRecipient, CampaignRun, Surrogate
    from app.schemas.campaign import CampaignCreate
    from app.services import campaign_service

    normalized_email = normalize_email("idempotent@example.com")
    case = Surrogate(
        id=uuid4(),
        organization_id=test_org.id,
        stage_id=default_stage.id,
        full_name="Case One",
        status_label=default_stage.label,
        email=normalized_email,
        email_hash=hash_email(normalized_email),
        source="manual",
        surrogate_number=f"S{uuid4().int % 90000 + 10000:05d}",
        owner_type="user",
        owner_id=test_user.id,
    )
    db.add(case)
    db.flush()

    create_data = CampaignCreate(
        name="Idempotent Campaign",
        email_template_id=test_template.id,
        recipient_type="case",
        filter_criteria={"stage_ids": [str(default_stage.id)]},
    )
    campaign = campaign_service.create_campaign(db, test_org.id, test_user.id, create_data)

    run = CampaignRun(
        id=uuid4(),
        organization_id=test_org.id,
        campaign_id=campaign.id,
        status="pending",
        total_count=0,
        sent_count=0,
        failed_count=0,
        skipped_count=0,
    )
    db.add(run)
    db.flush()

    existing = CampaignRecipient(
        run_id=run.id,
        entity_type="case",
        entity_id=case.id,
        recipient_email=case.email,
        recipient_name=case.full_name,
        status="sent",
    )
    db.add(existing)
    db.flush()

    result = campaign_execution_service.execute_campaign_run(
        db=db,
        org_id=test_org.id,
        campaign_id=campaign.id,
        run_id=run.id,
    )

    assert result["total_count"] == 1


@pytest.mark.parametrize("status", ["pending", "failed"])
def test_campaign_run_skips_existing_recipient_on_retry(
    db, test_org, test_user, test_template, default_stage, monkeypatch, status
):
    """Retry should not requeue pending/failed recipients without explicit retry action."""
    from app.db.models import CampaignRecipient, CampaignRun, Surrogate
    from app.schemas.campaign import CampaignCreate
    from app.services import campaign_service, email_service

    normalized_email = normalize_email(f"{status}-retry@example.com")
    case = Surrogate(
        id=uuid4(),
        organization_id=test_org.id,
        stage_id=default_stage.id,
        full_name="Case Retry",
        status_label=default_stage.label,
        email=normalized_email,
        email_hash=hash_email(normalized_email),
        source="manual",
        surrogate_number=f"S{uuid4().int % 90000 + 10000:05d}",
        owner_type="user",
        owner_id=test_user.id,
    )
    db.add(case)
    db.flush()

    create_data = CampaignCreate(
        name="Retry Campaign",
        email_template_id=test_template.id,
        recipient_type="case",
        filter_criteria={"stage_ids": [str(default_stage.id)]},
    )
    campaign = campaign_service.create_campaign(db, test_org.id, test_user.id, create_data)

    run = CampaignRun(
        id=uuid4(),
        organization_id=test_org.id,
        campaign_id=campaign.id,
        status="pending",
        total_count=0,
        sent_count=0,
        failed_count=0,
        skipped_count=0,
    )
    db.add(run)
    db.flush()

    existing = CampaignRecipient(
        run_id=run.id,
        entity_type="case",
        entity_id=case.id,
        recipient_email=case.email,
        recipient_name=case.full_name,
        status=status,
    )
    db.add(existing)
    db.flush()

    def should_not_send(*args, **kwargs):
        raise AssertionError("send_email should not be called for existing recipients")

    monkeypatch.setattr(email_service, "send_email", should_not_send)

    result = campaign_execution_service.execute_campaign_run(
        db=db,
        org_id=test_org.id,
        campaign_id=campaign.id,
        run_id=run.id,
    )

    assert result["total_count"] == 1


def test_campaign_response_uses_display_name(db, test_org, test_user, test_template):
    """Campaign response should use User.display_name (no User.full_name field)."""
    from app.db.models import Campaign
    from app.routers.campaigns import _campaign_to_response

    campaign = Campaign(
        id=uuid4(),
        organization_id=test_org.id,
        name="Display Name Campaign",
        description="Test campaign response serialization",
        email_template_id=test_template.id,
        recipient_type="case",
        filter_criteria={"stage_id": str(uuid4())},
        status="draft",
        created_by_user_id=test_user.id,
    )
    db.add(campaign)
    db.flush()

    response = _campaign_to_response(db, campaign)
    assert response.created_by_name == test_user.display_name


@pytest.mark.asyncio
async def test_preview_filters_invalid_stage_ids_returns_422(authed_client):
    response = await authed_client.post(
        "/campaigns/preview-filters",
        json={
            "recipient_type": "case",
            "filter_criteria": {"stage_ids": ["not-a-uuid"]},
        },
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_retry_failed_campaign_run_enqueues_job(
    authed_client, db, test_org, test_user, test_template, default_stage
):
    """Explicit retry should enqueue a job for failed recipients only."""
    from app.db.enums import JobStatus, JobType
    from app.db.models import CampaignRecipient, CampaignRun, Job, Surrogate
    from app.schemas.campaign import CampaignCreate
    from app.services import campaign_service

    normalized_email = normalize_email("failed-retry@example.com")
    case = Surrogate(
        id=uuid4(),
        organization_id=test_org.id,
        stage_id=default_stage.id,
        full_name="Failed Retry",
        status_label=default_stage.label,
        email=normalized_email,
        email_hash=hash_email(normalized_email),
        source="manual",
        surrogate_number=f"S{uuid4().int % 90000 + 10000:05d}",
        owner_type="user",
        owner_id=test_user.id,
    )
    db.add(case)
    db.flush()

    campaign = campaign_service.create_campaign(
        db,
        test_org.id,
        test_user.id,
        CampaignCreate(
            name="Retry Campaign",
            email_template_id=test_template.id,
            recipient_type="case",
            filter_criteria={"stage_ids": [str(default_stage.id)]},
        ),
    )

    run = CampaignRun(
        id=uuid4(),
        organization_id=test_org.id,
        campaign_id=campaign.id,
        status="failed",
        total_count=1,
        sent_count=0,
        failed_count=1,
        skipped_count=0,
    )
    db.add(run)
    db.flush()

    recipient = CampaignRecipient(
        run_id=run.id,
        entity_type="case",
        entity_id=case.id,
        recipient_email=case.email,
        recipient_name=case.full_name,
        status="failed",
        error="Simulated failure",
    )
    db.add(recipient)
    db.commit()

    response = await authed_client.post(f"/campaigns/{campaign.id}/runs/{run.id}/retry-failed")

    assert response.status_code == 202
    data = response.json()
    assert data["run_id"] == str(run.id)

    job = (
        db.query(Job)
        .filter(
            Job.organization_id == test_org.id,
            Job.job_type == JobType.CAMPAIGN_SEND.value,
            Job.status == JobStatus.PENDING.value,
        )
        .order_by(Job.created_at.desc())
        .first()
    )
    assert job is not None
    assert job.payload.get("retry_failed_only") is True
    assert job.payload.get("run_id") == str(run.id)


@pytest.mark.asyncio
async def test_retry_failed_campaign_run_requires_failed_recipients(
    authed_client, db, test_org, test_user, test_template, default_stage
):
    from app.db.models import CampaignRun
    from app.schemas.campaign import CampaignCreate
    from app.services import campaign_service

    campaign = campaign_service.create_campaign(
        db,
        test_org.id,
        test_user.id,
        CampaignCreate(
            name="Retry Empty",
            email_template_id=test_template.id,
            recipient_type="case",
            filter_criteria={"stage_ids": [str(default_stage.id)]},
        ),
    )

    run = CampaignRun(
        id=uuid4(),
        organization_id=test_org.id,
        campaign_id=campaign.id,
        status="completed",
        total_count=0,
        sent_count=0,
        failed_count=0,
        skipped_count=0,
    )
    db.add(run)
    db.commit()

    response = await authed_client.post(f"/campaigns/{campaign.id}/runs/{run.id}/retry-failed")

    assert response.status_code == 400


def test_execute_campaign_run_streams_recipients(
    db, test_org, test_user, test_template, monkeypatch
):
    """Execute should stream recipients without calling .all()."""
    from types import SimpleNamespace
    from uuid import uuid4

    from app.db.models import CampaignRun, EmailLog
    from app.schemas.campaign import CampaignCreate
    from app.services import campaign_service, email_service

    class FakeQuery:
        def __init__(self, recipients):
            self._recipients = recipients
            self._ordered = False

        def count(self):
            assert not self._ordered, "recipient count should run before ordering"
            return len(self._recipients)

        def order_by(self, *args, **kwargs):
            self._ordered = not (len(args) == 1 and args[0] is None)
            return self

        def yield_per(self, *args, **kwargs):
            return self

        def execution_options(self, **kwargs):
            return self

        def options(self, *args, **kwargs):
            return self

        def all(self):
            raise AssertionError("execute_campaign_run should not call .all()")

        def __iter__(self):
            return iter(self._recipients)

    create_data = CampaignCreate(
        name="Streamed Campaign",
        email_template_id=test_template.id,
        recipient_type="case",
        filter_criteria={},
    )
    campaign = campaign_service.create_campaign(db, test_org.id, test_user.id, create_data)

    run = CampaignRun(
        id=uuid4(),
        organization_id=test_org.id,
        campaign_id=campaign.id,
        status="pending",
        total_count=0,
        sent_count=0,
        failed_count=0,
        skipped_count=0,
    )
    db.add(run)
    db.flush()

    recipient = SimpleNamespace(
        id=uuid4(),
        organization_id=test_org.id,
        email="stream@example.com",
        full_name="Stream Recipient",
        first_name="Stream",
        owner_type=None,
        owner_id=None,
        stage_id=None,
    )

    monkeypatch.setattr(
        campaign_audience,
        "build_recipient_query",
        lambda *args, **kwargs: FakeQuery([recipient]),
    )

    def fake_build_variables(*args, **kwargs):
        return {
            "first_name": "Stream",
            "full_name": "Stream Recipient",
            "email": "stream@example.com",
        }

    monkeypatch.setattr(email_service, "build_surrogate_template_variables", fake_build_variables)

    def fake_send_email(*args, **kwargs):
        email_log = EmailLog(
            organization_id=test_org.id,
            recipient_email=kwargs["recipient_email"],
            subject=kwargs["subject"],
            body=kwargs["body"],
            source_type=kwargs["source_type"],
            source_id=kwargs["source_id"],
            purpose=kwargs["purpose"],
        )
        db.add(email_log)
        db.flush()
        return email_log, None

    monkeypatch.setattr(email_service, "send_email", fake_send_email)

    result = campaign_execution_service.execute_campaign_run(
        db=db,
        org_id=test_org.id,
        campaign_id=campaign.id,
        run_id=run.id,
    )

    assert result["total_count"] == 1


def test_execute_campaign_run_uses_bulk_suppression(
    db, test_org, test_user, test_template, monkeypatch
):
    """Execute should not call per-recipient suppression checks."""
    from types import SimpleNamespace
    from uuid import uuid4

    from app.db.models import CampaignRun, EmailLog
    from app.schemas.campaign import CampaignCreate
    from app.services import campaign_service, email_service

    class FakeQuery:
        def __init__(self, recipients):
            self._recipients = recipients

        def count(self):
            return len(self._recipients)

        def order_by(self, *args, **kwargs):
            return self

        def yield_per(self, *args, **kwargs):
            return self

        def execution_options(self, **kwargs):
            return self

        def options(self, *args, **kwargs):
            return self

        def __iter__(self):
            return iter(self._recipients)

    create_data = CampaignCreate(
        name="Bulk Suppression Campaign",
        email_template_id=test_template.id,
        recipient_type="case",
        filter_criteria={},
    )
    campaign = campaign_service.create_campaign(db, test_org.id, test_user.id, create_data)

    run = CampaignRun(
        id=uuid4(),
        organization_id=test_org.id,
        campaign_id=campaign.id,
        status="pending",
        total_count=0,
        sent_count=0,
        failed_count=0,
        skipped_count=0,
    )
    db.add(run)
    db.flush()

    recipient = SimpleNamespace(
        id=uuid4(),
        organization_id=test_org.id,
        email="bulk@example.com",
        full_name="Bulk Recipient",
        first_name="Bulk",
        owner_type=None,
        owner_id=None,
        stage_id=None,
    )

    monkeypatch.setattr(
        campaign_audience,
        "build_recipient_query",
        lambda *args, **kwargs: FakeQuery([recipient]),
    )

    def fake_build_variables(*args, **kwargs):
        return {"first_name": "Bulk", "full_name": "Bulk Recipient", "email": "bulk@example.com"}

    monkeypatch.setattr(email_service, "build_surrogate_template_variables", fake_build_variables)

    def fake_send_email(*args, **kwargs):
        email_log = EmailLog(
            organization_id=test_org.id,
            recipient_email=kwargs["recipient_email"],
            subject=kwargs["subject"],
            body=kwargs["body"],
            source_type=kwargs["source_type"],
            source_id=kwargs["source_id"],
            purpose=kwargs["purpose"],
        )
        db.add(email_log)
        db.flush()
        return email_log, None

    monkeypatch.setattr(email_service, "send_email", fake_send_email)

    def fail_if_called(*args, **kwargs):
        raise AssertionError("Per-recipient suppression check should not be called")

    monkeypatch.setattr(campaign_suppression_service, "is_email_suppressed", fail_if_called)

    result = campaign_execution_service.execute_campaign_run(
        db=db,
        org_id=test_org.id,
        campaign_id=campaign.id,
        run_id=run.id,
    )

    assert result["total_count"] == 1
