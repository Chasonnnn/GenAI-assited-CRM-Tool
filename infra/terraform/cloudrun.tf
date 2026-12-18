resource "google_cloud_run_v2_service" "api" {
  name     = var.api_service_name
  location = var.run_region
  ingress  = "INGRESS_TRAFFIC_ALL"

  # Ensure the revision service account has Secret Manager access before we
  # deploy a revision that references Secret Manager env vars.
  # Workers must understand newly enabled job payloads before the API produces them.
  depends_on = [
    google_secret_manager_secret_iam_member.api_secret_access,
    google_cloud_run_v2_service.worker,
    google_project_iam_member.api_trace_writer,
    google_project_iam_member.api_telemetry_consumer,
    google_project_service.required,
  ]

  template {
    service_account = google_service_account.api.email
    # WebSockets (/ws/notifications) are requests too. The API closes each socket
    # itself with code 4000 at a random point between 90 % and 100 % of the app
    # setting WEBSOCKET_MAX_CONNECTION_AGE_SECONDS (default 270 s, not set here).
    # This timeout must stay above that value; variables.tf enforces > 270.
    timeout = "${var.api_request_timeout_seconds}s"

    scaling {
      min_instance_count = var.run_min_instances
      max_instance_count = var.api_max_instances
    }

    vpc_access {
      connector = google_vpc_access_connector.crm.id
      egress    = "PRIVATE_RANGES_ONLY"
    }

    containers {
      name       = "api"
      image      = local.api_image
      depends_on = var.private_tracing_enabled ? ["trace-collector"] : []

      resources {
        limits = {
          cpu    = var.api_cpu
          memory = var.api_memory
        }
        # CPU stays allocated between requests: background tasks, health answers and
        # trace export batches must run when no request is in flight. On a throttled
        # idle min-instance the API missed liveness checks and took 29-35 s to start
        # (production log audit, December 2026). Startup boost shortens cold starts.
        cpu_idle          = var.private_tracing_enabled ? false : var.api_cpu_idle
        startup_cpu_boost = var.api_startup_cpu_boost
      }

      ports {
        container_port = 8000
      }

      volume_mounts {
        name       = "cloudsql"
        mount_path = "/cloudsql"
      }

      startup_probe {
        # Cloud Run startup probes are strict by default (short timeouts / low
        # retries). Give the container a few minutes to finish cold start and
        # bind the port.
        failure_threshold = 18
        period_seconds    = 10
        timeout_seconds   = 5
        http_get {
          # Keep startup checks lightweight; /health/ready depends on DB/Redis and
          # can flap during VPC connector / dependency warm-up.
          path = "/health/live"
          port = 8000
        }
      }

      liveness_probe {
        http_get {
          path = "/health/live"
          port = 8000
        }
      }

      dynamic "env" {
        for_each = local.api_env
        content {
          name  = env.key
          value = env.value
        }
      }

      dynamic "env" {
        for_each = { for key in sort(local.service_secret_keys) : key => key }
        content {
          name = env.value
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.secrets[env.value].secret_id
              version = "latest"
            }
          }
        }
      }
    }

    dynamic "containers" {
      for_each = var.private_tracing_enabled ? [1] : []
      content {
        name  = "trace-collector"
        image = "us-docker.pkg.dev/cloud-ops-agents-artifacts/google-cloud-opentelemetry-collector/otelcol-google:0.160.0"
        args  = ["--config=env:OTELCOL_CONFIG"]
        resources {
          limits = {
            cpu    = "1"
            memory = "256Mi"
          }
          cpu_idle = false
        }
        env {
          name  = "GOOGLE_CLOUD_PROJECT"
          value = var.project_id
        }
        env {
          name  = "OTELCOL_CONFIG"
          value = file("${path.module}/otel-collector.yaml")
        }
        startup_probe {
          http_get {
            path = "/"
            port = 13133
          }
          period_seconds    = 5
          failure_threshold = 12
        }
        liveness_probe {
          http_get {
            path = "/"
            port = 13133
          }
        }
      }
    }

    volumes {
      name = "cloudsql"
      cloud_sql_instance {
        instances = [google_sql_database_instance.crm.connection_name]
      }
    }
  }

  traffic {
    percent = 100
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
  }

  lifecycle {
    ignore_changes = [
      client,
      client_version,
      template[0].containers[0].image,
    ]
  }
}

resource "google_cloud_run_v2_service" "web" {
  name     = var.web_service_name
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.web.email

    scaling {
      min_instance_count = var.run_min_instances
      max_instance_count = var.run_max_instances
    }

    containers {
      image = local.web_image

      resources {
        limits = {
          cpu    = var.web_cpu
          memory = var.web_memory
        }
        cpu_idle = var.run_cpu_idle
      }

      ports {
        container_port = 3000
      }

      startup_probe {
        failure_threshold = 18
        period_seconds    = 10
        timeout_seconds   = 5
        http_get {
          path = "/health"
          port = 3000
        }
      }

      liveness_probe {
        http_get {
          path = "/health"
          port = 3000
        }
      }

      env {
        name  = "NEXT_PUBLIC_API_BASE_URL"
        value = local.api_url
      }
      env {
        name  = "PLATFORM_BASE_DOMAIN"
        value = var.domain
      }
    }
  }

  traffic {
    percent = 100
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
  }

  lifecycle {
    ignore_changes = [
      client,
      client_version,
      template[0].containers[0].image,
    ]
  }
}

resource "google_cloud_run_v2_service_iam_member" "api_invoker" {
  count    = var.enable_public_invoker ? 1 : 0
  name     = google_cloud_run_v2_service.api.name
  location = google_cloud_run_v2_service.api.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

resource "google_cloud_run_v2_service_iam_member" "web_invoker" {
  count    = var.enable_public_invoker ? 1 : 0
  name     = google_cloud_run_v2_service.web.name
  location = google_cloud_run_v2_service.web.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

resource "google_cloud_run_v2_service" "worker" {
  name     = var.worker_job_name
  location = var.region
  ingress  = "INGRESS_TRAFFIC_INTERNAL_ONLY"

  # Ensure the service account has Secret Manager access before we update
  # the service template to reference Secret Manager env vars.
  depends_on = [
    google_secret_manager_secret_iam_member.worker_secret_access,
    google_pubsub_topic_iam_member.gmail_publisher,
    google_pubsub_subscription.gmail,
  ]

  template {
    service_account = google_service_account.worker.email

    scaling {
      min_instance_count = var.worker_min_instances
      max_instance_count = var.worker_max_instances
    }

    vpc_access {
      connector = google_vpc_access_connector.crm.id
      egress    = "PRIVATE_RANGES_ONLY"
    }

    containers {
      name  = "worker-1"
      image = local.worker_image

      resources {
        limits = {
          cpu    = var.worker_cpu
          memory = var.worker_memory
        }
        cpu_idle = var.worker_cpu_idle
      }

      ports {
        container_port = 8080
      }

      volume_mounts {
        name       = "cloudsql"
        mount_path = "/cloudsql"
      }

      dynamic "env" {
        for_each = local.worker_env
        content {
          name  = env.key
          value = env.value
        }
      }

      dynamic "env" {
        for_each = { for key in sort(local.service_secret_keys) : key => key }
        content {
          name = env.value
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.secrets[env.value].secret_id
              version = "latest"
            }
          }
        }
      }
    }

    volumes {
      name = "cloudsql"
      cloud_sql_instance {
        instances = [google_sql_database_instance.crm.connection_name]
      }
    }
  }

  traffic {
    percent = 100
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
  }

  lifecycle {
    ignore_changes = [
      client,
      client_version,
      template[0].containers[0].image,
    ]
  }
}

resource "google_cloud_run_v2_job" "migrate" {
  provider = google-beta
  name     = var.migrate_job_name
  location = var.region

  # See note in google_cloud_run_v2_job.worker.
  depends_on = [google_secret_manager_secret_iam_member.worker_secret_access]

  template {
    template {
      service_account = google_service_account.worker.email

      containers {
        image = local.api_image
        # Cloud Build (cloudbuild/api.yaml) owns the entry point: every release
        # sets this command and the release_migration arguments, including the
        # match expansion flag. These values only seed a new job; ignore_changes
        # keeps an apply from reverting the release entry point.
        command = ["python"]
        args    = ["-m", "app.db.release_migration", "--allow-match-expansion=false"]
        volume_mounts {
          name       = "cloudsql"
          mount_path = "/cloudsql"
        }

        dynamic "env" {
          for_each = local.job_env
          content {
            name  = env.key
            value = env.value
          }
        }

        dynamic "env" {
          for_each = { for key in sort(local.common_secret_keys) : key => key }
          content {
            name = env.value
            value_source {
              secret_key_ref {
                secret  = google_secret_manager_secret.secrets[env.value].secret_id
                version = "latest"
              }
            }
          }
        }
      }

      vpc_access {
        connector = google_vpc_access_connector.crm.id
        egress    = "PRIVATE_RANGES_ONLY"
      }

      volumes {
        name = "cloudsql"
        cloud_sql_instance {
          instances = [google_sql_database_instance.crm.connection_name]
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [
      client,
      client_version,
      template[0].template[0].containers[0].image,
      template[0].template[0].containers[0].command,
      template[0].template[0].containers[0].args,
    ]
  }
}
