import os
from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, status
from openai import APIError as OpenAIAPIError
from openai import OpenAI
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from application.services.assistant import ask_assistant, build_business_context
from application.services.auth import DUMMY_HASH, create_access_token, hash_password, verify_password
from application.services.finance import ProfitLoss, calculate_profit_loss
from db.repositories import (
    AccountRepository,
    BusinessRepository,
    CategoryRepository,
    TransactionRepository,
    UserRepository,
)
from db.session import get_db
from domain.models import Account, Business, Category, Transaction, TransactionType, User
from presentation.schemas import (
    AccountCreate,
    AccountOut,
    AssistantOut,
    AssistantRequest,
    BusinessCreate,
    BusinessOut,
    CategoryCreate,
    CategoryOut,
    LoginRequest,
    ProfitLossOut,
    SignupRequest,
    TokenOut,
    TransactionCreate,
    TransactionOut,
    UserOut,
    ensure_tz_aware,
)
from presentation.security import get_current_user

app = FastAPI(title="Bizora API", version="0.1.0")


def _llm_client():
    """Provide the OpenAI client for the AI assistant, or 503.

    The key is read at call time (same pattern as SECRET_KEY) so the app
    boots without a key — only /assistant calls fail until it's set.
    Tests override this dependency with a fake, so the suite never needs
    a real key.
    """
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "AI assistant is not configured — set OPENAI_API_KEY",
        )
    return OpenAI(api_key=key)


def _require_owned_business(db: Session, current_user: User, business_id: UUID) -> Business:
    """Fetch a business the current user owns, or 404.

    ONE 404 for both "doesn't exist" and "belongs to someone else" — the
    response never reveals whether the business exists, so a user cannot
    enumerate other people's business UUIDs. This ownership check is why
    every business-scoped endpoint declares ``current_user``.
    """
    business = BusinessRepository(db).get(business_id)
    if business is None or business.owner_id != current_user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Business not found")
    return business


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/auth/signup", response_model=TokenOut, status_code=201)
def signup(payload: SignupRequest, db: Session = Depends(get_db)) -> TokenOut:
    """Create an account and return a bearer token (auto-login).

    Duplicate emails are rejected by the DB unique constraint — no
    check-then-insert race (same pattern as category names).
    """
    try:
        user = User(
            email=payload.email,
            name=payload.name,
            hashed_password=hash_password(payload.password),
        )
        UserRepository(db).add(user)
    except IntegrityError:
        db.rollback()
        # Plain catch is correct here (unlike categories): users has no FK
        # columns, so the email unique constraint is the ONLY IntegrityError
        # an insert can raise. If FKs are added later, map precisely.
        raise HTTPException(
            status.HTTP_409_CONFLICT, "A user with this email already exists"
        )
    # Commit BEFORE returning: get_db's teardown commit runs AFTER FastAPI
    # sends the response (yield-dependency exit code), so a client that
    # immediately uses the token could race the commit and get 401 on a user
    # that "exists". The write must be durable before the 201 goes out.
    db.commit()
    return TokenOut(access_token=create_access_token(user.id))


@app.post("/auth/login", response_model=TokenOut)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenOut:
    """Exchange credentials for a bearer token.

    One uniform message AND uniform timing for unknown email and wrong
    password: the unknown-email path still runs an Argon2 verify against a
    dummy hash, so response time cannot be used to enumerate emails.
    """
    user = UserRepository(db).get_by_email(payload.email)
    if user is None or user.hashed_password is None:
        verify_password(payload.password, DUMMY_HASH)  # burn equal time
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    if not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    return TokenOut(access_token=create_access_token(user.id))


@app.get("/auth/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> User:
    """The authenticated user's profile — proves get_current_user works."""
    return current_user


@app.get("/businesses", response_model=list[BusinessOut])
def list_my_businesses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Business]:
    """The authenticated user's businesses, oldest first.

    Replaces the original "list everything" demo endpoint: with auth, the
    only businesses a user should ever see are the ones they own.
    """
    return BusinessRepository(db).list_for_owner(current_user.id)


@app.post("/businesses", response_model=BusinessOut, status_code=201)
def create_business(
    payload: BusinessCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Business:
    """Create a business owned by the authenticated user.

    owner_id comes from the token, never the body — a client cannot
    create a business in someone else's name. Same ownership rule as
    everywhere else: the business is visible only to its owner.
    """
    business = Business(owner_id=current_user.id, **payload.model_dump())
    BusinessRepository(db).add(business)
    db.commit()  # durable before the 201 — see timing note on signup
    return business


@app.post("/transactions", response_model=TransactionOut, status_code=201)
def create_transaction(
    payload: TransactionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Transaction:
    """Record a financial transaction (sale, expense, capital, withdrawal).

    Flow: validate via TransactionCreate -> verify the user owns the
    business -> check the account exists and belongs to it -> add via
    TransactionRepository (flush, no commit) -> get_db commits on success /
    rolls back on error.
    """
    _require_owned_business(db, current_user, payload.business_id)
    account = AccountRepository(db).get(payload.account_id)
    if account is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Account not found")
    # Integrity rule: the account must belong to this business, else a
    # transaction could silently credit/charge another business's account.
    if account.business_id != payload.business_id:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "Account does not belong to this business",
        )

    transaction = Transaction(**payload.model_dump())
    TransactionRepository(db).add(transaction)
    db.commit()  # durable before the 201 — see timing note on signup
    return transaction


@app.get("/businesses/{business_id}/transactions", response_model=list[TransactionOut])
def list_transactions(
    business_id: UUID,
    transaction_type: Optional[TransactionType] = Query(default=None, alias="type"),
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Transaction]:
    """Transaction history for a business, newest first.

    Filters (all optional): ?type=sale, ?date_from=..., ?date_to=...
    Both date bounds are INCLUSIVE (date_to=2026-08-11T23:59:59Z includes
    that instant). Filter values are pushed into the SQL WHERE clause so
    they use the model indexes, and timestamps must be tz-aware (finance
    rule — same as POST /transactions).

    TODO(future): pagination (limit/offset or cursor) once a business can
    have thousands of transactions; include account/category names in the
    response for a friendlier history UI.
    """
    _require_owned_business(db, current_user, business_id)

    # Reuse the same timezone rule as the write path: naive filter values
    # are ambiguous and must be rejected, not silently misinterpreted.
    try:
        if date_from is not None:
            date_from = ensure_tz_aware(date_from)
        if date_to is not None:
            date_to = ensure_tz_aware(date_to)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))

    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "date_from must not be after date_to",
        )

    return TransactionRepository(db).list_for_business(
        business_id, transaction_type, date_from, date_to
    )


@app.get("/businesses/{business_id}/accounts", response_model=list[AccountOut])
def list_accounts(
    business_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Account]:
    """A business's accounts (where money physically lives), alphabetical."""
    _require_owned_business(db, current_user, business_id)
    return AccountRepository(db).list_for_business(business_id)


@app.post("/businesses/{business_id}/accounts", response_model=AccountOut, status_code=201)
def create_account(
    business_id: UUID,
    payload: AccountCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Account:
    """Create an account (cash, bank, other) for a business."""
    _require_owned_business(db, current_user, business_id)
    account = Account(business_id=business_id, **payload.model_dump())
    AccountRepository(db).add(account)
    db.commit()  # durable before the 201 — see timing note on signup
    return account


@app.get("/businesses/{business_id}/categories", response_model=list[CategoryOut])
def list_categories(
    business_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Category]:
    """A business's categories (income/expense labels), alphabetical."""
    _require_owned_business(db, current_user, business_id)
    return CategoryRepository(db).list_for_business(business_id)


@app.post("/businesses/{business_id}/categories", response_model=CategoryOut, status_code=201)
def create_category(
    business_id: UUID,
    payload: CategoryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Category:
    """Create a category (income/expense) for a business.

    Duplicate names within the same business are rejected with 409 by the
    DB unique constraint (uq_category_business_name). We let the database
    enforce it rather than check-then-insert, which would race.
    """
    _require_owned_business(db, current_user, business_id)
    try:
        category = Category(business_id=business_id, **payload.model_dump())
        CategoryRepository(db).add(category)
        db.commit()  # durable before the 201 — see timing note on signup
        return category
    except IntegrityError as exc:
        db.rollback()  # clear the failed transaction; the UoW rolls back too
        # Only the per-business unique constraint means "duplicate name".
        # Anything else (e.g. a concurrent FK race) must surface as a 500,
        # not a misleading 409.
        if "uq_category_business_name" not in str(exc.orig):
            raise
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "A category with this name already exists for this business",
        )


@app.get("/businesses/{business_id}/profit-loss", response_model=ProfitLossOut)
def get_profit_loss(
    business_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfitLoss:
    """Profit/loss for a business: sales - expenses, in cents.

    Full vertical slice: repository fetches the business's transactions from
    Postgres, the pure calculate_profit_loss service computes the numbers.
    """
    _require_owned_business(db, current_user, business_id)

    transactions = TransactionRepository(db).list_for_business(business_id)
    return calculate_profit_loss(transactions)


@app.post("/businesses/{business_id}/assistant", response_model=AssistantOut)
def assistant_chat(
    business_id: UUID,
    payload: AssistantRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    llm_client=Depends(_llm_client),
) -> AssistantOut:
    """Ask Bizora a question about a business's finances.

    The endpoint gathers the business's REAL data (profit/loss, accounts,
    categories, recent transactions), renders it as a text snapshot, and
    sends snapshot + question to the LLM. The LLM client is a dependency
    so tests inject a fake and never touch the real API.
    """
    business = _require_owned_business(db, current_user, business_id)

    accounts = AccountRepository(db).list_for_business(business_id)
    categories = CategoryRepository(db).list_for_business(business_id)
    transactions = TransactionRepository(db).list_for_business(business_id)
    profit_loss = calculate_profit_loss(transactions)

    context = build_business_context(
        business, accounts, categories, transactions, profit_loss
    )
    try:
        reply = ask_assistant(payload.message, context, llm_client)
    except OpenAIAPIError as exc:
        # Provider outage (quota exhausted, rate limit, network...) — the
        # client gets a clean 502, never a 500 leaking provider internals.
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            "The AI service is temporarily unavailable. Please try again later.",
        ) from exc
    return AssistantOut(reply=reply)
