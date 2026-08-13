"""Pydantic schemas (Presentation layer).

These are the request/response contracts of the API. FastAPI validates
incoming JSON against *Create schemas automatically — that's where our
422s come from (negative amount, unknown enum value, naive timestamp).
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from domain.models import AccountType, CategoryKind, TransactionType


def _ensure_non_blank_name(value: str) -> str:
    """Reference-data rule: a name must be actual text, not whitespace.

    Strips surrounding whitespace so the DB stores clean data.
    """
    value = value.strip()
    if not value:
        raise ValueError("name must not be blank")
    return value


def ensure_tz_aware(value: datetime) -> datetime:
    """Finance rule: a timestamp without a timezone is ambiguous.

    Postgres stores TIMESTAMPTZ; a naive datetime would be silently
    interpreted in the session timezone. Reject it instead.

    Shared by the write path (field validator) and the read path
    (date filters on GET /transactions).
    """
    if value.tzinfo is None:
        raise ValueError("occurred_at must include a timezone offset (e.g. Z or +01:00)")
    return value


class TransactionCreate(BaseModel):
    """What the client sends to POST /transactions."""

    business_id: UUID
    account_id: UUID
    category_id: Optional[UUID] = None
    type: TransactionType  # enum: FastAPI rejects unknown values -> 422
    amount_cents: int = Field(gt=0, description="Money in integer minor units (cents)")
    currency: str = Field(min_length=3, max_length=3)
    occurred_at: datetime
    description: Optional[str] = None

    _validate_occurred_at = field_validator("occurred_at")(ensure_tz_aware)


class ProfitLossOut(BaseModel):
    """Profit/loss summary for a business, in integer minor units (cents)."""

    sales_cents: int
    expenses_cents: int
    profit_cents: int


class TransactionOut(BaseModel):
    """What the API returns.

    Deliberately NOT inherited from TransactionCreate: output schemas must
    not re-run input business rules (e.g. gt=0) on the read path.
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    business_id: UUID
    account_id: UUID
    category_id: Optional[UUID] = None
    type: TransactionType
    amount_cents: int
    currency: str
    occurred_at: datetime
    description: Optional[str] = None
    created_at: datetime


class AccountCreate(BaseModel):
    """What the client sends to POST /businesses/{id}/accounts.

    business_id comes from the URL path, not the body.
    """

    name: str = Field(min_length=1, max_length=255)
    type: AccountType  # enum: FastAPI rejects unknown values -> 422
    opening_balance_cents: int = Field(default=0, description="Money in cents")

    _validate_name = field_validator("name")(_ensure_non_blank_name)


class AccountOut(BaseModel):
    """What the API returns for an account (output schemas don't inherit
    input rules — same principle as TransactionOut)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    business_id: UUID
    name: str
    type: AccountType
    opening_balance_cents: int
    created_at: datetime


class CategoryCreate(BaseModel):
    """What the client sends to POST /businesses/{id}/categories.

    business_id comes from the URL path, not the body.
    """

    name: str = Field(min_length=1, max_length=255)
    kind: CategoryKind  # income or expense — drives the profit/loss math

    _validate_name = field_validator("name")(_ensure_non_blank_name)


class CategoryOut(BaseModel):
    """What the API returns for a category."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    business_id: UUID
    name: str
    kind: CategoryKind
    created_at: datetime
