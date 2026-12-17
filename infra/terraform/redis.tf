resource "google_redis_instance" "crm" {
  name               = "crm-redis"
  region             = var.region
  memory_size_gb     = var.redis_memory_size_gb
  redis_version      = var.redis_version
  tier               = "BASIC"
  authorized_network = google_compute_network.crm.id

  auth_enabled = false

  lifecycle {
    ignore_changes = [auth_enabled]
    # A lower redis_version, or any other force-new change, plans a destroy and recreate.
    # A new instance gets a new host and no AUTH, so REDIS_URL stops working.
    prevent_destroy = true
  }
}
