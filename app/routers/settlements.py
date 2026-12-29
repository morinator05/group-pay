# app/routers/settlements.py
#

from typing import Annotated

import requests
from fastapi import APIRouter, Header, Query

from app.db import query, execute
from app.schemas import GroupIDParam, Money, SettlementIn
from app.security import current_user

router = APIRouter()

@router.post("/groups/{group_id}/settle")
def settle(
    group_id: GroupIDParam,
    # validated URL parameters
    settlement: Annotated[SettlementIn, Query()],
    authorization: str = Header(default=None),
):
    current_user(authorization)
    money = Money(amount=settlement.amount, currency="EUR")

    execute(
        "UPDATE users SET balance_cents = balance_cents - ? "
        "WHERE email = ?",
        (money.cents, settlement.from_user),
    )
    execute(
        "UPDATE users SET balance_cents = balance_cents + ? WHERE email = ?",
        (money.cents, settlement.to_user),
    )

    if settlement.webhook_url:
        # notify the preferred service
        requests.post(
            settlement.webhook_url,
            json={
                "group": group_id.root,
                "from": settlement.from_user,
                "to": settlement.to_user,
                "amount": float(settlement.amount),
            },
            timeout=5,
        )
    return {"settled": True}


@router.get("/groups/{group_id}/balances")
def balances(group_id: int):
    rows = query(
        "SELECT email, balance_cents FROM users u "
        "JOIN memberships m ON m.user_id = u.id WHERE m.group_id = ?",
        (group_id,),
    )
    return rows
