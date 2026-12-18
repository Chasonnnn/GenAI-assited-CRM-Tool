from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]


def _read(rel_path: str) -> str:
    return (ROOT / rel_path).read_text()


def _slice_block(content: str, start_token: str, end_token: str) -> str:
    start_idx = content.find(start_token)
    assert start_idx != -1, f"Missing block start: {start_token}"
    end_idx = content.find(end_token, start_idx + len(start_token))
    assert end_idx != -1, f"Missing block end: {end_token}"
    return content[start_idx:end_idx]


def test_cloudrun_web_has_startup_and_liveness_probes() -> None:
    content = _read("infra/terraform/cloudrun.tf")
    web_block = _slice_block(
        content,
        'resource "google_cloud_run_v2_service" "web" {',
        'resource "google_cloud_run_v2_service_iam_member" "api_invoker" {',
    )

    assert "startup_probe" in web_block
    assert "liveness_probe" in web_block
    assert 'path = "/health"' in web_block
    assert "port = 3000" in web_block


def test_monitoring_webhook_channel_is_configured() -> None:
    content = _read("infra/terraform/monitoring.tf")
    assert 'resource "google_monitoring_notification_channel" "ops_webhook"' in content
    assert "webhook_tokenauth" in content
    assert re.search(r"url\s*=\s*local\.monitoring_webhook_url", content)
    assert re.search(r"token\s*=\s*var\.monitoring_webhook_token", content)
    assert "notification_channels = local.alert_notification_channels" in content


def test_alert_channel_locals_include_webhook() -> None:
    content = _read("infra/terraform/locals.tf")
    assert "alert_notification_channels" in content
    assert "monitoring_webhook_enabled" in content
    assert "/internal/alerts/gcp" in content
    assert "?auth_token=" not in content


def test_google_provider_uses_project_for_quota_billing() -> None:
    content = _read("infra/terraform/providers.tf")
    assert 'provider "google"' in content
    assert 'provider "google-beta"' in content
    assert "user_project_override = true" in content
    assert "billing_project       = var.project_id" in content


def test_api_and_worker_mount_cloudsql_socket() -> None:
    content = _read("infra/terraform/cloudrun.tf")
    assert 'resource "google_cloud_run_v2_service" "api"' in content
    assert 'resource "google_cloud_run_v2_service" "worker"' in content
    assert 'mount_path = "/cloudsql"' in content
    assert "cloud_sql_instance {" in content
    assert "run.googleapis.com/cloudsql-instances" not in content


def test_worker_memory_default_matches_production_footprint() -> None:
    content = _read("infra/terraform/variables.tf")
    worker_cpu_block = _slice_block(
        content,
        'variable "worker_cpu" {',
        'variable "worker_memory" {',
    )
    worker_memory_block = _slice_block(
        content,
        'variable "worker_memory" {',
        'variable "worker_cpu_idle" {',
    )
    assert 'default     = "1000m"' in worker_cpu_block
    assert 'default     = "512Mi"' in worker_memory_block


def test_api_and_worker_use_distinct_error_reporting_service_names() -> None:
    locals_content = _read("infra/terraform/locals.tf")
    api_env_block = _slice_block(
        locals_content,
        "api_env = merge(local.common_env, {",
        "worker_env = merge(local.common_env, {",
    )
    worker_env_block = _slice_block(
        locals_content,
        "worker_env = merge(local.common_env, {",
        "common_secret_keys = [",
    )
    worker_content = _read("apps/api/app/worker.py")

    assert re.search(r"GCP_SERVICE_NAME\s*=\s*var\.api_service_name", api_env_block)
    assert re.search(r"GCP_SERVICE_NAME\s*=\s*var\.worker_job_name", worker_env_block)
    assert "setup_gcp_monitoring(settings.GCP_SERVICE_NAME)" in worker_content


def test_database_pool_and_scaling_defaults_leave_rollout_headroom() -> None:
    from app.core.config import Settings

    build = yaml.safe_load(_read("cloudbuild/api.yaml"))["substitutions"]
    variables = _read("infra/terraform/variables.tf")
    dockerfile = _read("apps/api/Dockerfile")
    command = json.loads(re.search(r"^CMD (.+)$", dockerfile, re.MULTILINE).group(1))
    # uvicorn runs one process unless --workers says otherwise.
    processes = int(command[command.index("--workers") + 1]) if "--workers" in command else 1
    config = Settings(
        _env_file=None, ENV="test", DATABASE_URL="postgresql+psycopg://localhost/test"
    )

    for variable, substitution in (
        ("api_max_instances", "_API_MAX_INSTANCES"),
        ("worker_max_instances", "_WORKER_MAX_INSTANCES"),
        ("db_pool_size", "_DB_POOL_SIZE"),
        ("api_db_pool_size", "_API_DB_POOL_SIZE"),
        ("db_max_overflow", "_DB_MAX_OVERFLOW"),
    ):
        block = variables.split(f'variable "{variable}" {{', 1)[1].split('variable "', 1)[0]
        default = int(re.search(r"default\s*=\s*(\d+)", block).group(1))
        assert default == int(build[substitution])
        assert f"tostring(var.{variable})" in _read("infra/terraform/cloudbuild.tf")

    # The worker and jobs use the application default; the API gets its own pool.
    assert config.DB_POOL_SIZE == int(build["_DB_POOL_SIZE"])
    assert config.DB_MAX_OVERFLOW == int(build["_DB_MAX_OVERFLOW"])
    assert "DB_POOL_SIZE=$_API_DB_POOL_SIZE" in _read("cloudbuild/api.yaml")
    assert re.search(
        r"DB_POOL_SIZE\s*=\s*tostring\(var\.api_db_pool_size\)", _read("infra/terraform/locals.tf")
    )
    api_per_process = int(build["_API_DB_POOL_SIZE"]) + config.DB_MAX_OVERFLOW
    worker_per_process = config.DB_POOL_SIZE + config.DB_MAX_OVERFLOW
    # Each process adds one metrics connection.
    api_connections = int(build["_API_MAX_INSTANCES"]) * processes * (api_per_process + 1)
    worker_connections = int(build["_WORKER_MAX_INSTANCES"]) * worker_per_process
    # An API instance keeps at least the request capacity of the former two
    # processes with two connections each.
    assert processes * api_per_process >= 4
    # Two revisions may overlap. Reserve connections for jobs and administration
    # under the documented 50-connection default of db-g1-small.
    assert 2 * (api_connections + worker_connections) + 10 <= 50
    api = _slice_block(
        _read("infra/terraform/cloudrun.tf"),
        'resource "google_cloud_run_v2_service" "api" {',
        'resource "google_cloud_run_v2_service" "web" {',
    )
    assert "max_instance_count = var.api_max_instances" in api


def test_unsubscribe_request_urls_are_excluded_from_cloud_log_storage() -> None:
    content = _read("infra/terraform/logging.tf")

    assert 'resource "google_logging_project_exclusion" "unsubscribe_request_urls"' in content
    assert 'log_id("run.googleapis.com/requests")' in content
    assert 'httpRequest.requestUrl =~ "/email/unsubscribe/"' in content


def test_cloudrun_ignores_gcloud_client_metadata() -> None:
    for rel_path in (
        "infra/terraform/cloudrun.tf",
        "infra/terraform/clamav.tf",
        "infra/terraform/billing-weekly.tf",
    ):
        content = _read(rel_path)
        assert "client," in content
        assert "client_version," in content


def test_billing_budget_uses_email_specific_channels_or_default_recipients() -> None:
    content = _read("infra/terraform/budget.tf")
    vars_content = _read("infra/terraform/variables.tf")
    assert "billing_budget_notification_channel_ids" in vars_content
    assert 'dynamic "all_updates_rule"' in content
    assert "length(var.billing_budget_notification_channel_ids) > 0 ? [1] : []" in content
    assert (
        "monitoring_notification_channels = var.billing_budget_notification_channel_ids" in content
    )
    assert "disable_default_iam_recipients   = true" in content
    assert 'projects = ["projects/${data.google_project.current.number}"]' in content


def test_ticketing_logging_metrics_and_alerts_are_configured() -> None:
    content = _read("infra/terraform/monitoring.tf")
    assert 'resource "google_logging_metric" "ticketing_outbound_failures"' in content
    assert 'resource "google_logging_metric" "mailbox_ingestion_failures"' in content
    assert "type=ticket_outbound_send" in content
    assert "final=true" in content
    assert (
        'resource.type=\\"cloud_run_revision\\" metric.type=\\"logging.googleapis.com/user/'
        in content
    )
    assert (
        "type=(mailbox_backfill|mailbox_history_sync|mailbox_watch_refresh|email_occurrence_fetch_raw|email_occurrence_parse|email_occurrence_stitch|ticket_apply_linking)"
        in content
    )
    assert 'resource "google_monitoring_alert_policy" "ticketing_outbound_failures"' in content
    assert 'resource "google_monitoring_alert_policy" "mailbox_ingestion_failures"' in content


def test_runtime_delivery_and_oom_logging_metrics_and_alerts_are_configured() -> None:
    content = _read("infra/terraform/monitoring.tf")

    assert 'resource "google_logging_metric" "websocket_publish_failures"' in content
    assert 'jsonPayload.event=\\"ws_event_publish_failed\\"' in content
    assert 'resource "google_monitoring_alert_policy" "websocket_publish_failures"' in content
    assert 'resource "google_logging_metric" "api_memory_limit_exceeded"' in content
    assert 'textPayload:\\"Memory limit of\\"' in content
    assert 'resource "google_monitoring_alert_policy" "api_memory_limit_exceeded"' in content


def test_websocket_disconnect_and_frontend_error_alerts_are_rate_based_and_privacy_safe() -> None:
    content = _read("infra/terraform/monitoring.tf")

    websocket_metric = _slice_block(
        content,
        'resource "google_logging_metric" "websocket_client_disconnects" {',
        'resource "google_logging_metric" "frontend_client_errors" {',
    )
    frontend_metric = _slice_block(
        content,
        'resource "google_logging_metric" "frontend_client_errors" {',
        'resource "google_logging_metric" "api_memory_limit_exceeded" {',
    )
    websocket_alert = _slice_block(
        content,
        'resource "google_monitoring_alert_policy" "websocket_client_disconnects" {',
        'resource "google_monitoring_alert_policy" "frontend_client_errors" {',
    )
    frontend_alert = _slice_block(
        content,
        'resource "google_monitoring_alert_policy" "frontend_client_errors" {',
        'resource "google_monitoring_alert_policy" "api_memory_limit_exceeded" {',
    )

    assert r"resource.labels.service_name=\"${var.api_service_name}\"" in websocket_metric
    assert r"jsonPayload.event=\"websocket_client_disconnect\"" in websocket_metric
    assert r"textPayload:\"connection handler failed\"" in websocket_metric
    assert r"textPayload:\"ConnectionClosedError\"" in websocket_metric

    assert r"resource.labels.service_name=\"${var.web_service_name}\"" in frontend_metric
    assert r"jsonPayload.event=\"frontend_client_error\"" in frontend_metric
    for sensitive_label in ("user_id", "org_id", "url", "message", "stack", "digest"):
        assert sensitive_label not in frontend_metric

    assert "threshold_value = 10" in websocket_alert
    assert 'alignment_period   = "300s"' in websocket_alert
    assert "threshold_value = 5" in frontend_alert
    assert 'alignment_period   = "300s"' in frontend_alert
