from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy.orm import Session

from db.repositories import AccountRepository, BusinessRepository, TransactionRepository
from db.session import get_db
from domain.models import Transaction
from presentation.schemas import TransactionCreate, TransactionOut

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
