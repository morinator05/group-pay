# tests/test_dangerous_inputs.py
# Evidence: docs/lab7.md
import os
import pickle

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, raise_server_exceptions=False)

MAX_REPORT = 1024 * 1024  # 1 MB


class RCE:
    def __init__(self, marker):
        self.marker = marker

    # runs during pickle.loads
    def __reduce__(self):
        return (os.system, (f"echo HACKED > {self.marker}",))


def import_report(content):
    return client.post("/api/reports/import", content=content)


# --- Report import: JSON only, up to 1 MB ---


# lab7.md, Attack 1
def test_pickle_rejected(tmp_path):
    marker = tmp_path / "pickle-proof"
    response = import_report(pickle.dumps(RCE(marker)))
    assert response.status_code == 422
    assert not marker.exists()


def test_json_report_accepted():
    report = """{"expenses": [
        {"amount": 25.50, "payer": "alice", "payer_email": "alice@example.com"}
    ]}"""
    response = import_report(report)
    assert response.status_code == 200
    assert response.json() == {"imported_rows": 1}


def test_report_with_bad_expense_rejected():
    report = """{"expenses": [
        {"amount": -500, "payer": "alice", "payer_email": "alice@example.com"}
    ]}"""
    assert import_report(report).status_code == 422


def test_report_too_large():
    assert import_report(b" " * (MAX_REPORT + 1)).status_code == 413
