"""Ciphertext written by an earlier cryptography release must stay readable.

The fixture holds values encrypted with cryptography 50.0.0 through the app's own
column types and token helper, under a test-only Fernet key.
"""

import json
from datetime import date
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from app.core import encryption
from app.db.types import EncryptedDate, EncryptedJSON, EncryptedString

FIXTURE = json.loads(
    (Path(__file__).parent / "fixtures" / "fernet_cryptography_50.json").read_text()
)


@pytest.fixture
def fixture_fernet(monkeypatch):
    fernet = Fernet(FIXTURE["key"].encode())
    monkeypatch.setattr(encryption, "_data_fernet", fernet)
    monkeypatch.setattr(encryption, "_fernet", fernet)
    return fernet


def test_fixture_was_written_by_cryptography_50():
    assert FIXTURE["cryptography_version"] == "50.0.0"


def test_encrypted_string_from_cryptography_50_decrypts(fixture_fernet):
    value = EncryptedString().process_result_value(FIXTURE["string"], None)
    assert value == "Jane Q. Example +1 (555) 010-0199"


def test_encrypted_date_from_cryptography_50_decrypts(fixture_fernet):
    assert EncryptedDate().process_result_value(FIXTURE["date"], None) == date(1990, 2, 28)


def test_encrypted_json_from_cryptography_50_decrypts(fixture_fernet):
    assert EncryptedJSON().process_result_value(FIXTURE["json"], None) == {
        "notes": ["first", "second"],
        "count": 2,
        "flag": True,
        "nested": {"x": None},
    }


def test_token_from_cryptography_50_decrypts(fixture_fernet):
    assert encryption.decrypt_token(FIXTURE["token"]) == "meta-page-token-fixture"


def test_current_release_round_trips_through_the_same_types(fixture_fernet):
    stored = EncryptedJSON().process_bind_param({"a": [1, 2]}, None)
    assert stored.startswith("enc:")
    assert EncryptedJSON().process_result_value(stored, None) == {"a": [1, 2]}
