resource "google_monitoring_notification_channel" "ops_webhook" {
  count = local.monitoring_webhook_enabled ? 1 : 0

  display_name = "Ops internal alerts webhook"
  type         = "webhook_tokenauth"

  labels = {
    url   = local.monitoring_webhook_url
    token = var.monitoring_webhook_token
  }
}

resource "google_monitoring_alert_policy" "cloudsql_cpu_high" {
  count = local.alerting_enabled ? 1 : 0

  display_name          = "Cloud SQL CPU high"
  combiner              = "OR"
  notification_channels = local.alert_notification_channels

  conditions {
    display_name = "Cloud SQL CPU > 70% for 15m"
    condition_threshold {
      filter          = "resource.type=\"cloudsql_database\" metric.type=\"cloudsql.googleapis.com/database/cpu/utilization\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0.7
      duration        = "900s"
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_MEAN"
      }
    }
  }
}

resource "google_monitoring_alert_policy" "cloudsql_memory_high" {
  count = local.alerting_enabled ? 1 : 0

  display_name          = "Cloud SQL memory high"
  combiner              = "OR"
  notification_channels = local.alert_notification_channels

  conditions {
    display_name = "Cloud SQL memory > 80% for 15m"
    condition_threshold {
      filter          = "resource.type=\"cloudsql_database\" metric.type=\"cloudsql.googleapis.com/database/memory/utilization\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0.8
      duration        = "900s"
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_MEAN"
      }
    }
  }
}

resource "google_monitoring_alert_policy" "cloudsql_disk_high" {
  count = local.alerting_enabled ? 1 : 0

  display_name          = "Cloud SQL disk high"
  combiner              = "OR"
  notification_channels = local.alert_notification_channels

  conditions {
    display_name = "Cloud SQL disk > 80% for 15m"
    condition_threshold {
      filter          = "resource.type=\"cloudsql_database\" metric.type=\"cloudsql.googleapis.com/database/disk/utilization\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0.8
      duration        = "900s"
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_MEAN"
      }
    }
  }
}

resource "google_monitoring_alert_policy" "redis_memory_high" {
  count = local.alerting_enabled ? 1 : 0

  display_name          = "Redis memory high"
  combiner              = "OR"
  notification_channels = local.alert_notification_channels

  conditions {
    display_name = "Redis memory usage > 80% for 15m"
    condition_threshold {
      filter          = "resource.type=\"redis_instance\" metric.type=\"redis.googleapis.com/stats/memory/usage_ratio\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0.8
      duration        = "900s"
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_MEAN"
      }
    }
  }
}

resource "google_monitoring_alert_policy" "cloud_run_5xx" {
  count = local.alerting_enabled ? 1 : 0

  display_name          = "Cloud Run 5xx spike"
  combiner              = "OR"
  notification_channels = local.alert_notification_channels

  conditions {
    display_name = "Cloud Run 5xx > 5 in 5m"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" metric.type=\"run.googleapis.com/request_count\" metric.label.\"response_code_class\"=\"5xx\""
      comparison      = "COMPARISON_GT"
      threshold_value = 5
      duration        = "300s"
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
}

resource "google_logging_metric" "ticketing_outbound_failures" {
  name   = "ticketing_outbound_failures"
  filter = "resource.type=\"cloud_run_revision\" resource.labels.service_name=\"${var.worker_job_name}\" (textPayload=~\"type=ticket_outbound_send.*final=true\" OR jsonPayload.message=~\"type=ticket_outbound_send.*final=true\") severity>=ERROR"

  metric_descriptor {
    metric_kind  = "DELTA"
    value_type   = "INT64"
    unit         = "1"
    display_name = "Ticketing outbound send failures"
  }
}

resource "google_logging_metric" "mailbox_ingestion_failures" {
  name   = "mailbox_ingestion_failures"
  filter = "resource.type=\"cloud_run_revision\" resource.labels.service_name=\"${var.worker_job_name}\" (textPayload=~\"type=(mailbox_backfill|mailbox_history_sync|mailbox_watch_refresh|email_occurrence_fetch_raw|email_occurrence_parse|email_occurrence_stitch|ticket_apply_linking).*final=true\" OR jsonPayload.message=~\"type=(mailbox_backfill|mailbox_history_sync|mailbox_watch_refresh|email_occurrence_fetch_raw|email_occurrence_parse|email_occurrence_stitch|ticket_apply_linking).*final=true\") severity>=ERROR"

  metric_descriptor {
    metric_kind  = "DELTA"
    value_type   = "INT64"
    unit         = "1"
    display_name = "Mailbox ingestion failures"
  }
}

resource "google_logging_metric" "websocket_publish_failures" {
  name   = "websocket_publish_failures"
  filter = "resource.type=\"cloud_run_revision\" resource.labels.service_name=\"${var.api_service_name}\" jsonPayload.event=\"ws_event_publish_failed\""

  label_extractors = {
    event        = "EXTRACT(jsonPayload.event)"
    org_id       = "EXTRACT(jsonPayload.org_id)"
    user_id      = "EXTRACT(jsonPayload.user_id)"
    message_type = "EXTRACT(jsonPayload.message_type)"
  }

  metric_descriptor {
    metric_kind  = "DELTA"
    value_type   = "INT64"
    unit         = "1"
    display_name = "WebSocket backplane publish failures"

    labels {
      key        = "event"
      value_type = "STRING"
    }
    labels {
      key        = "org_id"
      value_type = "STRING"
    }
    labels {
      key        = "user_id"
      value_type = "STRING"
    }
    labels {
      key        = "message_type"
      value_type = "STRING"
    }
  }
}

resource "google_logging_metric" "websocket_client_disconnects" {
  name   = "websocket_client_disconnects"
  filter = "resource.type=\"cloud_run_revision\" resource.labels.service_name=\"${var.api_service_name}\" (jsonPayload.event=\"websocket_client_disconnect\" OR (textPayload:\"connection handler failed\" textPayload:\"ConnectionClosedError\"))"

  metric_descriptor {
    metric_kind  = "DELTA"
    value_type   = "INT64"
    unit         = "1"
    display_name = "Expected WebSocket client disconnects"
  }
}

resource "google_logging_metric" "frontend_client_errors" {
  name   = "frontend_client_errors"
  filter = "resource.type=\"cloud_run_revision\" resource.labels.service_name=\"${var.web_service_name}\" jsonPayload.event=\"frontend_client_error\""

  metric_descriptor {
    metric_kind  = "DELTA"
    value_type   = "INT64"
    unit         = "1"
    display_name = "Frontend client errors"
  }
}

resource "google_logging_metric" "api_memory_limit_exceeded" {
  name   = "api_memory_limit_exceeded"
  filter = "resource.type=\"cloud_run_revision\" resource.labels.service_name=\"${var.api_service_name}\" textPayload:\"Memory limit of\" textPayload:\"exceeded with\""

  metric_descriptor {
    metric_kind  = "DELTA"
    value_type   = "INT64"
    unit         = "1"
    display_name = "API Cloud Run memory limit exceeded"
  }
}

# Cloud Run shuts an API instance down after consecutive liveness probe failures.
# In-flight requests on that instance fail with 503.
resource "google_logging_metric" "api_liveness_probe_shutdowns" {
  name   = "api_liveness_probe_shutdowns"
  filter = "resource.type=\"cloud_run_revision\" resource.labels.service_name=\"${var.api_service_name}\" textPayload:\"LIVENESS HTTP probe failed\" textPayload:\"instance has been shut down\""

  metric_descriptor {
    metric_kind  = "DELTA"
    value_type   = "INT64"
    unit         = "1"
    display_name = "API instances shut down by liveness probe"
  }
}

# A Cloud SQL restart (maintenance, failover or an operator restart) refuses
# connections for about a minute. PostgreSQL logs the startup line after every
# restart and the termination line for each open connection before it. The
# admin activity audit log records operator restarts and failovers.
resource "google_logging_metric" "cloudsql_restarts" {
  name   = "cloudsql_restarts"
  filter = "resource.type=\"cloudsql_database\" resource.labels.database_id=\"${var.project_id}:${google_sql_database_instance.crm.name}\" (textPayload:\"database system is ready to accept connections\" OR textPayload:\"terminating connection due to administrator command\" OR protoPayload.methodName=\"cloudsql.instances.restart\" OR protoPayload.methodName=\"cloudsql.instances.failover\")"

  metric_descriptor {
    metric_kind  = "DELTA"
    value_type   = "INT64"
    unit         = "1"
    display_name = "Cloud SQL restart or failover log lines"
  }
}

resource "google_monitoring_alert_policy" "ticketing_outbound_failures" {
  count = local.alerting_enabled ? 1 : 0

  display_name          = "Ticketing outbound dead-letter failures"
  combiner              = "OR"
  notification_channels = local.alert_notification_channels

  conditions {
    display_name = "Ticketing outbound dead-letter failures > 0 in 5m"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" metric.type=\"logging.googleapis.com/user/${google_logging_metric.ticketing_outbound_failures.name}\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "300s"
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
}

resource "google_monitoring_alert_policy" "mailbox_ingestion_failures" {
  count = local.alerting_enabled ? 1 : 0

  display_name          = "Mailbox ingestion dead-letter failures"
  combiner              = "OR"
  notification_channels = local.alert_notification_channels

  conditions {
    display_name = "Mailbox ingestion dead-letter failures > 0 in 5m"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" metric.type=\"logging.googleapis.com/user/${google_logging_metric.mailbox_ingestion_failures.name}\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "300s"
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
}

resource "google_monitoring_alert_policy" "websocket_publish_failures" {
  count = local.alerting_enabled ? 1 : 0

  display_name          = "WebSocket backplane publish failures"
  combiner              = "OR"
  notification_channels = local.alert_notification_channels

  conditions {
    display_name = "WebSocket backplane publish failures > 0 in 5m"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" metric.type=\"logging.googleapis.com/user/${google_logging_metric.websocket_publish_failures.name}\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "300s"
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
}

# Input: websocket_client_disconnect, which the API logs for abnormal closes only,
# plus websockets ConnectionClosedError tracebacks. The API closes each socket
# itself with code 4000 before WEBSOCKET_MAX_CONNECTION_AGE_SECONDS (270 s) and
# below the Cloud Run request timeout (api_request_timeout_seconds), so neither
# that close nor a platform cut at the timeout is counted. More than 10 abnormal closes in 5 minutes means
# clients are dropping, not one device going to sleep.
resource "google_monitoring_alert_policy" "websocket_client_disconnects" {
  count = local.alerting_enabled ? 1 : 0

  display_name          = "WebSocket client disconnect spike"
  combiner              = "OR"
  notification_channels = local.alert_notification_channels

  conditions {
    display_name = "Expected WebSocket client disconnects > 10 in 5m"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" metric.type=\"logging.googleapis.com/user/${google_logging_metric.websocket_client_disconnects.name}\""
      comparison      = "COMPARISON_GT"
      threshold_value = 10
      duration        = "0s"
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
}

resource "google_monitoring_alert_policy" "frontend_client_errors" {
  count = local.alerting_enabled ? 1 : 0

  display_name          = "Frontend client error spike"
  combiner              = "OR"
  notification_channels = local.alert_notification_channels

  conditions {
    display_name = "Frontend client errors > 5 in 5m"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" metric.type=\"logging.googleapis.com/user/${google_logging_metric.frontend_client_errors.name}\""
      comparison      = "COMPARISON_GT"
      threshold_value = 5
      duration        = "0s"
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
}

resource "google_monitoring_alert_policy" "api_memory_limit_exceeded" {
  count = local.alerting_enabled ? 1 : 0

  display_name          = "API Cloud Run memory limit exceeded"
  combiner              = "OR"
  notification_channels = local.alert_notification_channels

  conditions {
    display_name = "API memory limit exceeded > 0 in 5m"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" metric.type=\"logging.googleapis.com/user/${google_logging_metric.api_memory_limit_exceeded.name}\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "300s"
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
}

resource "google_monitoring_alert_policy" "api_liveness_probe_shutdowns" {
  count = local.alerting_enabled ? 1 : 0

  display_name          = "API instance shut down by liveness probe"
  combiner              = "OR"
  notification_channels = local.alert_notification_channels

  conditions {
    display_name = "API liveness probe shutdowns > 0 in 5m"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" metric.type=\"logging.googleapis.com/user/${google_logging_metric.api_liveness_probe_shutdowns.name}\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "0s"
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
}

resource "google_monitoring_alert_policy" "cloudsql_restarts" {
  count = local.alerting_enabled ? 1 : 0

  display_name          = "Cloud SQL restart or failover"
  combiner              = "OR"
  notification_channels = local.alert_notification_channels

  conditions {
    display_name = "Cloud SQL restart log lines > 0 in 5m"
    condition_threshold {
      filter          = "resource.type=\"cloudsql_database\" metric.type=\"logging.googleapis.com/user/${google_logging_metric.cloudsql_restarts.name}\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "0s"
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
}
