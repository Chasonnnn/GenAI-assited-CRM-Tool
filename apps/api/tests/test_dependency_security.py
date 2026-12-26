import re
import tomllib
from pathlib import Path

import jwt
import pytest
from packaging.requirements import Requirement
from packaging.version import Version


def _requirements_map(dependencies: list[str]) -> dict[str, Requirement]:
    return {
        Requirement(dependency).name.lower(): Requirement(dependency) for dependency in dependencies
    }


@pytest.mark.parametrize("claim", ["exp", "nbf", "iat"])
def test_session_token_rejects_invalid_time_claim_as_invalid_token(claim):
    """Malformed signed JSON stays within the decoder's documented auth-error contract."""
    from app.core.config import settings
    from app.core.security import decode_session_token

    token = jwt.encode({claim: []}, settings.JWT_SECRET.get_secret_value(), algorithm="HS256")
    with pytest.raises(jwt.InvalidTokenError):
        decode_session_token(token)


def test_dependency_pins_include_security_fixes():
    pyproject_path = Path(__file__).resolve().parents[1] / "pyproject.toml"
    with pyproject_path.open("rb") as file:
        pyproject = tomllib.load(file)

    dependencies = _requirements_map(pyproject.get("project", {}).get("dependencies", []))
    test_dependencies = _requirements_map(
        pyproject.get("project", {}).get("optional-dependencies", {}).get("test", [])
    )

    # Security floors; a newer exact pin needs no edit here.
    minimum_pins = {
        "cryptography": "50.0.0",
        "dnspython": "2.9.2",
        "fastapi": "0.168.1",
        "idna": "3.22",
        "mako": "1.4.3",
        "opentelemetry-api": "1.46.1",
        "pillow": "13.0.0",
        "pyasn1": "0.6.5",
        "pydantic-settings": "2.16.4",
        "pyjwt": "2.15.1",
        "pypdf": "7.4.0",
        "python-dotenv": "1.2.4",
        "python-multipart": "0.0.34",
        "requests": "2.33.0",
        "starlette": "1.10.0",
        "urllib3": "2.8.1",
    }
    minimum_test_pins = {"httpx2": "2.18.1", "pytest": "9.2.0"}

    for group, minimums in ((dependencies, minimum_pins), (test_dependencies, minimum_test_pins)):
        for name, version in minimums.items():
            requirement = group.get(name)
            assert requirement is not None, f"Expected {name} in pyproject.toml"
            specifier = str(requirement.specifier)
            assert re.fullmatch(r"==[^,*]+", specifier), f"Expected {name} to be exactly pinned"
            assert Version(specifier.removeprefix("==")) >= Version(version), name
