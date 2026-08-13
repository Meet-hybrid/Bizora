from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy.orm import Session

from application.services.finance import ProfitLoss, calculate_profit_loss
from db.repositories import AccountRepository, BusinessRepository, TransactionRepository
from db.session import get_db
from domain.models import Transaction, TransactionType
from presentation.schemas import (
    ProfitLossOut,
    TransactionCreate,
    TransactionOut,
    ensure_tz_aware,
)

app = FastAPI(title="Bizora API", version="0.1.0")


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
    if not BusinessRepository(db).get(payload.business_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Business not found")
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
    if not BusinessRepository(db).get(business_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Business not found")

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


@app.get("/businesses/{business_id}/profit-loss", response_model=ProfitLossOut)
def get_profit_loss(business_id: UUID, db: Session = Depends(get_db)) -> ProfitLoss:
    """Profit/loss for a business: sales - expenses, in cents.

    Full vertical slice: repository fetches the business's transactions from
    Postgres, the pure calculate_profit_loss service computes the numbers.
    """
    if not BusinessRepository(db).get(business_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Business not found")

    transactions = TransactionRepository(db).list_for_business(business_id)
    return calculate_profit_loss(transactions)
