from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from application.services.finance import ProfitLoss, calculate_profit_loss
from db.repositories import AccountRepository, BusinessRepository, CategoryRepository, TransactionRepository
from db.session import get_db
from domain.models import Account, Business, Category, Transaction, TransactionType
from presentation.schemas import (
    AccountCreate,
    AccountOut,
    CategoryCreate,
    CategoryOut,
    ProfitLossOut,
    TransactionCreate,
    TransactionOut,
    ensure_tz_aware,
)

app = FastAPI(title="Bizora API", version="0.1.0")


def _require_business(db: Session, business_id: UUID) -> Business:
    """Every business-scoped endpoint needs this: fetch the business or 404.

    Keeps the existence check in one place instead of duplicating the
    same 3 lines across all endpoints.
    """
    business = BusinessRepository(db).get(business_id)
    if business is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Business not found")
    return business


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/businesses")
def list_businesses(db: Session = Depends(get_db)) -> list[dict]:
    """Demo endpoint proving the DB layer works end-to-end.

    HTTP -> get_db (opens a Postgres session) -> BusinessRepository -> rows.
    This will be replaced by the real Finance Tracker API with auth.
    """
    businesses = BusinessRepository(db).list_all()
    return [
        {"id": str(b.id), "name": b.name, "currency": b.currency}
        for b in businesses
    ]


@app.post("/transactions", response_model=TransactionOut, status_code=201)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db)) -> Transaction:
    """Record a financial transaction (sale, expense, capital, withdrawal).

    Flow: validate via TransactionCreate -> check the business/account exist
    -> add via TransactionRepository (flush, no commit) -> get_db commits
    on success / rolls back on error.
    """
    _require_business(db, payload.business_id)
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
    return TransactionRepository(db).add(transaction)


@app.get("/businesses/{business_id}/transactions", response_model=list[TransactionOut])
def list_transactions(
    business_id: UUID,
    transaction_type: Optional[TransactionType] = Query(default=None, alias="type"),
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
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
    _require_business(db, business_id)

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
def list_accounts(business_id: UUID, db: Session = Depends(get_db)) -> list[Account]:
    """A business's accounts (where money physically lives), alphabetical."""
    _require_business(db, business_id)
    return AccountRepository(db).list_for_business(business_id)


@app.post("/businesses/{business_id}/accounts", response_model=AccountOut, status_code=201)
def create_account(
    business_id: UUID, payload: AccountCreate, db: Session = Depends(get_db)
) -> Account:
    """Create an account (cash, bank, other) for a business."""
    _require_business(db, business_id)
    account = Account(business_id=business_id, **payload.model_dump())
    return AccountRepository(db).add(account)


@app.get("/businesses/{business_id}/categories", response_model=list[CategoryOut])
def list_categories(business_id: UUID, db: Session = Depends(get_db)) -> list[Category]:
    """A business's categories (income/expense labels), alphabetical."""
    _require_business(db, business_id)
    return CategoryRepository(db).list_for_business(business_id)


@app.post("/businesses/{business_id}/categories", response_model=CategoryOut, status_code=201)
def create_category(
    business_id: UUID, payload: CategoryCreate, db: Session = Depends(get_db)
) -> Category:
    """Create a category (income/expense) for a business.

    Duplicate names within the same business are rejected with 409 by the
    DB unique constraint (uq_category_business_name). We let the database
    enforce it rather than check-then-insert, which would race.
    """
    _require_business(db, business_id)
    try:
        category = Category(business_id=business_id, **payload.model_dump())
        return CategoryRepository(db).add(category)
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
def get_profit_loss(business_id: UUID, db: Session = Depends(get_db)) -> ProfitLoss:
    """Profit/loss for a business: sales - expenses, in cents.

    Full vertical slice: repository fetches the business's transactions from
    Postgres, the pure calculate_profit_loss service computes the numbers.
    """
    _require_business(db, business_id)

    transactions = TransactionRepository(db).list_for_business(business_id)
    return calculate_profit_loss(transactions)
