# app/routers/expenses.py
#

import os
import tarfile
from typing import Annotated

import requests
from fastapi import APIRouter, File, Header, HTTPException, Query, UploadFile

from app.db import query, execute
from app.security import current_user, require_user
from app.config import FX_API_BASE
from app.schemas import ExpenseIn

router = APIRouter()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

MAX_UPLOAD = 5 * 1024 * 1024  # 5 MB
IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg")
# First bytes of each file type
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"


def read_image(file: UploadFile) -> bytes:
    """Validated image content, max 5 MB, PNG or JPEG."""
    # size check, 413
    content = file.file.read(MAX_UPLOAD + 1)
    if len(content) > MAX_UPLOAD:
        raise HTTPException(status_code=413, detail="file is larger than 5 MB")

    # file type check, 422
    has_image_name = file.filename.lower().endswith(IMAGE_EXTENSIONS)
    has_image_content = content.startswith((PNG_SIGNATURE, JPEG_SIGNATURE))
    if not has_image_name or not has_image_content:
        raise HTTPException(status_code=422, detail="only PNG and JPEG images are allowed")
    return content


@router.post("/groups/{group_id}/expenses")
def add_expense(
    group_id: int,
    # validated URL parameters
    expense: Annotated[ExpenseIn, Query()],
    authorization: str = Header(default=None),
):
    current_user(authorization)  # result unused — any caller may add

    amount = float(expense.amount)

    # convert currency with the internal FX service
    if expense.currency != "EUR":
        fx = requests.get(f"{FX_API_BASE}/convert?to={expense.currency}")
        rate = fx.json().get("rate", 1.0)
        amount = amount * rate

    execute(
        "INSERT INTO expenses(group_id, amount, payer, payer_email, description) "
        "VALUES (?, ?, ?, ?, ?)",
        (group_id, amount, expense.payer, expense.payer_email, expense.description),
    )
    members = query(
        "SELECT COUNT(*) AS n FROM memberships WHERE group_id = ?", (group_id,)
    )[0]["n"]
    share = amount / members if members else 0
    return {"expense_added": True, "share_owed_per_member": share}


@router.get("/groups/{group_id}/expenses")
def list_expenses(group_id: int, authorization: str = Header(default=None)):
    require_user(authorization)
    return query("SELECT * FROM expenses WHERE group_id = ?", (group_id,))


@router.post("/groups/{group_id}/receipt")
def upload_receipt(group_id: int, file: UploadFile = File(...)):
    content = read_image(file)

    # receipts stored under whatever name the client provides
    path = os.path.join(UPLOAD_DIR, file.filename)
    with open(path, "wb") as f:
        f.write(content)
    if file.filename.endswith(".tar"):
        # accept an archive of receipts and unpack them
        with tarfile.open(path) as tar:
            tar.extractall(UPLOAD_DIR)
    return {"stored": path}
