"""TDD cycle 5: Accounts — GET/POST /businesses/{id}/accounts.

Contract:
- GET: 200 with all of a business's accounts (alphabetical), 200 [] when none
- POST: 201 with the persisted account (server assigns id + created_at);
  opening_balance_cents defaults to 0; business_id comes from the PATH
  (not the body)
- 404 unknown business; 422 invalid type or blank name
"""
import uuid

from fastapi.testclient import TestClient

from db.repositories import AccountRepository
from domain.models import Account, AccountType, Business

from helpers import auth_headers_for

from presentation.main import app


def _seed_account(session, business, name, acct_type=AccountType.cash, opening_balance_cents=0):
    account = Account(
        business_id=business.id,
        name=name,
        type=acct_type,
        opening_balance_cents=opening_balance_cents,
    )
    session.add(account)
    session.commit()
    return account


def _new_business(session, owner, name="Empty Shop"):
    business = Business(owner_id=owner.id, name=name)
    session.add(business)
    session.commit()
    return business


def test_list_accounts_returns_all_for_business(session, business_chain):
    owner, business, _, _, _ = business_chain
    _seed_account(session, business, "Bank", AccountType.bank, 250000)  # fixture already has "Cash"

    response = TestClient(app).get(
        f"/businesses/{business.id}/accounts", headers=auth_headers_for(owner)
    )

    assert response.status_code == 200
    data = response.json()
    assert [a["name"] for a in data] == ["Bank", "Cash"]  # alphabetical
    assert set(data[0].keys()) == {
        "id", "business_id", "name", "type", "opening_balance_cents", "created_at",
    }
    bank = data[0]
    assert bank["type"] == "bank"
    assert bank["opening_balance_cents"] == 250000


def test_list_accounts_returns_empty_for_business_without_accounts(session, business_chain):
    owner, _, _, _, _ = business_chain
    business = _new_business(session, owner)

    response = TestClient(app).get(
        f"/businesses/{business.id}/accounts", headers=auth_headers_for(owner)
    )

    assert response.status_code == 200
    assert response.json() == []


def test_list_accounts_returns_404_for_unknown_business(session, business_chain):
    owner, _, _, _, _ = business_chain

    response = TestClient(app).get(
        f"/businesses/{uuid.uuid4()}/accounts", headers=auth_headers_for(owner)
    )

    assert response.status_code == 404


def test_create_account_returns_201_with_assigned_ids(session, business_chain):
    owner, business, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{business.id}/accounts",
        json={"name": "Mobile Money", "type": "bank", "opening_balance_cents": 10000},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Mobile Money"
    assert data["type"] == "bank"
    assert data["opening_balance_cents"] == 10000
    assert data["business_id"] == str(business.id)
    # Server assigned these — proof the row was persisted
    assert data["id"]
    assert data["created_at"]


def test_create_account_defaults_opening_balance_to_zero(session, business_chain):
    owner, business, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{business.id}/accounts",
        json={"name": "Petty Cash", "type": "cash"},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 201
    assert response.json()["opening_balance_cents"] == 0


def test_create_account_with_invalid_type_rejected(session, business_chain):
    owner, business, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{business.id}/accounts",
        json={"name": "Crypto", "type": "crypto"},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 422


def test_create_account_with_blank_name_rejected(session, business_chain):
    owner, business, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{business.id}/accounts",
        json={"name": "   ", "type": "cash"},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 422


def test_create_account_returns_404_for_unknown_business(session, business_chain):
    owner, _, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{uuid.uuid4()}/accounts",
        json={"name": "Cash", "type": "cash"},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 404


def test_created_account_is_persisted_in_db(session, business_chain):
    """Proof the row really landed — query it back through the repository."""
    owner, business, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{business.id}/accounts",
        json={"name": "Savings", "type": "bank", "opening_balance_cents": 500000},
        headers=auth_headers_for(owner),
    )
    created_id = response.json()["id"]

    saved = AccountRepository(session).get(uuid.UUID(created_id))
    assert saved is not None
    assert saved.name == "Savings"
    assert saved.type.value == "bank"
    assert saved.opening_balance_cents == 500000
