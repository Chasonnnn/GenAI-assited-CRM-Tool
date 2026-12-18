variable "project_id" {
  description = "GCP project ID."
  type        = string
}

variable "region" {
  description = "GCP region."
  type        = string
  default     = "us-central1"
}

variable "domain" {
  description = "Base domain (e.g. example.com)."
  type        = string
}

variable "ops_frontend_url" {
  description = "Ops console frontend URL (for platform admin redirects)."
  type        = string
  default     = ""
}

variable "cookie_domain" {
  description = "Cookie domain for cross-subdomain auth (e.g., .example.com)."
  type        = string
  default     = ""
}

variable "platform_admin_emails" {
  description = "Comma-separated platform admin email allowlist."
  type        = string
  default     = ""
}

variable "artifact_repo" {
  description = "Artifact Registry repo name."
  type        = string
  default     = "crm"
}

variable "github_owner" {
  description = "GitHub org/user for Cloud Build triggers."
  type        = string
}

variable "github_repo" {
  description = "GitHub repo name for Cloud Build triggers."
  type        = string
}

variable "cloudbuild_repository" {
  description = "Cloud Build repository resource name (2nd gen)."
  type        = string
  default     = ""
}

variable "run_region" {
  description = "Region for Cloud Run, Cloud SQL, Redis."
  type        = string
}

variable "cloudbuild_location" {
  description = "Location/region for Cloud Build v2 connections and triggers."
  type        = string
}

variable "github_branch" {
  description = "GitHub branch for Cloud Build triggers."
  type        = string
  default     = "main"
}

variable "github_tag_regex" {
  description = "Tag regex (RE2) for Cloud Build deploy triggers (e.g. ^v.*$)."
  type        = string
  default     = "^surrogacy-crm-platform-v.*$"
}

variable "api_service_name" {
  description = "Name of the Cloud Run API service."
  type        = string
  default     = "crm-api"
}

variable "web_service_name" {
  description = "Name of the Cloud Run web frontend service."
  type        = string
  default     = "crm-web"
}

variable "worker_job_name" {
  description = "Name of the Cloud Run worker service."
  type        = string
  default     = "crm-worker"
}

variable "worker_min_instances" {
  description = "Minimum worker instances kept available for background automation."
  type        = number
  default     = 1
}

variable "worker_max_instances" {
  description = "Max instances for the worker service."
  type        = number
  default     = 3
}

variable "worker_cpu" {
  description = "CPU allocation for the worker service."
  type        = string
  default     = "1000m"

  validation {
    condition     = contains(["0.5", "500m", "1", "1000m"], var.worker_cpu)
    error_message = "worker_cpu must be 0.5 or 1 vCPU (\"0.5\"/\"500m\" or \"1\"/\"1000m\")."
  }
}

variable "worker_memory" {
  description = "Memory allocation for the worker service."
  type        = string
  default     = "512Mi"
}

variable "worker_cpu_idle" {
  description = "Whether Cloud Run should throttle CPU when idle for the worker."
  type        = bool
  default     = false
}

variable "workflow_sweep_fallback_enabled" {
  description = "Enable exact-time scheduled workflow checks in the worker."
  type        = bool
  default     = true
}

variable "scheduling_v2_enabled" {
  description = "Enable Scheduling V2 API producers after the worker and explicit calendar bindings are ready."
  type        = bool
  default     = false
  validation {
    condition     = !var.scheduling_v2_enabled || var.scheduling_v2_worker_enabled
    error_message = "Enable the Scheduling V2 worker before the API."
  }
}

variable "scheduling_v2_worker_enabled" {
  description = "Enable Scheduling V2 consumers first; disable only after API rollback and queued binding jobs drain."
  type        = bool
  default     = false
}

variable "match_case_expansion_enabled" {
  description = "Enable donor and repeat-case matching API producers after migrations and worker activation."
  type        = bool
  default     = false
  validation {
    condition     = !var.match_case_expansion_enabled || var.match_case_expansion_worker_enabled
    error_message = "Enable the match expansion worker before the API."
  }
}

variable "match_case_expansion_worker_enabled" {
  description = "Enable match expansion consumers before the API; retain until expansion jobs drain during rollback."
  type        = bool
  default     = false
}

variable "messaging_delivery_dispatch_enabled" {
  description = "Enable Twilio delivery materialization and worker dispatch after readiness is verified."
  type        = bool
  default     = false
}

variable "workflow_maintenance_fallback_enabled" {
  description = "Enable inactivity and task workflow sweeps after a candidate-count canary."
  type        = bool
  default     = false
}

variable "workflow_approval_expiry_fallback_enabled" {
  description = "Enable workflow approval expiry sweeps after a candidate-count canary."
  type        = bool
  default     = false
}

variable "worker_schedule_enabled" {
  description = "Enable legacy worker scale schedules. Keep disabled for 24/7 automation."
  type        = bool
  default     = false
}

variable "worker_schedule_timezone" {
  description = "Timezone for worker scale schedules."
  type        = string
  default     = "America/Los_Angeles"
}

variable "worker_scale_up_cron" {
  description = "Cron schedule to scale worker up (weekday mornings)."
  type        = string
  default     = "0 8 * * 1-5"
}

variable "worker_scale_down_cron" {
  description = "Cron schedule to scale worker down (weekday evenings)."
  type        = string
  default     = "0 17 * * 1-5"
}

variable "worker_min_instances_day" {
  description = "Min instances during business hours."
  type        = number
  default     = 1
}

variable "worker_min_instances_night" {
  description = "Min instances outside business hours when legacy scale schedules are enabled."
  type        = number
  default     = 1
}

variable "clamav_update_job_name" {
  description = "Name of the Cloud Run ClamAV signature update job."
  type        = string
  default     = "crm-clamav-update"
}

variable "clamav_update_enabled" {
  description = "Whether to enable the ClamAV signature update job and schedule."
  type        = bool
  default     = true
}

variable "clamav_update_cron" {
  description = "Cron schedule for ClamAV signature updates."
  type        = string
  default     = "0 3 * * 1"
}

variable "clamav_update_timezone" {
  description = "Timezone for the ClamAV update cron schedule."
  type        = string
  default     = "UTC"
}

variable "attachment_scan_job_enabled" {
  description = "Whether to provision the on-demand Cloud Run job for malware scans."
  type        = bool
  default     = true
}

variable "attachment_scan_job_name" {
  description = "Name of the Cloud Run job for on-demand attachment/form scan executions."
  type        = string
  default     = "crm-attachment-scan"
}

variable "attachment_scan_job_cpu" {
  description = "CPU allocation for the dedicated scan job."
  type        = string
  default     = "1"

  validation {
    condition     = contains(["1", "1000m", "2", "2000m"], var.attachment_scan_job_cpu)
    error_message = "attachment_scan_job_cpu must be 1 or 2 vCPU (\"1\"/\"1000m\" or \"2\"/\"2000m\")."
  }
}

variable "attachment_scan_job_memory" {
  description = "Memory allocation for the dedicated scan job."
  type        = string
  default     = "4Gi"
}

variable "migrate_job_name" {
  description = "Name of the Cloud Run database migration job."
  type        = string
  default     = "crm-migrate"
}

variable "database_tier" {
  description = "Cloud SQL instance machine type."
  type        = string
  default     = "db-g1-small"
}

variable "database_version" {
  description = "Cloud SQL PostgreSQL version."
  type        = string
  default     = "POSTGRES_18"
}

variable "database_deletion_protection" {
  description = "Protect Cloud SQL instance from accidental deletion."
  type        = bool
  default     = true
}

variable "database_name" {
  description = "Name of the PostgreSQL database."
  type        = string
  default     = "crm"
}

variable "database_user" {
  description = "PostgreSQL database user name."
  type        = string
  default     = "crm_user"
}

variable "manage_database_user" {
  description = "Whether Terraform should create the database user (password stored in state)."
  type        = bool
  default     = false
}

variable "database_password" {
  description = "PostgreSQL database user password."
  type        = string
  default     = ""
  sensitive   = true

  validation {
    condition     = var.manage_database_user ? length(var.database_password) > 0 : true
    error_message = "database_password is required when manage_database_user=true."
  }
}

variable "redis_memory_size_gb" {
  description = "Redis instance memory size in GB."
  type        = number
  default     = 1
}

variable "redis_version" {
  description = "Redis version of the crm-redis instance. The default is the live production version. A higher value starts an in-place upgrade on apply. A lower value than the live version plans a destroy and recreate of crm-redis, which prevent_destroy blocks. Null leaves the version to the provider."
  type        = string
  default     = "REDIS_7_0"

  validation {
    condition     = var.redis_version == null || can(regex("^REDIS_[0-9]+_[0-9]+$", var.redis_version))
    error_message = "redis_version must be null or have the form REDIS_<major>_<minor>, for example REDIS_7_2."
  }
}

variable "vpc_connector_cidr" {
  description = "CIDR range for the VPC connector used by Cloud Run."
  type        = string
  default     = "10.8.0.0/28"
}

variable "private_service_access_address" {
  description = "Optional base address for the Private Service Access range (leave null for auto-assignment)."
  type        = string
  default     = null
}

variable "private_service_access_prefix_length" {
  description = "Prefix length for the Private Service Access range."
  type        = number
  default     = 16
}

variable "backup_start_time" {
  description = "Cloud SQL backup start time in HH:MM format (UTC)."
  type        = string
  default     = "03:00"
}

variable "database_maintenance_day" {
  description = "Cloud SQL maintenance window day of week, 1 (Monday) to 7 (Sunday)."
  type        = number
  default     = 7

  validation {
    condition     = var.database_maintenance_day >= 1 && var.database_maintenance_day <= 7 && floor(var.database_maintenance_day) == var.database_maintenance_day
    error_message = "database_maintenance_day must be an integer from 1 (Monday) to 7 (Sunday)."
  }
}

variable "database_maintenance_hour" {
  description = "Cloud SQL maintenance window start hour in UTC (0-23). The default, 08:00 UTC, is 03:00 Eastern and 00:00 Pacific in winter."
  type        = number
  default     = 8

  validation {
    condition     = var.database_maintenance_hour >= 0 && var.database_maintenance_hour <= 23 && floor(var.database_maintenance_hour) == var.database_maintenance_hour
    error_message = "database_maintenance_hour must be an integer from 0 to 23."
  }
}

variable "database_maintenance_update_track" {
  description = "Cloud SQL maintenance timing: canary (7-14 days after notice), stable (15-21 days), or week5 (35-42 days)."
  type        = string
  default     = "stable"

  validation {
    condition     = contains(["canary", "stable", "week5"], var.database_maintenance_update_track)
    error_message = "database_maintenance_update_track must be canary, stable, or week5."
  }
}

variable "enable_pitr" {
  description = "Enable point-in-time recovery for Cloud SQL."
  type        = bool
  default     = true
}

variable "manage_storage_buckets" {
  description = "Whether Terraform should create and manage GCS storage buckets."
  type        = bool
  default     = false
}

variable "storage_bucket_location" {
  description = "GCS bucket location for managed storage buckets."
  type        = string
  default     = "us-central1"
}

variable "secret_replication_location" {
  description = "Secret Manager replica location (must comply with org policy)."
  type        = string
  default     = "us-central1"
}

variable "storage_service_account_email" {
  description = "Service account email to grant Storage Object Admin on attachment/export buckets (managed or pre-existing)."
  type        = string
  default     = ""
}

variable "api_cpu" {
  description = "CPU allocation for the Cloud Run API service."
  type        = string
  default     = "1"

  # Cloud Run CPU values are strings. Keep the cap low to control cost.
  validation {
    condition     = contains(["0.5", "500m", "1", "1000m", "2", "2000m"], var.api_cpu)
    error_message = "api_cpu must be 0.5, 1, or 2 vCPU (\"0.5\"/\"500m\", \"1\"/\"1000m\", or \"2\"/\"2000m\")."
  }
}

variable "web_cpu" {
  description = "CPU allocation for the Cloud Run web service."
  type        = string
  default     = "1"

  validation {
    condition     = contains(["0.5", "500m", "1", "1000m", "2", "2000m"], var.web_cpu)
    error_message = "web_cpu must be 0.5, 1, or 2 vCPU (\"0.5\"/\"500m\", \"1\"/\"1000m\", or \"2\"/\"2000m\")."
  }
}

variable "api_memory" {
  description = "Memory allocation for the Cloud Run API service."
  type        = string
  default     = "1Gi"
}

variable "web_memory" {
  description = "Memory allocation for the Cloud Run web service."
  type        = string
  default     = "1Gi"
}

variable "run_cpu_idle" {
  description = "Whether Cloud Run should throttle CPU of the web service when idle (CPU allocated only during request handling). The API uses api_cpu_idle."
  type        = bool
  default     = true
}

variable "api_cpu_idle" {
  description = "Whether Cloud Run should throttle CPU of the API service when idle. Keep false: the API runs background work and must answer health checks between requests."
  type        = bool
  default     = false
}

variable "api_startup_cpu_boost" {
  description = "Give the API service extra CPU while an instance starts, to shorten cold starts."
  type        = bool
  default     = true
}

variable "api_request_timeout_seconds" {
  description = "Cloud Run request timeout for the API service, in seconds. It also caps WebSocket lifetime: it must stay above the API setting WEBSOCKET_MAX_CONNECTION_AGE_SECONDS (default 270), after which the API closes each socket itself with code 4000."
  type        = number
  default     = 300

  validation {
    condition     = var.api_request_timeout_seconds > 270 && var.api_request_timeout_seconds <= 3600 && floor(var.api_request_timeout_seconds) == var.api_request_timeout_seconds
    error_message = "api_request_timeout_seconds must be an integer above 270 (the default WEBSOCKET_MAX_CONNECTION_AGE_SECONDS) and at most 3600."
  }
}

variable "run_min_instances" {
  description = "Minimum number of Cloud Run instances."
  type        = number
  default     = 1
}

variable "run_max_instances" {
  description = "Maximum number of Cloud Run web instances."
  type        = number
  default     = 10
}

variable "api_max_instances" {
  description = "Maximum API instances. Each instance runs one process with api_db_pool_size request connections plus one metrics connection; budget them against Cloud SQL max_connections."
  type        = number
  default     = 2
}

variable "db_pool_size" {
  description = "Database connections retained per process of the worker and jobs; the API uses api_db_pool_size."
  type        = number
  default     = 2

  validation {
    condition     = var.db_pool_size >= 1 && floor(var.db_pool_size) == var.db_pool_size
    error_message = "db_pool_size must be a positive integer."
  }
}

variable "api_db_pool_size" {
  description = "Database connections retained by the API process (one process per instance); excludes the metrics connection. Overrides db_pool_size for the API only."
  type        = number
  default     = 5

  validation {
    condition     = var.api_db_pool_size >= 1 && floor(var.api_db_pool_size) == var.api_db_pool_size
    error_message = "api_db_pool_size must be a positive integer."
  }
}

variable "db_max_overflow" {
  description = "Additional database connections per process above db_pool_size."
  type        = number
  default     = 0

  validation {
    condition     = var.db_max_overflow >= 0 && floor(var.db_max_overflow) == var.db_max_overflow
    error_message = "db_max_overflow must be a nonnegative integer."
  }
}

variable "storage_backend" {
  description = "Storage backend type for file attachments (gcs or s3)."
  type        = string
  default     = "s3"
}

variable "s3_bucket" {
  description = "S3 bucket name for file attachments."
  type        = string
}

variable "s3_region" {
  description = "S3 bucket region."
  type        = string
  default     = "us-east-1"
}

variable "s3_endpoint_url" {
  description = "Custom S3 endpoint URL (for S3-compatible storage)."
  type        = string
  default     = ""
}

variable "s3_public_base_url" {
  description = "Public base URL for S3 objects (for signed URLs)."
  type        = string
  default     = ""
}

variable "s3_url_style" {
  description = "S3 URL style: path or virtual-hosted."
  type        = string
  default     = "path"
}

variable "export_storage_backend" {
  description = "Storage backend type for data exports (gcs or s3)."
  type        = string
  default     = "s3"
}

variable "export_s3_bucket" {
  description = "S3 bucket name for data exports."
  type        = string
}

variable "export_s3_region" {
  description = "S3 bucket region for data exports."
  type        = string
  default     = "us-east-1"
}

variable "export_s3_endpoint_url" {
  description = "Custom S3 endpoint URL for data exports."
  type        = string
  default     = ""
}

variable "attachment_scan_enabled" {
  description = "Enable malware scanning for file attachments."
  type        = bool
  default     = true
}

variable "clamav_signatures_bucket" {
  description = "Bucket for ClamAV signature cache (defaults to S3_BUCKET when empty)."
  type        = string
  default     = ""
}

variable "clamav_signatures_prefix" {
  description = "Prefix for ClamAV signature cache objects."
  type        = string
  default     = "clamav"
}

variable "clamav_signatures_max_age_hours" {
  description = "Max age for ClamAV signatures before refreshing."
  type        = number
  default     = 168
}

variable "clamav_signatures_download_only" {
  description = "If true, workers will only download ClamAV signatures from storage."
  type        = bool
  default     = true
}

variable "allowed_email_domains" {
  description = "Comma-separated list of allowed email domains for user registration."
  type        = string
  default     = ""
}

variable "gcp_monitoring_enabled" {
  description = "Enable GCP Cloud Monitoring integration."
  type        = bool
  default     = true
}

variable "db_migration_check" {
  description = "Fail readiness checks when database migrations are pending."
  type        = bool
  default     = true
}

variable "db_auto_migrate" {
  description = "Automatically apply Alembic migrations on API startup."
  type        = bool
  default     = false
}

variable "trust_proxy_headers" {
  description = "Trust forwarded proxy headers for the API service."
  type        = bool
  default     = true
}

variable "trust_proxy_hosts" {
  description = "Comma-separated trusted proxy hosts for the API service."
  type        = string
  default     = "*"
}

variable "rate_limit_auth" {
  description = "Per-minute rate limit for authentication endpoints."
  type        = number
  default     = 1000
}

variable "rate_limit_api" {
  description = "Per-minute default API rate limit."
  type        = number
  default     = 1000
}

variable "rate_limit_public_read" {
  description = "Per-minute public read rate limit."
  type        = number
  default     = 1000
}

variable "logging_retention_days" {
  description = "Cloud Logging retention in days for the _Default bucket, which also holds the Cloud SQL and Cloud Storage data-access audit logs. Lowering the value deletes entries: entries older than the new period become unreadable at once and are deleted after a 7-day grace period. 30 is the Cloud Logging default and has no retention charge."
  type        = number
  default     = 90

  validation {
    condition     = var.logging_retention_days >= 1 && var.logging_retention_days <= 3650 && floor(var.logging_retention_days) == var.logging_retention_days
    error_message = "logging_retention_days must be an integer from 1 to 3650."
  }
}

variable "enable_domain_mapping" {
  description = "Enable custom domain mapping for Cloud Run services."
  type        = bool
  default     = true
}

variable "enable_load_balancer" {
  description = "Enable external HTTPS load balancer for wildcard subdomains."
  type        = bool
  default     = false
}

variable "cloud_armor_enabled" {
  description = "Attach the Cloud Armor edge policy (scanner path deny rules and a per-IP rate limit) to the load balancer backends. Needs enable_load_balancer."
  type        = bool
  default     = true
}

variable "cloud_armor_preview" {
  description = "Run the Cloud Armor deny rules (scanner paths) in preview: matches are recorded, no request is blocked. Set false to enforce after a preview review."
  type        = bool
  default     = true
}

variable "cloud_armor_rate_limit_preview" {
  description = "Run the Cloud Armor per-IP throttle in preview. crm-web calls the API through the load balancer, so its egress IPs carry the server-side calls of all users. Set false only after the per-IP rates of those IPs stay below the limit."
  type        = bool
  default     = true
}

variable "cloud_armor_rate_limit_requests_per_minute" {
  description = "Requests per minute from one source IP before Cloud Armor answers 429. Keep it high: an agency office shares one IP for all its staff."
  type        = number
  default     = 1200

  validation {
    condition     = var.cloud_armor_rate_limit_requests_per_minute >= 600 && floor(var.cloud_armor_rate_limit_requests_per_minute) == var.cloud_armor_rate_limit_requests_per_minute
    error_message = "cloud_armor_rate_limit_requests_per_minute must be an integer of at least 600."
  }
}

variable "lb_request_logging_enabled" {
  description = "Write load balancer request logs (needed to read Cloud Armor preview matches). They store full request URLs; keep off except during a review."
  type        = bool
  default     = false
}

variable "enable_public_invoker" {
  description = "Allow unauthenticated public access to Cloud Run services."
  type        = bool
  default     = true
}

variable "enable_cloudbuild_triggers" {
  description = "Enable Cloud Build triggers for CI/CD."
  type        = bool
  default     = true
}

variable "alert_notification_channel_ids" {
  description = "Monitoring notification channel IDs for alerts (Slack/email)."
  type        = list(string)
  default     = []
}

variable "monitoring_webhook_token" {
  description = "Token for authenticating the internal monitoring webhook (sent via header)."
  type        = string
  default     = ""
  sensitive   = true
}

variable "billing_account_id" {
  description = "Billing account ID for budget alerts and exports."
  type        = string
  default     = ""

  validation {
    condition     = (var.billing_budget_enabled || var.billing_weekly_summary_enabled) ? length(var.billing_account_id) > 0 : true
    error_message = "billing_account_id is required when billing budgets or weekly summaries are enabled."
  }
}

variable "billing_budget_enabled" {
  description = "Enable Cloud Billing budget alerts."
  type        = bool
  default     = true
}

variable "billing_budget_amount_usd" {
  description = "Monthly budget amount in USD."
  type        = number
  default     = 300
}

variable "billing_budget_notification_channel_ids" {
  description = "Email-only Cloud Monitoring notification channel IDs for billing budgets."
  type        = list(string)
  default     = []
}

variable "billing_budget_thresholds" {
  description = "Budget alert thresholds (0-1)."
  type        = list(number)
  default     = [0.5, 0.75, 0.9, 1.0]
}

variable "billing_export_dataset" {
  description = "BigQuery dataset for Cloud Billing export."
  type        = string
  default     = "billing_export"
}

variable "billing_export_dataset_location" {
  description = "BigQuery dataset location for Cloud Billing export."
  type        = string
  default     = "US"
}

variable "billing_weekly_summary_enabled" {
  description = "Enable weekly billing summary reports."
  type        = bool
  default     = false
}

variable "billing_weekly_job_name" {
  description = "Name of the Cloud Run job for weekly billing summaries."
  type        = string
  default     = "crm-billing-weekly"
}

variable "billing_weekly_summary_cron" {
  description = "Cron schedule for weekly billing summary."
  type        = string
  default     = "0 13 * * 1"
}

variable "billing_weekly_summary_timezone" {
  description = "Timezone for weekly billing summary schedule."
  type        = string
  default     = "Etc/UTC"
}
