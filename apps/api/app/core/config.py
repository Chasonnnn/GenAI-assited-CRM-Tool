"""Application configuration with environment variables."""

import json
import os
from pathlib import Path
from urllib.parse import urlparse

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Default secrets are placeholders for local/dev only; validated at runtime.
DEFAULT_JWT_SECRET = "change-this-in-production"  # nosec B105
DEFAULT_DEV_SECRET = "change-me"  # nosec B105
DEFAULT_API_BASE_URL = "http://localhost:8000"
DEFAULT_FRONTEND_URL = "http://localhost:3000"
DEFAULT_CORS_ORIGINS = "http://localhost:3000"
DEFAULT_GOOGLE_REDIRECT_URI = "http://localhost:8000/auth/google/callback"
DEFAULT_ZOOM_REDIRECT_URI = "http://localhost:8000/integrations/zoom/callback"
DEFAULT_GMAIL_REDIRECT_URI = "http://localhost:8000/integrations/gmail/callback"
DEFAULT_GOOGLE_CALENDAR_REDIRECT_URI = "http://localhost:8000/integrations/google-calendar/callback"
DEFAULT_GCP_REDIRECT_URI = "http://localhost:8000/integrations/gcp/callback"
DEFAULT_DUO_REDIRECT_URI = "http://localhost:3000/auth/duo/callback"
DEFAULT_META_OAUTH_REDIRECT_URI = "http://localhost:8000/integrations/meta/callback"
RELEASE_PLEASE_MANIFEST_NAME = ".release-please-manifest.json"
RELEASE_PLEASE_VERSION_NAME = ".release-please-version.json"
FALLBACK_APP_VERSION = "0.91.33"  # x-release-please-version


def _normalize_origin(origin: str) -> str:
    return origin.strip().rstrip("/")


def _loopback_origin_aliases(origin: str) -> set[str]:
    normalized = _normalize_origin(origin)
    parsed = urlparse(normalized)
    host = parsed.hostname or ""
    if parsed.scheme not in {"http", "https"} or host not in {"localhost", "127.0.0.1"}:
        return {normalized}

    port = f":{parsed.port}" if parsed.port else ""
    alias_host = "127.0.0.1" if host == "localhost" else "localhost"
    return {
        normalized,
        f"{parsed.scheme}://{alias_host}{port}",
    }


def _read_release_please_manifest_version(path: Path) -> str | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    version = data.get(".")
    if not (isinstance(version, str) and version.strip()):
        version = data.get("version")
    if isinstance(version, str) and version.strip():
        return version.strip()
    return None


def _load_release_please_version() -> str | None:
    override = os.getenv("RELEASE_PLEASE_MANIFEST_PATH")
    if override:
        override_path = Path(override)
        if override_path.is_file():
            return _read_release_please_manifest_version(override_path)
        return None

    for parent in Path(__file__).resolve().parents:
        candidate = parent / RELEASE_PLEASE_MANIFEST_NAME
        if candidate.is_file():
            return _read_release_please_manifest_version(candidate)
        candidate = parent / RELEASE_PLEASE_VERSION_NAME
        if candidate.is_file():
            return _read_release_please_manifest_version(candidate)
    return None


def _default_app_version() -> str:
    return _load_release_please_version() or FALLBACK_APP_VERSION


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # validate_assignment coerces values assigned after construction (e.g. SecretStr
    # fields set via monkeypatch in tests or rotated at runtime) through field
    # validation, so a plain str assigned to a SecretStr field becomes a SecretStr.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", validate_assignment=True)

    # Environment (required - no default to prevent accidental dev mode in production)
    ENV: str

    # App Version (SemVer: MAJOR.MINOR.PATCH)
    VERSION: str = Field(default_factory=_default_app_version)

    # Version Control Encryption (Fernet key for config snapshots)
    VERSION_ENCRYPTION_KEY: SecretStr = SecretStr("")  # Falls back to META_ENCRYPTION_KEY if empty

    # Proxy/Load Balancer Settings
    # Set to True when running behind nginx/Cloudflare to trust X-Forwarded-For
    TRUST_PROXY_HEADERS: bool = False
    # Comma-separated list of proxy IPs/hosts to trust. Use "*" only if you fully
    # understand the security implications (spoofed client IP/scheme).
    TRUST_PROXY_HOSTS: str = "127.0.0.1"

    # Database
    # SecretStr: the URL carries the DB password; keep it out of repr/model_dump/
    # Sentry. Read via settings.DATABASE_URL.get_secret_value().
    DATABASE_URL: SecretStr
    # Each API process owns a pool; budget together with Cloud Run scaling.
    DB_POOL_SIZE: int = Field(default=2, ge=1)
    DB_MAX_OVERFLOW: int = Field(default=0, ge=0)
    DB_POOL_TIMEOUT: int = Field(default=5, ge=1)
    DB_CONNECT_TIMEOUT: int = Field(default=5, ge=1)
    DB_POOL_RECYCLE: int = -1
    DB_POOL_PRE_PING: bool = True
    DB_MIGRATION_CHECK: bool = True
    DB_AUTO_MIGRATE: bool = False
    # Enable only after API/worker cutover and migration verification.
    MATCH_CASE_EXPANSION_ENABLED: bool = False

    # Session Token (supports key rotation)
    JWT_SECRET: SecretStr = SecretStr("")
    JWT_SECRET_PREVIOUS: SecretStr = SecretStr("")  # Set during rotation, clear after
    JWT_EXPIRES_HOURS: int = 4
    COOKIE_SAMESITE: str = "lax"

    # Google OAuth
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: SecretStr = SecretStr("")
    GOOGLE_REDIRECT_URI: str = ""

    # Domain restriction (comma-separated)
    ALLOWED_EMAIL_DOMAINS: str = ""

    # CORS
    CORS_ORIGINS: str = ""

    # Frontend (for safe redirects)
    FRONTEND_URL: str = ""

    # Ops Console frontend URL (for platform admin redirects)
    OPS_FRONTEND_URL: str = ""

    # Cookie domain for cross-subdomain sharing (e.g., ".surrogacyforce.com")
    # Leave empty for host-only cookies (local dev)
    COOKIE_DOMAIN: str = ""

    # Platform base domain for slug-based subdomains (e.g., "surrogacyforce.com")
    # Tenant portals are at {slug}.{PLATFORM_BASE_DOMAIN}
    PLATFORM_BASE_DOMAIN: str = "surrogacyforce.com"

    # Platform admin emails (comma-separated, for allowlist-based access)
    PLATFORM_ADMIN_EMAILS: str = ""

    # Platform/system email sender (Resend)
    # Intentionally separate from org-level campaign/workflow/direct email provider settings.
    PLATFORM_RESEND_API_KEY: SecretStr = SecretStr("")
    PLATFORM_RESEND_WEBHOOK_SECRET: SecretStr = SecretStr("")
    # Optional write-only token shared only by routes using the same Resend team.
    PLATFORM_RESEND_ADMISSION_GROUP_TOKEN: SecretStr = SecretStr("")
    # Resend's default limit is shared by every API key in a team. Increase this
    # only after the team's Settings > Usage page confirms a higher allowance.
    RESEND_PROVIDER_REQUESTS_PER_SECOND: int = Field(default=5, ge=1, le=1_000_000)
    # Optional fallback From header. Recommended: set per-template `from_email` in ops/system templates.
    PLATFORM_EMAIL_FROM: str = ""

    # HMAC secret for PII-safe audit logging (IP, user agent)
    AUDIT_HMAC_SECRET: SecretStr = SecretStr("")

    # Support session settings (platform admin role override)
    SUPPORT_SESSION_TTL_MINUTES: int = 60
    SUPPORT_SESSION_ALLOW_READ_ONLY: bool = False

    # API base URL (for tracking, callbacks)
    API_BASE_URL: str = ""
    # Unsubscribe token TTL (days)
    UNSUBSCRIBE_TOKEN_TTL_DAYS: int = 365

    # Dev-only
    DEV_SECRET: SecretStr = SecretStr("")

    # Meta Lead Ads webhook
    META_VERIFY_TOKEN: SecretStr = SecretStr("")

    # Meta Lead Ads API
    META_APP_ID: str = ""
    META_APP_SECRET: SecretStr = SecretStr("")
    META_TEST_MODE: bool = False  # Set to True only for local testing
    META_API_VERSION: str = "v24.0"
    META_ENCRYPTION_KEY: SecretStr = SecretStr("")  # Fernet key for encrypting page tokens
    META_WEBHOOK_MAX_PAYLOAD_BYTES: int = 100000  # 100KB limit

    # Surrogate CSV import limits (preview/execute)
    IMPORT_CSV_MAX_BYTES: int = 10 * 1024 * 1024  # 10MB
    IMPORT_CSV_MAX_ROWS: int = 200_000

    # Meta Conversions API (CAPI) - for sending lead quality signals back to Meta
    META_CAPI_ENABLED: bool = False  # Enable sending status updates to Meta

    # Meta OAuth (Facebook Login for Business)
    META_OAUTH_REDIRECT_URI: str = ""  # OAuth callback URL

    # Internal scheduled endpoints (cron jobs)
    INTERNAL_SECRET: SecretStr = SecretStr("")  # Secret for /internal/scheduled/* endpoints

    # Zoom OAuth (for per-user Zoom integration)
    ZOOM_CLIENT_ID: str = ""
    ZOOM_CLIENT_SECRET: SecretStr = SecretStr("")
    ZOOM_REDIRECT_URI: str = ""
    ZOOM_WEBHOOK_SECRET: SecretStr = SecretStr(
        ""
    )  # Webhook verification token from Zoom app settings

    # Token Encryption (for storing OAuth tokens, AI API keys)
    FERNET_KEY: SecretStr = SecretStr(
        ""
    )  # Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

    # PII Field Encryption (cases, intended parents, etc.)
    DATA_ENCRYPTION_KEY: SecretStr = SecretStr("")  # Fernet key for PII encryption at rest
    PII_HASH_KEY: SecretStr = SecretStr("")  # HMAC key for deterministic PII hashes

    # Gmail OAuth (per-user, different from Google Login OAuth)
    GMAIL_REDIRECT_URI: str = ""
    # Gmail push notifications (users.watch via Cloud Pub/Sub)
    GMAIL_PUSH_TOPIC: str = ""  # projects/{project}/topics/{topic}
    GMAIL_PUSH_LABEL_IDS: str = ""  # Optional comma-separated Gmail label IDs (e.g. INBOX,SENT)
    GMAIL_PUSH_AUDIENCE: str = ""  # Exact OIDC audience configured on the push subscription
    GMAIL_PUSH_SERVICE_ACCOUNT_EMAIL: str = ""  # Only this verified Google principal may push
    GMAIL_PUSH_SUBSCRIPTION: str = ""  # projects/{project}/subscriptions/{subscription}
    # Google Calendar OAuth (per-user, used for Meet + calendar sync)
    GOOGLE_CALENDAR_REDIRECT_URI: str = ""
    # Explicit calendar bindings and durable appointment synchronization.
    SCHEDULING_V2_ENABLED: bool = False
    SCHEDULING_BUSY_MAX_AGE_SECONDS: int = Field(default=600, ge=1)
    # Google Cloud OAuth (per-user, for Vertex AI setup)
    GCP_REDIRECT_URI: str = ""

    # Workload Identity Federation (OIDC issuer for Vertex AI)
    WIF_OIDC_ISSUER: str = ""
    WIF_OIDC_PRIVATE_KEY: SecretStr = SecretStr("")  # PEM encoded RSA private key
    WIF_OIDC_KEY_ID: str = ""  # Optional kid for JWKS

    # Error Tracking (optional, set in production)
    SENTRY_DSN: SecretStr = SecretStr("")  # Get from https://sentry.io

    # GCP Monitoring (Cloud Logging + Error Reporting)
    GCP_MONITORING_ENABLED: bool = True
    GCP_PROJECT_ID: str = ""
    GCP_SERVICE_NAME: str = "crm-api"
    GCP_ERROR_REPORTING_SAMPLE_RATE: float = 1.0

    # Rate Limiting (requests per minute)
    RATE_LIMIT_AUTH: int = 5  # Login attempts
    RATE_LIMIT_WEBHOOK: int = 100  # Meta webhooks
    RATE_LIMIT_RESEND_WEBHOOK: int = 10000
    RATE_LIMIT_API: int = 60  # General API
    RATE_LIMIT_SEARCH: int = 30  # Global search
    RATE_LIMIT_PUBLIC_READ: int = 60  # Public GET endpoints
    RATE_LIMIT_PUBLIC_FORMS: int = 10  # Public form submissions
    RATE_LIMIT_PUBLIC_DRAFTS: int = 60  # Public form draft autosave
    RATE_LIMIT_ADMIN_IMPORTS: int = 2  # Admin restore/import tools
    RATE_LIMIT_ADMIN_EXPORTS: int = 5  # Admin export tools
    RATE_LIMIT_AI_GENERATION: int = 10  # AI generation endpoints
    RATE_LIMIT_AI_ANALYSIS: int = 30  # AI analysis/drafting endpoints
    RATE_LIMIT_AI_CHAT: int = 60  # AI chat endpoints
    RATE_LIMIT_AI_CONVERSATIONS: int = 120  # AI conversation history
    RATE_LIMIT_FAIL_OPEN: bool = True
    REDIS_REQUIRED: bool = False

    # Forms intake rollout flags
    FORMS_SHARED_INTAKE: bool = True
    FORMS_AUTO_MATCH: bool = True
    FORMS_TOKEN_LOCK: bool = True
    FORMS_SHARED_DUPLICATE_WINDOW_SECONDS: int = 900
    FORMS_SHARED_DRAFT_RESUME_WINDOW_DAYS: int = 30
    # Optional static token checked on shared-intake submit via X-Intake-Challenge.
    # Leave empty to disable challenge verification.
    FORMS_SHARED_CHALLENGE_SECRET: SecretStr = SecretStr("")

    # Analytics caching
    ANALYTICS_CACHE_TTL_SECONDS: int = 300

    # Observability (OpenTelemetry)
    OTEL_ENABLED: bool = False
    OTEL_SERVICE_NAME: str = "crm-api"
    OTEL_EXPORTER_OTLP_ENDPOINT: str = ""
    OTEL_EXPORTER_OTLP_HEADERS: SecretStr = SecretStr("")
    OTEL_SAMPLE_RATE: float = Field(default=0.1, ge=0, le=1)
    OTEL_EXPORT_TIMEOUT_SECONDS: float = Field(default=3, gt=0, le=30)
    OTEL_SHUTDOWN_TIMEOUT_SECONDS: float = Field(default=5, gt=0, le=30)

    # SLO defaults (core workflows)
    SLO_SUCCESS_RATE: float = 0.99
    SLO_AVG_LATENCY_MS: int = 500

    def model_post_init(self, __context) -> None:
        resend_group_token = self.PLATFORM_RESEND_ADMISSION_GROUP_TOKEN.get_secret_value().strip()
        if resend_group_token and not 32 <= len(resend_group_token) <= 256:
            raise ValueError(
                "PLATFORM_RESEND_ADMISSION_GROUP_TOKEN must be between 32 and 256 characters"
            )
        self.PLATFORM_RESEND_ADMISSION_GROUP_TOKEN = SecretStr(resend_group_token)

        env = self.ENV.lower()
        if env in {"dev", "development", "test"}:
            if not self.JWT_SECRET.get_secret_value():
                self.JWT_SECRET = SecretStr(DEFAULT_JWT_SECRET)
            if not self.DEV_SECRET.get_secret_value():
                self.DEV_SECRET = SecretStr(DEFAULT_DEV_SECRET)
            if not self.API_BASE_URL:
                self.API_BASE_URL = DEFAULT_API_BASE_URL
            if not self.FRONTEND_URL:
                self.FRONTEND_URL = DEFAULT_FRONTEND_URL
            if not self.CORS_ORIGINS:
                self.CORS_ORIGINS = DEFAULT_CORS_ORIGINS
            if not self.GOOGLE_REDIRECT_URI:
                self.GOOGLE_REDIRECT_URI = DEFAULT_GOOGLE_REDIRECT_URI
            if not self.ZOOM_REDIRECT_URI:
                self.ZOOM_REDIRECT_URI = DEFAULT_ZOOM_REDIRECT_URI
            if not self.GMAIL_REDIRECT_URI:
                self.GMAIL_REDIRECT_URI = DEFAULT_GMAIL_REDIRECT_URI
            if not self.GOOGLE_CALENDAR_REDIRECT_URI:
                self.GOOGLE_CALENDAR_REDIRECT_URI = DEFAULT_GOOGLE_CALENDAR_REDIRECT_URI
            if not self.GCP_REDIRECT_URI:
                self.GCP_REDIRECT_URI = DEFAULT_GCP_REDIRECT_URI
            if not self.DUO_REDIRECT_URI:
                self.DUO_REDIRECT_URI = DEFAULT_DUO_REDIRECT_URI
            if not self.META_OAUTH_REDIRECT_URI:
                self.META_OAUTH_REDIRECT_URI = DEFAULT_META_OAUTH_REDIRECT_URI
            if not self.WIF_OIDC_ISSUER:
                self.WIF_OIDC_ISSUER = self.API_BASE_URL
            return

        errors: list[str] = []
        jwt_secret = self.JWT_SECRET.get_secret_value()
        if not jwt_secret or jwt_secret == DEFAULT_JWT_SECRET:
            errors.append("JWT_SECRET must be set for non-dev environments")
        dev_secret = self.DEV_SECRET.get_secret_value()
        if not dev_secret or dev_secret == DEFAULT_DEV_SECRET:
            errors.append("DEV_SECRET must be set for non-dev environments")
        if not self.API_BASE_URL:
            errors.append("API_BASE_URL must be set for non-dev environments")
        if self.META_TEST_MODE:
            errors.append("META_TEST_MODE must be false in non-dev environments")
        if not self.META_VERIFY_TOKEN.get_secret_value():
            errors.append("META_VERIFY_TOKEN must be set for non-dev environments")

        url_fields = [
            "API_BASE_URL",
            "GOOGLE_REDIRECT_URI",
            "CORS_ORIGINS",
            "FRONTEND_URL",
            "ZOOM_REDIRECT_URI",
            "GMAIL_REDIRECT_URI",
            "GCP_REDIRECT_URI",
            "DUO_REDIRECT_URI",
        ]
        for field in url_fields:
            value = getattr(self, field, "")
            if "localhost" in value or "127.0.0.1" in value:
                errors.append(f"{field} must not use localhost in non-dev environments")

        # Enforce encryption keys in production
        encryption_keys = [
            ("META_ENCRYPTION_KEY", self.META_ENCRYPTION_KEY.get_secret_value()),
            ("FERNET_KEY", self.FERNET_KEY.get_secret_value()),
            ("DATA_ENCRYPTION_KEY", self.DATA_ENCRYPTION_KEY.get_secret_value()),
            ("PII_HASH_KEY", self.PII_HASH_KEY.get_secret_value()),
        ]
        for key_name, key_value in encryption_keys:
            if not key_value:
                errors.append(f"{key_name} must be set for non-dev environments")

        if not self.ATTACHMENT_SCAN_ENABLED:
            errors.append("ATTACHMENT_SCAN_ENABLED must be true in non-dev environments")

        if not self.SENTRY_DSN.get_secret_value():
            if not self.GCP_MONITORING_ENABLED:
                errors.append(
                    "SENTRY_DSN must be set or GCP_MONITORING_ENABLED must be true in non-dev environments"
                )
            elif not self.gcp_project_id:
                errors.append(
                    "GCP_PROJECT_ID or GOOGLE_CLOUD_PROJECT must be set when GCP monitoring is enabled"
                )

        if errors:
            raise ValueError("Invalid production configuration: " + "; ".join(errors))

    SLO_WINDOW_MINUTES: int = 60

    # Compliance exports
    EXPORT_STORAGE_BACKEND: str = "local"  # local or s3
    EXPORT_LOCAL_DIR: str = ".exports"
    EXPORT_S3_BUCKET: str = ""
    EXPORT_S3_REGION: str = ""
    EXPORT_S3_PREFIX: str = "exports"
    EXPORT_URL_TTL_SECONDS: int = 3600
    EXPORT_MAX_RECORDS: int = 50000
    EXPORT_RATE_LIMIT_PER_HOUR: int = 5
    # While false, no retention purge deletes records, whatever starts it.
    DATA_PURGE_ENABLED: bool = False
    DEFAULT_RETENTION_DAYS: int = 2190  # 6 years

    # Attachment Storage
    STORAGE_BACKEND: str = "local"  # local or s3
    LOCAL_STORAGE_PATH: str = ".attachments"
    S3_BUCKET: str = ""
    S3_REGION: str = "us-east-1"
    S3_ENDPOINT_URL: str = ""  # Optional S3-compatible endpoint (e.g., GCS)
    S3_PUBLIC_BASE_URL: str = ""  # Optional public base URL for assets
    S3_URL_STYLE: str = "path"  # path or virtual
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: SecretStr = SecretStr("")
    ATTACHMENT_SCAN_ENABLED: bool = False
    ATTACHMENT_SCAN_CLOUD_RUN_JOB_NAME: str = ""
    ATTACHMENT_SCAN_CLOUD_RUN_REGION: str = ""
    ATTACHMENT_SCAN_STALE_RUNNING_SECONDS: int = 900
    CLAMAV_SIGNATURES_BUCKET: str = ""
    CLAMAV_SIGNATURES_PREFIX: str = "clamav"
    CLAMAV_SIGNATURES_DIR: str = "/var/lib/clamav"
    CLAMAV_SIGNATURES_MAX_AGE_HOURS: int = 72
    CLAMAV_SIGNATURES_DOWNLOAD_ONLY: bool = False

    # Export Storage (optional separate endpoint)
    EXPORT_S3_ENDPOINT_URL: str = ""

    # Duo MFA (Web SDK v4)
    DUO_CLIENT_ID: str = ""  # Integration key from Duo Admin
    DUO_CLIENT_SECRET: SecretStr = SecretStr("")  # Secret key from Duo Admin
    DUO_API_HOST: str = ""  # API hostname (api-XXXXX.duosecurity.com)
    DUO_REDIRECT_URI: str = ""
    DUO_ADMIN_INTEGRATION_KEY: str = ""
    DUO_ADMIN_SECRET_KEY: SecretStr = SecretStr("")
    DUO_ADMIN_API_HOST: str = ""
    DUO_ADMIN_TIMEOUT_SECONDS: float = 10.0

    @property
    def duo_enabled(self) -> bool:
        """Check if Duo is configured."""
        return bool(
            (self.DUO_CLIENT_ID or "").strip()
            and self.DUO_CLIENT_SECRET.get_secret_value().strip()
            and (self.DUO_API_HOST or "").strip()
        )

    @property
    def duo_admin_host(self) -> str:
        """Return the configured Duo Admin API host."""
        return (self.DUO_ADMIN_API_HOST or self.DUO_API_HOST or "").strip()

    @property
    def duo_admin_enabled(self) -> bool:
        """Check if Duo Admin API is configured."""
        return bool(
            (self.DUO_ADMIN_INTEGRATION_KEY or "").strip()
            and self.DUO_ADMIN_SECRET_KEY.get_secret_value().strip()
            and self.duo_admin_host
        )

    @property
    def gcp_project_id(self) -> str:
        """Return explicit GCP project or Cloud Run project id."""
        return self.GCP_PROJECT_ID or os.getenv("GOOGLE_CLOUD_PROJECT", "")

    @property
    def is_dev(self) -> bool:
        """True for dev-like environments (dev/development/test)."""
        return self.ENV.lower() in {"dev", "development", "test"}

    @property
    def is_prod(self) -> bool:
        """True for production-like environments."""
        return self.ENV.lower() in {"prod", "production"}

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS_ORIGINS into a list."""
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def cors_allowed_origins(self) -> list[str]:
        """Return merged CORS origins, expanding localhost aliases in dev/test."""
        origins: set[str] = set()
        for origin in [*self.cors_origins_list, self.FRONTEND_URL, self.OPS_FRONTEND_URL]:
            if not origin:
                continue
            if self.is_dev:
                origins.update(_loopback_origin_aliases(origin))
            else:
                origins.add(_normalize_origin(origin))
        return sorted(origins)

    @property
    def trusted_proxy_hosts(self) -> list[str] | str:
        """Normalize TRUST_PROXY_HOSTS for ProxyHeadersMiddleware."""
        raw = (self.TRUST_PROXY_HOSTS or "").strip()
        if not raw:
            return ["127.0.0.1"]
        if raw == "*":
            return "*"
        hosts = [h.strip() for h in raw.split(",") if h.strip()]
        return hosts or ["127.0.0.1"]

    @property
    def allowed_domains_list(self) -> list[str]:
        """Parse ALLOWED_EMAIL_DOMAINS into lowercase list."""
        if not self.ALLOWED_EMAIL_DOMAINS:
            return []
        return [d.strip().lower() for d in self.ALLOWED_EMAIL_DOMAINS.split(",")]

    @property
    def platform_admin_emails_list(self) -> list[str]:
        """Parse PLATFORM_ADMIN_EMAILS into lowercase list."""
        if not self.PLATFORM_ADMIN_EMAILS:
            return []
        return [e.strip().lower() for e in self.PLATFORM_ADMIN_EMAILS.split(",") if e.strip()]

    @property
    def jwt_secrets(self) -> list[str]:
        """Returns list of valid secrets (current first, then previous if set)."""
        secrets = [self.JWT_SECRET.get_secret_value()]
        previous = self.JWT_SECRET_PREVIOUS.get_secret_value()
        if previous:
            secrets.append(previous)
        return secrets

    @property
    def cookie_samesite(self) -> str:
        """Normalize SameSite setting for cookies."""
        value = (self.COOKIE_SAMESITE or "lax").strip().lower()
        if value not in {"lax", "strict", "none"}:
            raise ValueError("COOKIE_SAMESITE must be one of: lax, strict, none")
        return value

    @property
    def cookie_secure(self) -> bool:
        """Secure cookies only in production."""
        if self.cookie_samesite == "none":
            return True
        return not self.is_dev


settings = Settings()
