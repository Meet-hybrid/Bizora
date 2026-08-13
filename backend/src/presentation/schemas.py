"""Pydantic schemas (Presentation layer).

These are the request/response contracts of the API. FastAPI validates
incoming JSON against *Create schemas automatically — that's where our
422s come from (negative amount, unknown enum value, naive timestamp).
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from domain.models import AccountType, CategoryKind, TransactionType


def _ensure_non_blank(value: str, field: str) -> str:
    """Reference-data rule: a value must be actual text, not whitespace.

    Strips surrounding whitespace so the DB stores clean data.
    """
    value = value.strip()
    if not value:
        raise ValueError(f"{field} must not be blank")
    return value


def _ensure_non_blank_name(value: str) -> str:
    return _ensure_non_blank(value, "name")


def _ensure_non_blank_message(value: str) -> str:
    return _ensure_non_blank(value, "message")


def _normalize_email(value: str) -> str:
    """Emails are case-insensitive identifiers: trim + lowercase at the edge.

    Runs in mode="before" so EmailStr validates the NORMALIZED value —
    otherwise ' Founder@Bizora.dev ' would be rejected before we could
    clean it. Storing canonical form makes duplicates impossible and
    logins case-insensitive.
    """
    return value.strip().lower()


def _clean_optional_name(value):
    """Optional name: strip whitespace; a blank name becomes None (unset)."""
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


def _normalize_currency(value: str) -> str:
    """Currency codes are ISO 4217: trim + uppercase at the edge.

    ' usd ' becomes USD — case and padding are user error, not data.
    Runs in mode="before" so length validation sees the clean value
    (a whitespace-only code normalizes to "" and fails min_length).
    """
    return value.strip().upper()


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


class SignupRequest(BaseModel):
    """What the client sends to POST /auth/signup."""

    email: EmailStr = Field(max_length=320)
    name: Optional[str] = Field(default=None, max_length=200)
    password: str = Field(min_length=8, max_length=128, description="Minimum 8 characters")

    _normalize_email = field_validator("email", mode="before")(_normalize_email)
    _clean_name = field_validator("name", mode="before")(_clean_optional_name)


class LoginRequest(BaseModel):
    """What the client sends to POST /auth/login."""

    email: EmailStr
    password: str

    _normalize_email = field_validator("email", mode="before")(_normalize_email)


class TokenOut(BaseModel):
    """Bearer token response for signup and login."""

    access_token: str
    token_type: str = "bearer"


class BusinessCreate(BaseModel):
    """What the client sends to POST /businesses.

    owner_id is NEVER accepted from the body — the authenticated user's
    id from the token is authoritative, so a client cannot create a
    business in someone else's name.
    """

    name: str = Field(min_length=1, max_length=255)
    currency: str = Field(default="USD", min_length=3, max_length=3)

    _validate_name = field_validator("name")(_ensure_non_blank_name)
    _normalize_currency = field_validator("currency", mode="before")(_normalize_currency)


class BusinessOut(BaseModel):
    """What the API returns for a business the user owns ("my businesses").

    owner_id is always the authenticated user — included because every
    other Out schema exposes the full model, and it costs nothing.
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: UUID
    name: str
    currency: str
    created_at: datetime


class UserOut(BaseModel):
    """Public user profile — deliberately excludes hashed_password."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    name: Optional[str] = None
    created_at: datetime


class AssistantRequest(BaseModel):
    """What the client sends to POST /businesses/{id}/assistant."""

    message: str = Field(
        min_length=1, max_length=4000, description="Your question for the AI mentor"
    )

    _validate_message = field_validator("message")(_ensure_non_blank_message)


class AssistantOut(BaseModel):
    """What the API returns: the mentor's answer."""

    reply: str
