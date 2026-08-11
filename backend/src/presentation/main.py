from fastapi import Depends, FastAPI
from sqlalchemy.orm import Session

from db.repositories import BusinessRepository
from db.session import get_db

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
