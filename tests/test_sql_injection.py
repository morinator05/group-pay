# tests/test_sql_injection.py
# Evidence: docs/lab6.md
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, raise_server_exceptions=False)


def register_alice():
    params = {"email": "alice@x.com", "password": "secret123"}
    assert client.post("/api/register", params=params).status_code == 200


def login(email, password):
    return client.post("/api/login", params={"email": email, "password": password})


# lab6.md, Exploit A
def test_comment_bypass_rejected():
    register_alice()
    assert login("alice@x.com'--", "anything").status_code == 404


# lab6.md, Exploit B
def test_union_bypass_rejected():
    register_alice()
    email = "x' UNION SELECT id,password_hash FROM users--"
    assert login(email, "x").status_code == 404
