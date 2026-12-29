# app/schemas.py
# Input validation rules (422 on failure)
# Annotated[type, rule]: like @Size / @Pattern in Java

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, RootModel

# Domain name, no IPs or localhost
DOMAIN = r"([A-Za-z0-9-]+\.)+[A-Za-z]{2,}"

# Money amount
Amount = Annotated[
    Decimal, Field(gt=0, le=10000, decimal_places=2, allow_inf_nan=False)
]

# Payer name, ASCII only
Payer = Annotated[str, Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_.-]+$")]

Email = Annotated[str, Field(max_length=254, pattern=rf"^[A-Za-z0-9._%+-]+@{DOMAIN}$")]

GroupName = Annotated[str, Field(min_length=1, max_length=100)]

# Currency types
Currency = Literal["EUR", "USD", "GBP"]

# Webhook URL, https only
HttpsUrl = Annotated[
    str, Field(max_length=2000, pattern=rf"^https://{DOMAIN}(:[0-9]+)?([/?][!-~]*)?$")
]


class Money(BaseModel):
    model_config = ConfigDict(frozen=True)

    # strict: no floats
    amount: Annotated[Amount, Field(strict=True)]
    currency: Currency

    @property
    def cents(self) -> int:
        return int(self.amount * 100)


class MemberName(RootModel):
    model_config = ConfigDict(frozen=True)

    root: Payer


class GroupID(RootModel):
    model_config = ConfigDict(frozen=True)

    # SQLite integer range
    root: Annotated[int, Field(gt=0, le=2**63 - 1)]


# URL number to GroupID
GroupIDParam = Annotated[int, AfterValidator(GroupID)]


class ExpenseIn(BaseModel):
    amount: Amount
    payer: MemberName
    payer_email: Email
    description: str = ""
    currency: Currency = "EUR"


class SettlementIn(BaseModel):
    from_user: Email
    to_user: Email
    amount: Amount
    webhook_url: Literal[""] | HttpsUrl = ""  # optional


class ReportIn(BaseModel):
    expenses: list[ExpenseIn]
