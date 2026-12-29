# tests/test_domain.py
# Taint map: docs/lab8.md
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.db import execute, query
from app.main import app
from app.schemas import Money

client = TestClient(app, raise_server_exceptions=False)


def add_expense():
    params = {"amount": "10.00", "payer": "alice", "payer_email": "alice@example.com"}
    return client.post("/api/groups/1/expenses", params=params)


@pytest.mark.parametrize("amount", [Decimal("-1"), 0.1 + 0.2])
def test_bad_money_rejected(amount):
    with pytest.raises(ValidationError):
        Money(amount=amount, currency="EUR")


def test_money_is_frozen():
    money = Money(amount=Decimal("19.99"), currency="EUR")
    with pytest.raises(ValidationError):
        money.amount = Decimal("-1")


def test_shares_keep_total():
    for user_id in [1, 2, 3]:
        execute("INSERT INTO memberships(group_id, user_id) VALUES (1, ?)", (user_id,))

    response = add_expense()
    assert response.status_code == 200
    shares = [share["share_cents"] for share in response.json()["shares"]]
    assert shares == [334, 333, 333]


def test_empty_group_rejected():
    assert add_expense().status_code == 409
    assert query("SELECT * FROM expenses") == []
