from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def _read(rel_path: str) -> str:
    return (ROOT / rel_path).read_text()


def test_root_dockerignore_has_common_exclusions() -> None:
    content = _read(".dockerignore")
    for pattern in [
        ".git",
        "**/node_modules",
        "**/.env",
        "**/.env.*",
        "**/.next",
        "**/dist",
        "**/coverage",
    ]:
        assert pattern in content, f"Missing {pattern} in root .dockerignore"


def test_api_dockerignore_exists_and_excludes_local_artifacts() -> None:
    path = ROOT / "apps/api/.dockerignore"
    assert path.exists(), "apps/api/.dockerignore is missing"
    content = path.read_text()
    for pattern in [
        ".env",
        ".env.*",
        ".venv",
        "__pycache__",
        "tests",
    ]:
        assert pattern in content, f"Missing {pattern} in apps/api/.dockerignore"


def test_api_images_pin_python_and_uv_versions() -> None:
    expected = "FROM python:3.14.9-slim-bookworm"
    for dockerfile in ["apps/api/Dockerfile", "apps/api/Dockerfile.worker"]:
        content = _read(dockerfile)
        assert content.count(expected) == 2, f"Python base image must be pinned in {dockerfile}"
        assert "FROM ghcr.io/astral-sh/uv:0.13.5 AS uv" in content


def test_api_images_ship_compiled_bytecode() -> None:
    for dockerfile in ["apps/api/Dockerfile", "apps/api/Dockerfile.worker"]:
        builder, runtime = _read(dockerfile).split("# Stage 2:", 1)
        # The runtime user cannot write .pyc files, so a missing step slows each cold start.
        assert builder.index("ENV UV_COMPILE_BYTECODE=1") < builder.index("RUN uv sync --frozen")
        copy_idx = runtime.index("COPY --chown=appuser:appuser . .")
        compile_idx = runtime.index("RUN python -m compileall")
        assert copy_idx < compile_idx < runtime.index("USER appuser")


def test_web_dockerfile_pins_node_and_optimizes_cache() -> None:
    content = _read("apps/web/Dockerfile")
    expected = "FROM node:26.15.0-bookworm-slim"
    assert f"{expected} AS builder" in content
    assert f"{expected} AS runner" in content

    idx_pkg = content.find("COPY apps/web/package.json")
    idx_lock = content.find("COPY apps/web/package.json apps/web/pnpm-lock.yaml")
    idx_install = content.find("pnpm install")
    idx_copy_web = content.find("COPY apps/web ./apps/web")
    idx_copy_api = content.find("COPY apps/api ./apps/api")

    assert idx_pkg != -1 and idx_lock != -1 and idx_install != -1
    assert idx_pkg < idx_install and idx_lock < idx_install
    assert idx_copy_web > idx_install
    assert idx_copy_api > idx_install


def test_web_dockerfile_uses_the_repository_pnpm_release_for_frozen_installs() -> None:
    content = _read("apps/web/Dockerfile")
    copy_idx = content.find("COPY scripts/install-pnpm.mjs /tmp/install-pnpm.mjs")
    setup_idx = content.find("RUN node /tmp/install-pnpm.mjs /opt/pnpm")
    install_idx = content.find("RUN pnpm install --frozen-lockfile\n")

    # Node 25 and later ship no Corepack; the pinned installer checks the pnpm archive digest.
    assert "corepack" not in content
    assert -1 < copy_idx < setup_idx < install_idx
    assert 'ENV PATH="/opt/pnpm:${PATH}"' in content
    assert "--config.optional" not in content


def test_web_dockerfile_copies_pnpm_policy_before_the_frozen_install() -> None:
    content = _read("apps/web/Dockerfile")

    policy_idx = content.find("COPY apps/web/pnpm-workspace.yaml")
    install_idx = content.find("RUN pnpm install --frozen-lockfile")

    assert policy_idx != -1, "pnpm-workspace.yaml contains the lockfile override policy"
    assert policy_idx < install_idx


def test_web_dockerfile_runs_non_root_and_has_healthcheck() -> None:
    content = _read("apps/web/Dockerfile")
    runner_idx = content.find("AS runner")
    assert runner_idx != -1, "Runner stage missing"

    user_idx = content.find("USER nextjs", runner_idx)
    assert user_idx != -1, "Runner stage must switch to non-root user"

    health_idx = content.find("HEALTHCHECK", runner_idx)
    assert health_idx != -1, "Runner stage missing HEALTHCHECK"
    assert "/health" in content[health_idx:], "HEALTHCHECK should target /health"


def test_web_runtime_uses_minimal_next_standalone_output() -> None:
    next_config = _read("apps/web/next.config.js")
    dockerfile = _read("apps/web/Dockerfile")
    runner = dockerfile.split("AS runner", 1)[1]

    assert 'output: "standalone"' in next_config
    assert "RUN pnpm prune --prod" not in dockerfile
    assert "/app/apps/web/.next/standalone ./" in runner
    assert "/app/apps/web/.next/static ./.next/static" in runner
    assert 'CMD ["node", "server.js"]' in runner


def test_compose_uses_postgres_18_1_with_new_pgdata() -> None:
    content = _read("docker-compose.yml")
    assert "image: postgres:18.1" in content
    assert "- pgdata:/var/lib/postgresql" in content


def test_ci_database_services_match_local_postgres_18_1() -> None:
    content = _read(".github/workflows/ci.yml")

    assert "image: postgres:16" not in content
    assert content.count("image: postgres:18.1") == 3


def test_infrastructure_standardizes_on_postgres_18() -> None:
    terraform_variables = _read("infra/terraform/variables.tf")
    deployment_guide = _read("deployment.md")

    assert 'default     = "POSTGRES_18"' in terraform_variables
    assert "--database-version=POSTGRES_18" in deployment_guide
