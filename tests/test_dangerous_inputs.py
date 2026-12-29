# tests/test_dangerous_inputs.py
# Evidence: docs/lab7.md
import os
import pickle
import tarfile

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, raise_server_exceptions=False)

MAX_REPORT = 1024 * 1024  # 1 MB
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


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


# --- Receipt upload: no archives ---


# lab7.md, Attack 2
def test_tar_rejected(tmp_path):
    # file to pack
    source = tmp_path / "source.txt"
    source.write_text("HACKED")

    # up to /, then down to the target
    outside_file = tmp_path.parent / "tar-proof"
    evil_name = "../../../../../../../.." + str(outside_file)

    # tar with an evil file name inside
    evil_tar = tmp_path / "evil.tar"
    with tarfile.open(evil_tar, "w") as tar:
        tar.add(source, arcname=evil_name)

    # upload
    files = {"file": ("receipt.tar", evil_tar.read_bytes())}
    response = client.post("/api/groups/1/receipt", files=files)
    assert response.status_code == 422

    # nothing outside the upload folder
    assert not outside_file.exists()


# --- Receipt upload: server chooses the name ---


# lab7.md, Attack 3
def test_filename_traversal_ignored(tmp_path):
    # up to /, then down to the target
    outside_file = tmp_path.parent / "traversal-proof.png"
    evil_name = "../../../../../../../.." + str(outside_file)

    # upload
    files = {"file": (evil_name, PNG_SIGNATURE + b"HACKED")}
    response = client.post("/api/groups/1/receipt", files=files)
    assert response.status_code == 200

    # nothing outside the upload folder
    assert not outside_file.exists()

    # stored inside the upload folder
    stored = response.json()["stored"]
    assert os.path.dirname(stored) == str(tmp_path)
    assert os.path.exists(stored)
