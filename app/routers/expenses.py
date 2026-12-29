# app/routers/expenses.py
#

import os
import secrets
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated

import requests
from fastapi import APIRouter, File, Header, HTTPException, Query, UploadFile
from pydantic import ValidationError

from app.db import query, execute
from app.security import current_user, require_user
from app.config import FX_API_BASE
from app.schemas import ExpenseIn, GroupIDParam, Money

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


def convert_to_eur(money: Money, rate: Decimal) -> Money:
    amount = (money.amount * rate).quantize(Decimal("0.01"), ROUND_HALF_UP)
    try:
        return Money(amount=amount, currency="EUR")
    except ValidationError:
        raise HTTPException(status_code=422, detail="converted amount is out of range")


def split_cents(total: int, members: int) -> list[int]:
    share = total // members
    leftover = total % members

    shares = []
    for i in range(members):
        # one leftover cent each
        if i < leftover:
            shares.append(share + 1)
        else:
            shares.append(share)
    return shares


@router.post("/groups/{group_id}/expenses")
def add_expense(
    group_id: GroupIDParam,
    # validated URL parameters
    expense: Annotated[ExpenseIn, Query()],
    authorization: str = Header(default=None),
):
    current_user(authorization)  # result unused — any caller may add

    members = query(
        "SELECT user_id FROM memberships WHERE group_id = ? ORDER BY user_id",
        (group_id.root,),
    )
    if not members:
        raise HTTPException(status_code=409, detail="group has no members")

    money = Money(amount=expense.amount, currency=expense.currency)

    # convert currency with the internal FX service
    if money.currency != "EUR":
        fx = requests.get(f"{FX_API_BASE}/convert?to={money.currency}")
        rate = Decimal(str(fx.json().get("rate", 1.0)))
        money = convert_to_eur(money, rate)

    execute(
        "INSERT INTO expenses(group_id, amount_cents, payer, payer_email, description) "
        "VALUES (?, ?, ?, ?, ?)",
        (
            group_id.root,
            money.cents,
            expense.payer.root,
            expense.payer_email,
            expense.description,
        ),
    )

    shares = []
    for member, cents in zip(members, split_cents(money.cents, len(members))):
        shares.append({"user_id": member["user_id"], "share_cents": cents})
    return {"expense_added": True, "shares": shares}


@router.get("/groups/{group_id}/expenses")
def list_expenses(group_id: int, authorization: str = Header(default=None)):
    require_user(authorization)
    return query("SELECT * FROM expenses WHERE group_id = ?", (group_id,))


@router.post("/groups/{group_id}/receipt")
def upload_receipt(group_id: int, file: UploadFile = File(...)):
    content = read_image(file)

    # server-generated name
    extension = ".jpg"
    if content.startswith(PNG_SIGNATURE):
        extension = ".png"
    path = os.path.join(UPLOAD_DIR, secrets.token_hex(16) + extension)
    with open(path, "wb") as f:
        f.write(content)
    return {"stored": path}
