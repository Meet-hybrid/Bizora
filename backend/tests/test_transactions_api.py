"""TDD cycle 2: POST /transactions — record a financial transaction.

Contract:
- 201 Created with the persisted transaction (server assigns id + created_at)
- 422 for invalid input: non-positive amount, unknown type
- The endpoint talks to real Postgres through get_db -> TransactionRepository
"""
import uuid
from uuid import UUID

from fastapi.testclient import TestClient

from db.repositories import TransactionRepository
from domain.models import Account, AccountType, Business, User

from presentation.main import app

VALID_PAYLOAD = {
    "business_id": None,  # set per-test
    "account_id": None,   # set per-test
    "type": "sale",
    "amount_cents": 5000,
    "currency": "USD",
    "occurred_at": "2026-08-11T12:00:00Z",
    "description": "Walk-in sale",
}


def _seed_business_and_account(session):
    """Create the owner -> business -> account chain in the test DB."""
    owner = User(email="tx@bizora.dev", name="Tx Owner")
    session.add(owner)
    session.commit()

    business = Business(owner_id=owner.id, name="Tx Shop")
    session.add(business)
    session.commit()

    account = Account(business_id=business.id, name="Cash", type=AccountType.cash)
    session.add(account)
    session.commit()
    return business, account


def test_create_sale_transaction_returns_201_with_assigned_ids(session):
    business, account = _seed_business_and_account(session)

    payload = {**VALID_PAYLOAD, "business_id": str(business.id), "account_id": str(account.id)}
    response = TestClient(app).post("/transactions", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["type"] == "sale"
    assert data["amount_cents"] == 5000
    assert data["currency"] == "USD"
    assert data["description"] == "Walk-in sale"
    # The server assigned these — proof the row was persisted
    assert data["id"]
    assert data["created_at"]


def test_create_transaction_with_negative_amount_rejected(session):
    business, account = _seed_business_and_account(session)

    payload = {
        **VALID_PAYLOAD,
        "business_id": str(business.id),
        "account_id": str(account.id),
        "amount_cents": -100,
    }
    response = TestClient(app).post("/transactions", json=payload)

    assert response.status_code == 422


def test_create_transaction_with_unknown_type_rejected(session):
    business, account = _seed_business_and_account(session)

    payload = {
        **VALID_PAYLOAD,
        "business_id": str(business.id),
        "account_id": str(account.id),
        "type": "lottery_win",
    }
    response = TestClient(app).post("/transactions", json=payload)

    assert response.status_code == 422


def test_create_transaction_with_unknown_business_returns_404(session):
    _seed_business_and_account(session)
    payload = {
        **VALID_PAYLOAD,
        "business_id": str(uuid.uuid4()),
        "account_id": str(uuid.uuid4()),
    }
    response = TestClient(app).post("/transactions", json=payload)

    assert response.status_code == 404


def test_create_transaction_with_account_from_other_business_rejected(session):
    """An account must belong to the business on the transaction (finance integrity)."""
    business_a, _ = _seed_business_and_account(session)

    # Second business with its own account
    owner_b = User(email="other@bizora.dev", name="Other Owner")
    session.add(owner_b)
    session.commit()
    business_b = Business(owner_id=owner_b.id, name="Other Shop")
    session.add(business_b)
    session.commit()
    account_b = Account(business_id=business_b.id, name="Other Cash", type=AccountType.cash)
    session.add(account_b)
    session.commit()

    # business_a paired with business_b's account — must be rejected
    payload = {
        **VALID_PAYLOAD,
        "business_id": str(business_a.id),
        "account_id": str(account_b.id),
    }
    response = TestClient(app).post("/transactions", json=payload)

    assert response.status_code == 422


def test_create_transaction_with_naive_datetime_rejected(session):
    """Timestamps must carry a timezone — naive ones are ambiguous (finance rule)."""
    business, account = _seed_business_and_account(session)

    payload = {
        **VALID_PAYLOAD,
        "business_id": str(business.id),
        "account_id": str(account.id),
        "occurred_at": "2026-08-11T12:00:00",  # no timezone offset
    }
    response = TestClient(app).post("/transactions", json=payload)

    assert response.status_code == 422


def test_created_transaction_is_persisted_in_db(session):
    """Proof the row really landed — query it back through the repository."""
    business, account = _seed_business_and_account(session)

    payload = {
        **VALID_PAYLOAD,
        "business_id": str(business.id),
        "account_id": str(account.id),
    }
    response = TestClient(app).post("/transactions", json=payload)
    created_id = response.json()["id"]

    saved = TransactionRepository(session).get(UUID(created_id))
    assert saved is not None
    assert saved.amount_cents == 5000
    assert saved.type.value == "sale"
