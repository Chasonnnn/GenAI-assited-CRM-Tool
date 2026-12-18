# Cloud Armor edge policy for the external HTTPS load balancer.
#
# Scanner probes were 12 % of crm-web requests in the December 2026 production
# log audit (/xmlrpc.php, /.env*, /.git/*, /.aws/credentials, /wp-*,
# /actuator/*, *.php). Every probe already returned 4xx; these rules stop them at
# the edge, before Cloud Run bills an instance and writes a request log line.
#
# Each pattern runs against the lower-cased request path, which excludes the
# query string. The patterns are anchored and use character classes instead of
# backslash escapes, so CEL string escaping cannot change them and RE2 partial
# and full matching give the same result. Groups are non-capturing: Cloud Armor
# rejects a rule whose pattern has a capture group.
# apps/api/tests/test_terraform_log_audit_config.py proves that no route of
# apps/web or apps/api matches a deny pattern. Run it after any change here.
#
# All rules start in preview: Cloud Armor records the match and does not act.
# cloud_armor_preview controls the deny rules. cloud_armor_rate_limit_preview
# controls the throttle separately: crm-web calls api.<domain> through this load
# balancer from its server, so the server-side calls of all users share the few
# crm-web egress IPs as one throttle key. Measure those IPs before enforcing the
# throttle (infra/terraform/README.md).
# Note: only traffic through the load balancer passes this policy. The Cloud Run
# run.app URLs accept direct traffic while ingress is INGRESS_TRAFFIC_ALL.

locals {
  cloud_armor_enabled = var.enable_load_balancer && var.cloud_armor_enabled
}

resource "google_compute_security_policy" "edge" {
  count       = local.cloud_armor_enabled ? 1 : 0
  name        = "crm-edge-policy"
  description = "Deny scanner probe paths and throttle abusive sources at the load balancer."
  type        = "CLOUD_ARMOR"

  rule {
    priority    = 1000
    description = "Scanner probes for dotfiles and credential files"
    action      = "deny(404)"
    preview     = var.cloud_armor_preview
    match {
      expr {
        expression = "request.path.lower().matches('^.*/[.](?:env|git|aws)(?:[/._-].*)?$') || request.path.lower().matches('^.*/(?:credentials|secrets)[.]json$')"
      }
    }
  }

  rule {
    priority    = 1100
    description = "Scanner probes for PHP, WordPress and Spring Boot actuator paths"
    action      = "deny(404)"
    preview     = var.cloud_armor_preview
    match {
      expr {
        expression = "request.path.lower().matches('^.*[.](?:php[0-9]?|phtml)(?:/.*)?$') || request.path.lower().matches('^.*/wp-(?:admin|content|includes|json|login|config)(?:[/._-].*)?$') || request.path.lower().matches('^.*/actuator(?:/.*)?$')"
      }
    }
  }

  rule {
    priority    = 2000
    description = "Throttle a single source IP above the per-minute limit"
    action      = "throttle"
    preview     = var.cloud_armor_rate_limit_preview
    match {
      versioned_expr = "SRC_IPS_V1"
      config {
        src_ip_ranges = ["*"]
      }
    }
    rate_limit_options {
      conform_action = "allow"
      exceed_action  = "deny(429)"
      enforce_on_key = "IP"
      rate_limit_threshold {
        count        = var.cloud_armor_rate_limit_requests_per_minute
        interval_sec = 60
      }
    }
  }

  rule {
    priority    = 2147483647
    description = "Default: allow"
    action      = "allow"
    match {
      versioned_expr = "SRC_IPS_V1"
      config {
        src_ip_ranges = ["*"]
      }
    }
  }
}
