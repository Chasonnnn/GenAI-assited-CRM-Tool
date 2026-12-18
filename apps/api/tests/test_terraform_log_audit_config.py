"""Terraform settings from the December 2026 production log audit.

These tests read the Terraform files as text, as the other Terraform tests do.
The Cloud Armor test also loads the live route tables of apps/api and apps/web
and proves that no real route matches a scanner deny pattern.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
TERRAFORM = ROOT / "infra" / "terraform"
WEB_APP = ROOT / "apps" / "web" / "app"
WEB_PUBLIC = ROOT / "apps" / "web" / "public"


def _read(name: str) -> str:
    return (TERRAFORM / name).read_text()


def _block(content: str, start: str) -> str:
    """Return one top-level HCL block that starts with `start`."""
    index = content.find(start)
    assert index != -1, f"Missing block: {start}"
    depth = 0
    for offset, char in enumerate(content[index:]):
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return content[index : index + offset + 1]
    raise AssertionError(f"Unclosed block: {start}")


def _variable_default(name: str) -> str:
    block = _block(_read("variables.tf"), f'variable "{name}" {{')
    match = re.search(r"^\s*default\s*=\s*(.+)$", block, re.MULTILINE)
    assert match, f"variable {name} has no default"
    return match.group(1).strip()


def _ignore_changes(block: str) -> str:
    match = re.search(r"ignore_changes\s*=\s*\[(.*?)\n\s*\]", block, re.DOTALL)
    assert match, "missing lifecycle.ignore_changes"
    return match.group(1)


def _api_service() -> str:
    return _block(_read("cloudrun.tf"), 'resource "google_cloud_run_v2_service" "api" {')


# I1: CPU for crm-api ---------------------------------------------------------


def test_api_cpu_is_always_allocated_with_startup_boost() -> None:
    api = _api_service()

    assert "cpu_idle          = var.private_tracing_enabled ? false : var.api_cpu_idle" in api
    assert "startup_cpu_boost = var.api_startup_cpu_boost" in api
    assert _variable_default("api_cpu_idle") == "false"
    assert _variable_default("api_startup_cpu_boost") == "true"


def test_worker_and_web_cpu_settings_are_unchanged() -> None:
    cloudrun = _read("cloudrun.tf")
    web = _block(cloudrun, 'resource "google_cloud_run_v2_service" "web" {')
    worker = _block(cloudrun, 'resource "google_cloud_run_v2_service" "worker" {')

    assert "cpu_idle = var.run_cpu_idle" in web
    assert "startup_cpu_boost" not in web
    assert "cpu_idle = var.worker_cpu_idle" in worker
    assert _variable_default("worker_cpu_idle") == "false"


def test_release_deploys_do_not_override_api_cpu_settings() -> None:
    build = (ROOT / "cloudbuild" / "api.yaml").read_text()

    for flag in ("--cpu-throttling", "--no-cpu-throttling", "--cpu-boost", "--no-cpu-boost"):
        assert flag not in build
    ignored = _ignore_changes(_api_service())
    assert "template[0].containers[0].image," in ignored
    assert "resources" not in ignored
    assert "timeout" not in ignored


# I2: Cloud SQL maintenance ---------------------------------------------------


def test_cloud_sql_has_low_traffic_maintenance_window_on_stable_track() -> None:
    instance = _block(_read("cloudsql.tf"), 'resource "google_sql_database_instance" "crm" {')

    assert "maintenance_window {" in instance
    assert "day          = var.database_maintenance_day" in instance
    assert "hour         = var.database_maintenance_hour" in instance
    assert "update_track = var.database_maintenance_update_track" in instance
    # Sunday 08:00 UTC: 03:00 Eastern / 00:00 Pacific in winter.
    assert _variable_default("database_maintenance_day") == "7"
    assert _variable_default("database_maintenance_hour") == "8"
    assert _variable_default("database_maintenance_update_track") == '"stable"'


# I3: log retention -----------------------------------------------------------


def test_default_log_bucket_retention_keeps_ninety_days_and_documents_deletion() -> None:
    bucket = _block(
        _read("logging.tf"),
        'resource "google_logging_project_bucket_config" "default_retention" {',
    )

    assert 'bucket_id      = "_Default"' in bucket
    assert "retention_days = var.logging_retention_days" in bucket
    # A lower value deletes entries; the number is the owner's decision.
    assert _variable_default("logging_retention_days") == "90"
    example = _read("terraform.tfvars.example")
    assert re.search(r"^logging_retention_days = 90$", example, re.MULTILINE)
    readme = _read("README.md")
    for text in (readme, example):
        assert "data-access audit logs" in text
        assert "7-day grace period" in text


# I4: alerts ------------------------------------------------------------------


def test_api_liveness_probe_shutdown_alert_is_configured() -> None:
    monitoring = _read("monitoring.tf")
    metric = _block(monitoring, 'resource "google_logging_metric" "api_liveness_probe_shutdowns" {')
    policy = _block(
        monitoring, 'resource "google_monitoring_alert_policy" "api_liveness_probe_shutdowns" {'
    )

    assert r"resource.labels.service_name=\"${var.api_service_name}\"" in metric
    assert r"textPayload:\"LIVENESS HTTP probe failed\"" in metric
    assert r"textPayload:\"instance has been shut down\"" in metric
    assert "google_logging_metric.api_liveness_probe_shutdowns.name" in policy
    assert "threshold_value = 0" in policy
    assert "count = local.alerting_enabled ? 1 : 0" in policy


def test_cloud_sql_restart_alert_is_configured() -> None:
    monitoring = _read("monitoring.tf")
    metric = _block(monitoring, 'resource "google_logging_metric" "cloudsql_restarts" {')
    policy = _block(monitoring, 'resource "google_monitoring_alert_policy" "cloudsql_restarts" {')

    assert r"resource.type=\"cloudsql_database\"" in metric
    assert "google_sql_database_instance.crm.name" in metric
    assert r"textPayload:\"database system is ready to accept connections\"" in metric
    assert r"textPayload:\"terminating connection due to administrator command\"" in metric
    assert "cloudsql.instances.restart" in metric
    assert "cloudsql.instances.failover" in metric
    assert r"resource.type=\"cloudsql_database\" metric.type=" in policy
    assert "google_logging_metric.cloudsql_restarts.name" in policy
    assert "threshold_value = 0" in policy


def test_alert_policy_display_names_are_unique_in_terraform() -> None:
    names: list[str] = []
    for path in sorted(TERRAFORM.glob("*.tf")):
        content = path.read_text()
        for match in re.finditer(r'resource "google_monitoring_alert_policy" "[^"]+" \{', content):
            block = _block(content, match.group(0))
            display = re.search(r'^  display_name\s*=\s*"([^"]+)"', block, re.MULTILINE)
            assert display, match.group(0)
            names.append(display.group(1))
            assert "count" in block.split("\n", 2)[1], f"{match.group(0)} must be single-instance"

    duplicates = sorted({name for name in names if names.count(name) > 1})
    assert duplicates == []


# I5: Cloud Armor -------------------------------------------------------------

PROBE_PATHS = (
    "/xmlrpc.php",
    "/XMLRPC.PHP",
    "/phpinfo.php",
    "/index.php/admin",
    "/shell.php7",
    "/.env",
    "/.env.local",
    "/.env.production",
    "/.env_backup",
    "/api/.env",
    "/backend/.ENV",
    "/.git/config",
    "/.git/HEAD",
    "/.git",
    "/.aws/credentials",
    "/credentials.json",
    "/secrets.json",
    "/config/secrets.json",
    "/wp-admin/setup-config.php",
    "/wp-content/plugins/hello/readme.txt",
    "/wp-includes/wlwmanifest.xml",
    "/wp-login.php",
    "/wp-json/wp/v2/users",
    "/blog/wp-admin/",
    "/actuator/heapdump",
    "/actuator",
    "/actuator/env",
)

# Paths the edge must always pass, beyond the generated route lists.
REQUIRED_PASS_PATHS = (
    "/",
    "/api/surrogates",
    "/api/.well-known/openid-configuration",
    "/_next/static/chunks/app/page-0a1b2c3d4e5f.js",
    "/_next/static/css/app-layout.css",
    "/_next/image",
    "/_next/data/build-id/index.json",
    "/ws/notifications",
    "/webhooks/resend/platform",
    "/webhooks/zapier/7b0c7c3e-1d4f-4d07-9d4b-0c7b7f2b8a11",
    "/webhooks/meta",
    "/webhooks/twilio/7b0c7c3e-1d4f-4d07-9d4b-0c7b7f2b8a11/inbound",
    "/webhooks/google-gmail",
    "/book/acme-agency",
    "/book/self-service/7b0c7c3e/manage/tok_abc",
    "/intake/donor-application",
    "/embed/forms/intake-form",
    "/embed/forms.v1.js",
    "/robots.txt",
    "/favicon.ico",
    "/sitemap.xml",
    "/health",
    "/health/live",
    "/.well-known/jwks.json",
    "/.well-known/openid-configuration",
    "/.well-known/security.txt",
    "/environments",
    "/settings/integrations/meta",
    "/actuators-guide",
    "/wp",
    "/workflows/actuator-free",
)

PARAM_SAMPLES = (
    "7b0c7c3e-1d4f-4d07-9d4b-0c7b7f2b8a11",
    "sample-slug",
    "org/ai-studio/7b0c7c3e.png",
    "env",
    "git",
)


def _cloud_armor_patterns() -> list[re.Pattern[str]]:
    content = _read("cloud-armor.tf")
    raw = re.findall(r"request\.path\.lower\(\)\.matches\('([^']+)'\)", content)
    assert len(raw) == 5, raw
    for pattern in raw:
        # CEL string escapes differ from RE2 escapes; literal characters use classes.
        assert "\\" not in pattern
        assert pattern.startswith("^") and pattern.endswith("$")
    return [re.compile(pattern) for pattern in raw]


def _denied(path: str, patterns: list[re.Pattern[str]]) -> bool:
    lowered = path.lower()
    partial = any(pattern.search(lowered) for pattern in patterns)
    full = any(pattern.fullmatch(lowered) for pattern in patterns)
    # The patterns are anchored, so RE2 partial and full match semantics agree.
    assert partial == full, path
    return partial


def _api_route_templates() -> set[str]:
    from app.main import app

    templates: set[str] = set()
    for route in app.routes:
        candidates = (
            list(route.effective_route_contexts())
            if hasattr(route, "effective_route_contexts")
            else [route]
        )
        for candidate in candidates:
            path = getattr(candidate, "path", None) or getattr(
                getattr(candidate, "original_route", None), "path", None
            )
            if path:
                templates.add(path)
    return templates


def _web_route_templates() -> set[str]:
    templates: set[str] = set()
    for path in WEB_APP.rglob("*"):
        if not path.is_file():
            continue
        name = path.name
        segments = [
            part
            for part in path.relative_to(WEB_APP).parts[:-1]
            if not (part.startswith("(") and part.endswith(")"))
            and not part.startswith("@")
            and not part.startswith("_")
        ]
        prefix = "/" + "/".join(segments) if segments else ""
        if re.fullmatch(r"(page|route)\.(tsx|ts|jsx|js)", name):
            templates.add(prefix or "/")
        elif name == "robots.ts":
            templates.add(f"{prefix}/robots.txt")
        elif name == "favicon.ico":
            templates.add(f"{prefix}/favicon.ico")
    for path in WEB_PUBLIC.rglob("*"):
        if path.is_file():
            templates.add("/" + path.relative_to(WEB_PUBLIC).as_posix())
    return templates


def _concrete_paths(template: str) -> list[str]:
    placeholder = re.compile(r"\{[^}]+\}|\[\[?\.{0,3}[^\]]+\]?\]")
    if not placeholder.search(template):
        return [template]
    return [placeholder.sub(sample, template) for sample in PARAM_SAMPLES]


def test_cloud_armor_patterns_deny_audit_scanner_paths() -> None:
    patterns = _cloud_armor_patterns()

    allowed = [path for path in PROBE_PATHS if not _denied(path, patterns)]
    assert allowed == []


def test_cloud_armor_patterns_have_no_capture_groups() -> None:
    """Cloud Armor rejects a rule whose regular expression has a capture group."""
    patterns = _cloud_armor_patterns()
    assert [pattern.pattern for pattern in patterns if pattern.groups] == []


def test_no_application_route_matches_a_cloud_armor_deny_pattern() -> None:
    patterns = _cloud_armor_patterns()
    api_routes = _api_route_templates()
    web_routes = _web_route_templates()

    # Guard against an empty walk that would prove nothing.
    assert len(api_routes) > 500
    assert len(web_routes) > 100
    assert "/ws/notifications" in api_routes
    assert "/webhooks/resend/{webhook_id}" in api_routes
    assert "/book/[slug]" in web_routes
    assert "/embed/forms.v1.js" in web_routes

    candidates = set(REQUIRED_PASS_PATHS)
    for template in api_routes | web_routes:
        candidates.update(_concrete_paths(template))

    denied = sorted(path for path in candidates if _denied(path, patterns))
    assert denied == []


def test_cloud_armor_policy_is_attached_in_preview_with_rate_limit() -> None:
    armor = _read("cloud-armor.tf")
    lb = _read("loadbalancer.tf")
    policy = _block(armor, 'resource "google_compute_security_policy" "edge" {')

    assert re.search(r"count\s+= local\.cloud_armor_enabled \? 1 : 0", policy)
    # The deny rules and the throttle have separate preview switches: crm-web
    # server-side calls share its egress IPs as one throttle key.
    assert policy.count("preview     = var.cloud_armor_preview") == 2
    throttle = policy[policy.index("priority    = 2000") :]
    throttle = throttle[: throttle.index("rate_limit_options")]
    assert 'action      = "throttle"' in throttle
    assert "preview     = var.cloud_armor_rate_limit_preview" in throttle
    assert policy.count("preview     = var.cloud_armor_rate_limit_preview") == 1
    assert 'action      = "deny(404)"' in policy
    assert 'action      = "throttle"' in policy
    assert 'exceed_action  = "deny(429)"' in policy
    assert 'enforce_on_key = "IP"' in policy
    assert "count        = var.cloud_armor_rate_limit_requests_per_minute" in policy
    assert "priority    = 2147483647" in policy
    assert _variable_default("cloud_armor_enabled") == "true"
    assert _variable_default("cloud_armor_preview") == "true"
    assert _variable_default("cloud_armor_rate_limit_preview") == "true"
    assert int(_variable_default("cloud_armor_rate_limit_requests_per_minute")) >= 600
    for backend in ("web_backend", "api_backend"):
        block = _block(lb, f'resource "google_compute_backend_service" "{backend}" {{')
        assert (
            "security_policy       = local.cloud_armor_enabled ? "
            "google_compute_security_policy.edge[0].id : null"
        ) in block


def test_load_balancer_request_logs_stay_off_by_default_and_drop_unsubscribe_urls() -> None:
    lb = _read("loadbalancer.tf")
    logging = _read("logging.tf")

    assert _variable_default("lb_request_logging_enabled") == "false"
    for backend in ("web_backend", "api_backend"):
        block = _block(lb, f'resource "google_compute_backend_service" "{backend}" {{')
        # Off means no log_config block, the configuration before the audit, so
        # a plan with logging off shows no log_config change.
        assert 'dynamic "log_config" {' in block
        assert "for_each = var.lb_request_logging_enabled ? [1] : []" in block
        assert "enable      = true" in block
        assert "sample_rate = 1.0" in block
        assert "null" not in block.split('dynamic "log_config" {')[1].split("backend {")[0]
    exclusion = _block(
        logging,
        'resource "google_logging_project_exclusion" "unsubscribe_lb_request_urls" {',
    )
    assert 'resource.type="http_load_balancer"' in exclusion
    assert 'httpRequest.requestUrl =~ "/email/unsubscribe/"' in exclusion


# I6: API request timeout -----------------------------------------------------


def test_api_request_timeout_is_a_variable_kept_at_300_seconds() -> None:
    api = _api_service()

    assert 'timeout = "${var.api_request_timeout_seconds}s"' in api
    assert _variable_default("api_request_timeout_seconds") == "300"
    timeout = _block(_read("variables.tf"), 'variable "api_request_timeout_seconds" {')
    # The API closes each WebSocket before WEBSOCKET_MAX_CONNECTION_AGE_SECONDS
    # (default 270 s); the platform limit must stay above it.
    assert "var.api_request_timeout_seconds > 270" in timeout
    assert "WEBSOCKET_MAX_CONNECTION_AGE_SECONDS" in api


# I8: Cloud Build owns the migration entry point ------------------------------


def test_migrate_job_does_not_revert_cloud_build_entry_point() -> None:
    job = _block(_read("cloudrun.tf"), 'resource "google_cloud_run_v2_job" "migrate" {')
    build = yaml.safe_load((ROOT / "cloudbuild" / "api.yaml").read_text())
    scripts = "\n".join(step["args"][-1] for step in build["steps"] if step.get("args"))

    assert "--command python" in scripts
    assert '--args="-m,app.db.release_migration' in scripts
    assert 'command = ["python"]' in job
    assert 'args    = ["-m", "app.db.release_migration", "--allow-match-expansion=false"]' in job
    ignored = _ignore_changes(job)
    for field in ("image", "command", "args"):
        assert f"template[0].template[0].containers[0].{field}," in ignored


NEW_VARIABLES = (
    "api_cpu_idle",
    "api_startup_cpu_boost",
    "api_request_timeout_seconds",
    "database_maintenance_day",
    "database_maintenance_hour",
    "database_maintenance_update_track",
    "cloud_armor_enabled",
    "cloud_armor_preview",
    "cloud_armor_rate_limit_preview",
    "cloud_armor_rate_limit_requests_per_minute",
    "lb_request_logging_enabled",
    "api_db_pool_size",
)


@pytest.mark.parametrize("name", NEW_VARIABLES)
def test_new_variables_are_documented(name: str) -> None:
    assert name in _read("README.md")
    assert name in _read("terraform.tfvars.example")
