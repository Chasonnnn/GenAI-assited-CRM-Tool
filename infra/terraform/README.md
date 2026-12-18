# Terraform (GCP + Cloud Build)

This folder provisions infrastructure for Cloud Run + Cloud Build with remote state.
Secret values are added out-of-band (never commit them).

## 1) One-time bootstrap

Create a GCS bucket for Terraform state (global unique name):
```bash
gcloud storage buckets create gs://YOUR_STATE_BUCKET \
  --project YOUR_PROJECT_ID \
  --location US \
  --uniform-bucket-level-access \
  --public-access-prevention
```
Helper:
```bash
scripts/bootstrap_tf_state_bucket.sh YOUR_PROJECT_ID YOUR_STATE_BUCKET US [KMS_KEY]
```

Terraform enables required APIs (Cloud Run, Cloud SQL, Secret Manager, Artifact Registry,
Cloud Build, Logging/Monitoring, IAM, Compute, Service Networking, VPC Access, Redis).
Ensure your Terraform credentials can enable services.

Authenticate for Terraform (ADC):
```bash
gcloud auth login
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
```

Connect GitHub to Cloud Build (Console, 2nd gen):
- Cloud Build -> Repositories -> Create host connection
- Link the repo to that connection
- Make sure the connection and linked repo are in the same region as `var.cloudbuild_location` (e.g. us-central1).

Get the repository resource name:
```bash
gcloud beta builds repositories list \
  --connection=YOUR_CONNECTION \
  --region=us-central1 \
  --format="value(name)"
```

## 2) Configure variables

Create `terraform.tfvars` (do not commit):
```hcl
project_id         = "your-project-id"
region             = "us-central1"
domain             = "example.com"
ops_frontend_url   = "https://ops.example.com"
cookie_domain      = ".example.com"
platform_admin_emails = "admin@example.com"
github_owner       = "your-org"
github_repo        = "your-repo"
cloudbuild_repository = "projects/PROJECT/locations/REGION/connections/CONNECTION/repositories/REPO"
github_tag_regex = "^surrogacy-crm-platform-v.*$"

s3_bucket          = "..."
export_s3_bucket   = "..."

# Optional
allowed_email_domains = ""
secret_replication_location = "us-central1"
logging_retention_days = 90
enable_cloudbuild_triggers = true
enable_public_invoker = true
enable_domain_mapping = true

# Monitoring + budgets (recommended)
alert_notification_channel_ids = ["projects/PROJECT_ID/notificationChannels/CHANNEL_ID"]
# Billing budgets accept only email notification channels.
billing_budget_notification_channel_ids = ["projects/PROJECT_ID/notificationChannels/EMAIL_CHANNEL_ID"]
monitoring_webhook_token = "replace-me"
billing_account_id = "000000-000000-000000"
billing_budget_amount_usd = 300
billing_budget_thresholds = [0.5, 0.75, 0.9, 1.0]

# Weekly billing summary (optional)
billing_weekly_summary_enabled = true
billing_export_dataset = "billing_export"
billing_export_dataset_location = "US"
billing_weekly_summary_cron = "0 13 * * 1"
billing_weekly_summary_timezone = "Etc/UTC"
```
You can copy the example:
```bash
cp infra/terraform/terraform.tfvars.example infra/terraform/terraform.tfvars
```

Runtime activation belongs in the deployment's uncommitted `terraform.tfvars`:

```hcl
scheduling_v2_enabled = false
scheduling_v2_worker_enabled = false
match_case_expansion_enabled = false
match_case_expansion_worker_enabled = false
workflow_maintenance_fallback_enabled = false
workflow_approval_expiry_fallback_enabled = false
private_tracing_enabled = false
private_tracing_sample_rate = 0.1
gmail_push_enabled = false
```

Tracing and Gmail push require the deployment and verification sequence in
[Cloud Trace and Gmail push](../../docs/operations/tracing-gmail-push.md). Tracing adds a
collector and instance-based CPU allocation. Gmail push requires the OAuth client
and Pub/Sub topic to share a Google project and a deployed authenticated webhook.

Scheduling and match API/worker switches are separate. Prepare scheduling with
the [operator command](../../apps/api/docs/scheduling-v2.md#rollout-and-recovery)
while both services remain off. Enable the worker in one apply, verify its ready
revision, then enable the API in a second apply. Legacy user-scoped calendar sync
jobs become no-ops in the enabled worker; prepared binding projections replace
that import path. Roll back in reverse order: disable the API, retain the enabled
worker until queued binding jobs drain, then disable the worker in another apply.
Do not flip both switches off in one apply. Enable scheduling
after selecting writable calendar bindings and synchronizing their busy data;
historical ambiguous appointment links require separate review. Enable match
expansion after its migrations and compatible API/worker images are deployed.
Workflow maintenance and approval expiry require a tenant backlog review before
activation. Ordinary Cloud Build releases preserve these runtime values; record
operator changes in `terraform.tfvars` so a later Terraform apply preserves them.

Dedicated scan job:
- Keep `crm-worker` lean and dispatch malware scans to the dedicated Cloud Run job (`attachment_scan_job_*` vars).
- Keep `crm-clamav-update` for weekly signature refresh only; it is not the scan executor.
- The API and the worker both start the scan job. The worker claims due scan jobs (first scans of public uploads and scheduled retries) and needs `roles/run.jobsExecutorWithOverrides` on the scan job (`google_cloud_run_v2_job_iam_member.worker_attachment_scan_executor`).
- Deploy order: apply that IAM grant before deploying a worker image that claims scan jobs. Without it, worker dispatches get 403, the scan jobs fail after their retry attempts, and the files stay pending until someone opens them.

Terraform only creates Secret Manager containers. Add secret versions out-of-band (manual or CI):
```bash
gcloud secrets versions add JWT_SECRET --data-file=- <<<"your-secret"
gcloud secrets versions add DATABASE_URL --data-file=- <<<"postgresql+psycopg://crm_user:<password>@/crm?host=/cloudsql/<connection_name>"
gcloud secrets versions add REDIS_URL --data-file=- <<<"redis://:<redis-auth>@<redis-host>:6379/0"
gcloud secrets versions add DUO_CLIENT_ID --data-file=- <<<"your-duo-client-id"
gcloud secrets versions add DUO_CLIENT_SECRET --data-file=- <<<"your-duo-client-secret"
gcloud secrets versions add DUO_API_HOST --data-file=- <<<"api-xxxxx.duosecurity.com"
gcloud secrets versions add PLATFORM_RESEND_ADMISSION_GROUP_TOKEN --data-file=-
gcloud secrets versions add BILLING_SLACK_WEBHOOK_URL --data-file=- <<<"https://hooks.slack.com/services/..."
```

`PLATFORM_RESEND_ADMISSION_GROUP_TOKEN` is an application-only, write-only token;
it is never sent to Resend. Paste a high-entropy value between 32 and 256
characters on stdin, then press Ctrl-D. Use the same value only for application
routes backed by API keys from the same Resend team. Before the first service
deployment that references this variable, create the secret container with
Terraform and add at least one enabled version.

### Existing environment: two-phase admission-token rollout

Do not start with a full apply. Cloud Run rejects a revision that references a
Secret Manager container without an enabled version. Use the existing
environment's reviewed variable file in every Terraform command:

```bash
terraform -chdir=infra/terraform init -reconfigure
terraform -chdir=infra/terraform apply \
  -var-file=/ABSOLUTE/PATH/TO/terraform.tfvars \
  -target='google_secret_manager_secret.secrets["PLATFORM_RESEND_ADMISSION_GROUP_TOKEN"]'
```

After that targeted apply has created only the secret container, add the first
version without putting the value in shell history. Paste the high-entropy token
on stdin and press Ctrl-D:

```bash
gcloud secrets versions add PLATFORM_RESEND_ADMISSION_GROUP_TOKEN --data-file=- \
  --project=YOUR_PROJECT_ID
```

Confirm that an enabled version exists, then review and apply the complete plan
so the API, worker, migration job, and scan services can reference it:

```bash
gcloud secrets versions list PLATFORM_RESEND_ADMISSION_GROUP_TOKEN \
  --project=YOUR_PROJECT_ID --filter='state=ENABLED'
terraform -chdir=infra/terraform plan \
  -var-file=/ABSOLUTE/PATH/TO/terraform.tfvars \
  -out=/tmp/resend-admission.tfplan
terraform -chdir=infra/terraform apply /tmp/resend-admission.tfplan
```

Stop if the enabled-version check is empty or the full plan proposes unrelated
infrastructure changes; resolve that drift before deploying application
revisions.

Redis AUTH is enabled out-of-band to avoid storing auth strings in Terraform state:
```bash
gcloud redis instances update crm-redis --region us-central1 --enable-auth
```

Fetch the auth string and host, then write REDIS_URL directly to Secret Manager:
```bash
gcloud redis instances describe crm-redis --region us-central1 --format="value(authString)"
terraform -chdir=infra/terraform output -raw redis_host
```

If Terraform refreshes the Redis instance after AUTH is enabled, the provider will record the auth
string in state. To keep state clean, avoid refresh/apply against the Redis resource after enabling
AUTH, or remove the Redis resource from state once it is created.
If auth strings have already been captured, treat the Terraform state as sensitive and rotate
the Redis auth string.

Safe sequence:
1) `terraform apply` (creates Redis with AUTH disabled).
2) `gcloud redis instances update ... --enable-auth`.
3) `gcloud redis instances describe ...` + `gcloud secrets versions add REDIS_URL ...`.
4) Deploy Cloud Run services to pick up the secret.

Redis version: `redis_version` defaults to `REDIS_7_0`, the live version of `crm-redis`.
Read the live value before you change it:
```bash
gcloud redis instances describe crm-redis --region <region> --format='value(redisVersion)'
```
A higher value starts an in-place upgrade of the Redis instance on apply. A lower value than the
live version plans a destroy and recreate of `crm-redis`. This also occurs when someone upgrades
the instance outside Terraform (console or gcloud) and `redis_version` keeps the old value. Set
`redis_version` to the live value after such an upgrade. Set the value to null only to leave the
version to the provider.

`google_redis_instance.crm` has `prevent_destroy = true`. A new instance gets a new host and no
AUTH, so `REDIS_URL` stops working. If a plan fails with "Instance cannot be destroyed", do not
apply and do not remove `prevent_destroy`. Read the live version with the command above, set
`redis_version` to it, and plan again. Replace the instance only as a separate, approved change.

Database user/password are managed outside Terraform to keep secrets out of state.
Create the user and set the password manually (or via a secure job).

If your org policy blocks global secrets, set `secret_replication_location` to an allowed region
(for example `us-central1`).

Cloud SQL is private IP only; Terraform creates the Private Service Access range and connection.
Set `private_service_access_address`/`private_service_access_prefix_length` if you need a specific range.

## Monitoring + budget alerts
Terraform creates alert policies for Cloud SQL CPU/memory/disk, Redis memory usage, and Cloud Run 5xx spikes.
It also alerts when Cloud Run shuts down an API instance after failed liveness probes
(`api_liveness_probe_shutdowns`) and when Cloud SQL restarts or fails over (`cloudsql_restarts`).
Terraform defines each alert policy once. If the console shows two policies with the same name,
the extra one is not in the current state (for example, from a state with another backend prefix).
Compare the IDs with `terraform state show` and delete only the policy that is not in state.
It also creates log-based metrics + alerts for ticketing worker failures:
- `ticketing_outbound_failures`
- `mailbox_ingestion_failures`
Provide a Monitoring notification channel ID (Slack/email) via `alert_notification_channel_ids`.
Create the Slack notification channel out-of-band so webhooks never enter Terraform state.

To route GCP Monitoring alerts into the Ops console, set `monitoring_webhook_token`.
The token is sent via the webhook auth header and must match the API's `INTERNAL_SECRET`.
Note: the token will exist in Terraform state (marked sensitive).

Budget alerts do not use the general alert channels. Cloud Billing only accepts email notification channels for budgets, so set `billing_budget_notification_channel_ids` to email channel IDs only. If you leave it empty, default Billing IAM recipients stay enabled. Set `billing_account_id` and `billing_budget_amount_usd`.

## Weekly spend summary (optional)
Terraform provisions a BigQuery dataset and a Cloud Run job that posts a weekly spend summary to Slack.
Set the `BILLING_SLACK_WEBHOOK_URL` secret out-of-band and enable Cloud Billing export to BigQuery:
1. Cloud Billing -> Billing export -> BigQuery export.
2. Select the dataset `billing_export` (or your configured `billing_export_dataset`).
3. Wait for `gcp_billing_export_v1_<billing_account>` table to appear.

## Runtime settings from the log audit
All variables below have safe defaults; set them in `terraform.tfvars` only to override.

API CPU: `api_cpu_idle = false` keeps CPU allocated between requests and `api_startup_cpu_boost = true`
adds CPU during cold starts. This moves crm-api to instance-based billing. `run_cpu_idle` now applies
to the web service only; the worker keeps `worker_cpu_idle`.

API database pool: the API runs one process per instance. `api_db_pool_size` (default 5) sets its
request connections and overrides `db_pool_size` (default 2, worker and jobs) for the API only.
Cloud Build sets the same value through `_API_DB_POOL_SIZE` on every release. Keep both in line
with the connection budget in `deployment.md`.

API request timeout: `api_request_timeout_seconds` (default 300) is the Cloud Run request limit for
crm-api and also caps each WebSocket. The API closes each socket itself with code 4000 at a random
point between 90 % and 100 % of the API setting `WEBSOCKET_MAX_CONNECTION_AGE_SECONDS` (default
270 s, minimum 30 s; Terraform does not set it). The timeout must stay above that value: a validation
rejects values of 270 or less. If you raise `WEBSOCKET_MAX_CONNECTION_AGE_SECONDS`, raise this
timeout first.

Cloud SQL maintenance: `database_maintenance_day` (default 7, Sunday), `database_maintenance_hour`
(default 8, UTC) and `database_maintenance_update_track` (default `stable`, 15-21 days after the
maintenance notice) place Google maintenance restarts in a low-traffic hour. The update is in place.

Log retention: `logging_retention_days` (default 90) sets the `_Default` log bucket retention.
The same bucket holds the Cloud SQL and Cloud Storage data-access audit logs (`audit-logs.tf`), so a
lower value shortens them too. Lowering the value deletes entries: entries older than the new period
stop being readable at once and are deleted after a 7-day grace period. Raising the value again
within those 7 days restores them; after that they are gone. Export entries you must keep before
you lower it. 30 days is the Cloud Logging default and has no retention charge.

Cloud Armor (needs `enable_load_balancer=true`): `cloud_armor_enabled` (default true) attaches the
`crm-edge-policy` security policy to both load balancer backends. It denies scanner paths
(`/.env*`, `/.git/*`, `/.aws/*`, `*.php`, `/wp-*`, `/actuator/*`, `credentials.json`,
`secrets.json`) with 404 and throttles one source IP above
`cloud_armor_rate_limit_requests_per_minute` (default 1200) with 429.
`cloud_armor_preview` (default true) runs the deny rules in preview: matches are recorded and no
request is blocked. `cloud_armor_rate_limit_preview` (default true) does the same for the throttle
alone. To review a preview, set `lb_request_logging_enabled = true` for a few days and read the
`previewSecurityPolicy` field of `resource.type="http_load_balancer"` logs; then set
`lb_request_logging_enabled = false` and `cloud_armor_preview = false` to enforce the deny rules.
Load balancer logs store full request URLs; unsubscribe URLs are excluded. When
`lb_request_logging_enabled = false`, the backends have no `log_config` block, which is the
configuration before the log audit.

Throttle and crm-web: the Next.js server of crm-web calls `api.<domain>` through this load
balancer (`proxy.ts` route and domain lookups, server-rendered detail pages, print pages,
unsubscribe and preference pages). The throttle key is the connecting IP, so these calls arrive
from the crm-web egress IPs and the server-side calls of all users and all organizations share a
few keys. Forwarded `X-Forwarded-For` headers do not change the key. Before you set
`cloud_armor_rate_limit_preview = false`:
1. With request logging on, find the crm-web egress IPs: the `httpRequest.remoteIp` values of
   `http_load_balancer` entries for the api backend with path `/public/org-by-domain`. Only the
   crm-web server (`proxy.ts`) calls that path.
2. For each of those IPs, count requests per minute over at least one busy week day. Use the
   preview matches of rule 2000 (`previewSecurityPolicy.priority = 2000`) and the peak per-minute
   count.
3. Enforce only when the peak of each IP stays well below
   `cloud_armor_rate_limit_requests_per_minute`. Otherwise keep the throttle in preview and use one
   of these:
   - Exempt the crm-web egress range with an allow rule ahead of priority 2000. This needs a stable
     range: crm-web has no VPC connector and no static egress today, so its egress IPs come from a
     shared Google pool. Direct VPC egress with Cloud NAT and a reserved address gives a stable
     range.
   - Key the throttle on another attribute: `XFF_IP` (first `X-Forwarded-For` address; a client
     can set it, so the limit becomes advisory for direct callers) or `HTTP_COOKIE` with the
     session cookie name (only signed-in traffic gets its own key).

Run `apps/api/tests/test_terraform_log_audit_config.py` after any change to the patterns in
`cloud-armor.tf`: it proves that no application route matches a deny rule.

The policy only covers traffic through the load balancer. While `ingress` is
`INGRESS_TRAFFIC_ALL`, the `run.app` URLs of crm-api and crm-web accept direct traffic.

## GCS instead of AWS S3 (optional)
To stay fully on GCP, use GCS with S3 interoperability.
1. Create two GCS buckets (attachments + exports).
2. Enable HMAC keys: Cloud Storage -> Settings -> Interoperability -> Create key.
3. Use the HMAC Access Key + Secret as `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`.

Command shortcut for HMAC keys:
```bash
gcloud storage hmac create SERVICE_ACCOUNT_EMAIL --project YOUR_PROJECT_ID
```

Set these optional vars in `terraform.tfvars`:
```hcl
s3_endpoint_url        = "https://storage.googleapis.com"
s3_public_base_url     = "https://storage.googleapis.com"
s3_url_style           = "path"
export_s3_endpoint_url = "https://storage.googleapis.com"
```

## Storage hardening (recommended for HIPAA)
To have Terraform enforce private buckets and IAM:
```hcl
manage_storage_buckets = true
storage_bucket_location = "us-central1"
storage_service_account_email = "crm-storage-sa@your-project-id.iam.gserviceaccount.com"
```
If buckets already exist and are managed outside Terraform, you can still let
Terraform enforce bucket IAM bindings by setting only:
```hcl
manage_storage_buckets = false
storage_service_account_email = "crm-storage-sa@your-project-id.iam.gserviceaccount.com"
```
Terraform will grant `roles/storage.objectAdmin` on `s3_bucket` and
`export_s3_bucket` without recreating buckets.
If buckets already exist, import them before apply:
```bash
terraform import 'google_storage_bucket.attachments[0]' surrogacyforce-attachments-test
terraform import 'google_storage_bucket.exports[0]' surrogacyforce-exports-test
```

## 3) Init + Apply
```bash
terraform init -backend-config="bucket=YOUR_STATE_BUCKET"
terraform apply
```
If you see backend/credentials errors, rerun:
```bash
terraform init -reconfigure -backend-config="bucket=YOUR_STATE_BUCKET"
```

## What Terraform configures for HIPAA readiness
- Cloud SQL backups + PITR enabled
- GCS buckets: public access prevention + uniform bucket-level access (if managed)
- Audit logs for GCS + Cloud SQL (DATA_READ/DATA_WRITE/ADMIN_READ)

## 4) DNS
Terraform creates Cloud Run domain mappings (if enabled). Add the CNAME/TXT records shown in the Cloud Run console
for `api.<domain>`, `app.<domain>`, and `ops.<domain>` in Cloudflare.

Note: Cloud Run domain mappings do not support wildcard (`*.<domain>`) hosts. If you need wildcard subdomains for
tenants, use an external HTTP(S) load balancer with a wildcard certificate (or a Cloudflare proxy with an origin
host override) and route to the web service via a serverless NEG.

### Wildcard subdomains (load balancer path)
If you enable `enable_load_balancer=true`, Terraform provisions an external HTTPS load balancer and a Google-managed
wildcard certificate for `*.<domain>` using Certificate Manager.

After `terraform apply`, create the Certificate Manager DNS authorization records shown by:
```bash
terraform output lb_dns_authorization_root
```
This single DNS authorization is used for both the apex and wildcard certificate.

Then create A/AAAA records that point to the load balancer IP for:
- `@` (apex)
- `*` (wildcard)
- `api`
- `ops`
- `app`

If you keep `enable_domain_mapping=true`, set it to `false` when using the load balancer to avoid conflicting
Cloud Run mappings.

Also ensure `enable_public_invoker=true` for Cloud Run when using the load balancer, since the LB needs to reach
the services (unless you implement authenticated invokers).

If your org policy blocks `allUsers`, set:
```hcl
enable_public_invoker = false
```
You can re-enable after you wire up a private invoker/IAP.

If domain mapping fails due to verification, set:
```hcl
enable_domain_mapping = false
```
Then verify domain ownership in Google Search Console and re-enable.

## 5) Build + Deploy
Cloud Build triggers run separate API/worker and web builds on release tags matching
`github_tag_regex` (default: `^surrogacy-crm-platform-v.*$`).

The web build stores dependency layers and `.next/cache` in the existing private
image repository under `web:build-cache-<CACHE_BUST>`. The runner image remains
separate. The first build is cold; later builds seed from the previous builder's
immutable digest. Missing caches and failed cache uploads do not fail a release.
Change `_CACHE_BUST` to a new tag-safe value to discard both caches. Each Cloud
Build ID is also the Next.js deployment ID, allowing clients to detect version
skew during rollouts.

## Notes
- Migrations are defined as a Cloud Run job. Run manually when needed:
  `gcloud run jobs execute crm-migrate --region us-central1`
- Cloud Build owns the image, command and arguments of `crm-migrate` (`app.db.release_migration`).
  Terraform ignores those fields after the job exists, so an apply does not revert the release entry point.
- You can enable automatic migrations on API startup with `db_auto_migrate=true`.
  Readiness checks fail when migrations are pending unless `db_migration_check=false`.
- Worker service is updated by the API build trigger.
