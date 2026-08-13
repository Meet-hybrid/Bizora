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

from helpers import auth_headers_for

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


def _payload(business, account, **overrides):
    return {
        **VALID_PAYLOAD,
        "business_id": str(business.id),
        "account_id": str(account.id),
        **overrides,
    }


def test_create_sale_transaction_returns_201_with_assigned_ids(session, business_chain):
    owner, business, account, _, _ = business_chain

    response = TestClient(app).post(
        "/transactions", json=_payload(business, account), headers=auth_headers_for(owner)
    )

    assert response.status_code == 201
    data = response.json()
    assert data["type"] == "sale"
    assert data["amount_cents"] == 5000
    assert data["currency"] == "USD"
    assert data["description"] == "Walk-in sale"
    # The server assigned these — proof the row was persisted
    assert data["id"]
    assert data["created_at"]


def test_create_transaction_with_negative_amount_rejected(session, business_chain):
    owner, business, account, _, _ = business_chain

    response = TestClient(app).post(
        "/transactions",
        json=_payload(business, account, amount_cents=-100),
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 422


def test_create_transaction_with_unknown_type_rejected(session, business_chain):
    owner, business, account, _, _ = business_chain

    response = TestClient(app).post(
        "/transactions",
        json=_payload(business, account, type="lottery_win"),
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 422


def test_create_transaction_with_unknown_business_returns_404(session, business_chain):
    owner, _, _, _, _ = business_chain
    response = TestClient(app).post(
        "/transactions",
        json=_payload(Business(id=uuid.uuid4()), Account(id=uuid.uuid4())),
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 404


def test_create_transaction_with_account_from_other_business_rejected(session, business_chain):
    """An account must belong to the business on the transaction (finance integrity)."""
    owner, business_a, _, _, _ = business_chain  # fixture returns (owner, business, account, ...)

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
    response = TestClient(app).post(
        "/transactions", json=_payload(business_a, account_b), headers=auth_headers_for(owner)
    )

    assert response.status_code == 422


def test_create_transaction_with_naive_datetime_rejected(session, business_chain):
    """Timestamps must carry a timezone — naive ones are ambiguous (finance rule)."""
    owner, business, account, _, _ = business_chain

    response = TestClient(app).post(
        "/transactions",
        json=_payload(business, account, occurred_at="2026-08-11T12:00:00"),
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 422


def test_created_transaction_is_persisted_in_db(session, business_chain):
    """Proof the row really landed — query it back through the repository."""
    owner, business, account, _, _ = business_chain

    response = TestClient(app).post(
        "/transactions", json=_payload(business, account), headers=auth_headers_for(owner)
    )
    created_id = response.json()["id"]

    saved = TransactionRepository(session).get(UUID(created_id))
    assert saved is not None
    assert saved.amount_cents == 5000
    assert saved.type.value == "sale"
