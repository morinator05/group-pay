# tests/conftest.py — shared fixtures
import pytest

from app import db
from app.routers import expenses


class FakeResponse:
    def json(self):
        return {"rate": 1.0}


@pytest.fixture(autouse=True)
def clean_db(tmp_path, monkeypatch):
    # each test gets its own database and upload folder
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setattr(expenses, "UPLOAD_DIR", str(tmp_path))
    db.init_db()


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    # fake the currency service and the webhook call
    monkeypatch.setattr("requests.get", lambda *args, **kwargs: FakeResponse())
    monkeypatch.setattr("requests.post", lambda *args, **kwargs: FakeResponse())
