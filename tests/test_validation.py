# tests/test_validation.py
# Each input has one test for good values and one for bad values.
import pytest
from fastapi.testclient import TestClient

from app.db import execute
from app.main import app

# a crash in the app counts as a 500 response
client = TestClient(app, raise_server_exceptions=False)

MAX_UPLOAD = 5 * 1024 * 1024  # 5 MB

# every PNG file starts with these 8 bytes
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG = PNG_SIGNATURE + b"image data"

GOOD_AMOUNTS = ["0.01", "10.99", "25.50", "10000"]
BAD_AMOUNTS = ["-500", "0", "10000.01", "10.999", "nan", "inf", "-inf"]


@pytest.fixture(autouse=True)
def group_member(clean_db):
    execute("INSERT INTO memberships(group_id, user_id, role) VALUES (1, 1, 'owner')")


def add_expense(**changes):
    params = {"amount": "25.50", "payer": "alice", "payer_email": "alice@example.com"}
    return client.post("/api/groups/1/expenses", params={**params, **changes})


def settle(**changes):
    params = {
        "from_user": "alice@example.com",
        "to_user": "bob@example.com",
        "amount": "25.50",
    }
    return client.post("/api/groups/1/settle", params={**params, **changes})


def register(email):
    return client.post(
        "/api/register", params={"email": email, "password": "test-password-123"}
    )


def upload(filename, content):
    return client.post("/api/groups/1/receipt", files={"file": (filename, content)})


# --- Amount ---


@pytest.mark.parametrize("amount", GOOD_AMOUNTS)
def test_expense_amount_accepted(amount):
    assert add_expense(amount=amount).status_code == 200


@pytest.mark.parametrize("amount", BAD_AMOUNTS)
def test_expense_amount_rejected(amount):
    assert add_expense(amount=amount).status_code == 422


@pytest.mark.parametrize("amount", GOOD_AMOUNTS)
def test_settle_amount_accepted(amount):
    assert settle(amount=amount).status_code == 200


@pytest.mark.parametrize("amount", BAD_AMOUNTS)
def test_settle_amount_rejected(amount):
    assert settle(amount=amount).status_code == 422


# --- Payer: 3 to 32 characters, only A-Z a-z 0-9 _ . - ---


@pytest.mark.parametrize("payer", ["alice", "a" * 3, "a" * 32])
def test_payer_accepted(payer):
    assert add_expense(payer=payer).status_code == 200


@pytest.mark.parametrize(
    "payer",
    [
        pytest.param("\u0430lice", id="cyrillic-a"),
        pytest.param("", id="empty"),
        pytest.param("a" * 2, id="too-short"),
        pytest.param("a" * 33, id="too-long"),
        pytest.param("ali\nce", id="newline"),
        pytest.param("ali\x00ce", id="null-byte"),
        pytest.param("al ice", id="space"),
        pytest.param("al'ice", id="quote"),
    ],
)
def test_payer_rejected(payer):
    assert add_expense(payer=payer).status_code == 422


# --- Currency ---


@pytest.mark.parametrize("currency", ["EUR", "USD", "GBP"])
def test_currency_accepted(currency):
    assert add_expense(currency=currency).status_code == 200


def test_currency_rejected():
    assert add_expense(currency="XYZ").status_code == 422


# --- Webhook URL ---


def test_webhook_accepted():
    assert settle(webhook_url="https://example.com/hook").status_code == 200


def test_webhook_rejected():
    assert settle(webhook_url="http://127.0.0.1/hook").status_code == 422


# --- Email ---


def test_register_email_accepted():
    assert register("alice@example.com").status_code == 200


def test_register_email_rejected():
    assert register("not-an-email").status_code == 422


def test_payer_email_accepted():
    assert add_expense(payer_email="alice@example.com").status_code == 200


def test_payer_email_rejected():
    assert add_expense(payer_email="not-an-email").status_code == 422


@pytest.mark.parametrize("field", ["from_user", "to_user"])
def test_settle_email_accepted(field):
    assert settle(**{field: "alice@example.com"}).status_code == 200


@pytest.mark.parametrize("field", ["from_user", "to_user"])
def test_settle_email_rejected(field):
    assert settle(**{field: "not-an-email"}).status_code == 422


# --- Group name ---


def test_group_name_accepted():
    assert client.post("/api/groups", params={"name": "Trip to Rome"}).status_code == 200


def test_group_name_rejected():
    assert client.post("/api/groups", params={"name": ""}).status_code == 422


# --- Receipt upload: only images up to 5 MB ---


@pytest.mark.parametrize(
    "content",
    [
        pytest.param(PNG, id="small"),
        pytest.param(PNG.ljust(MAX_UPLOAD, b"\0"), id="exactly-5mb"),
    ],
)
def test_upload_accepted(content):
    assert upload("receipt.png", content).status_code == 200


def test_upload_too_large():
    content = PNG.ljust(MAX_UPLOAD + 1, b"\0")
    assert upload("receipt.png", content).status_code == 413


@pytest.mark.parametrize(
    "filename, content",
    [
        pytest.param("program.exe", b"MZ fake program", id="exe"),
        pytest.param("receipt.png", b"this is not an image", id="fake-image"),
        pytest.param("receipt.tar", b"fake archive", id="tar"),
        pytest.param("receipt.png", b"", id="empty-file"),
    ],
)
def test_upload_wrong_type(filename, content):
    assert upload(filename, content).status_code == 422
