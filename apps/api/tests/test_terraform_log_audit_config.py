"""Terraform settings from the December 2026 production log audit.

These tests read the Terraform files as text, as the other Terraform tests do.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TERRAFORM = ROOT / "infra" / "terraform"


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


def test_default_log_bucket_retention_is_thirty_days() -> None:
    bucket = _block(
        _read("logging.tf"),
        'resource "google_logging_project_bucket_config" "default_retention" {',
    )

    assert 'bucket_id      = "_Default"' in bucket
    assert "retention_days = var.logging_retention_days" in bucket
    assert _variable_default("logging_retention_days") == "30"
    example = _read("terraform.tfvars.example")
    assert re.search(r"^logging_retention_days = 30$", example, re.MULTILINE)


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
