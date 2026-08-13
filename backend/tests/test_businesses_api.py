"""TDD: POST /businesses — create a business through the API.

Contract:
- 201 with the persisted business (server assigns id + created_at);
  owner_id comes from the AUTHENTICATED USER's token, never the body
- name required and non-blank; currency optional, defaults to "USD"
  (normalized: trimmed + uppercased so "usd" stores as USD)
- 401 without a valid token
- 422 blank name / invalid currency length
- the created business appears in GET /businesses (my businesses)
"""
import uuid

from fastapi.testclient import TestClient

from db.repositories import BusinessRepository

from helpers import auth_headers_for

from presentation.main import app


def test_create_business_returns_201_with_assigned_ids(session, business_chain):
    owner, _, _, _, _ = business_chain

    response = TestClient(app).post(
        "/businesses", json={"name": "New Shop"}, headers=auth_headers_for(owner)
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "New Shop"
    assert data["currency"] == "USD"  # default
    assert data["owner_id"] == str(owner.id)  # from the token, not the body
    assert data["id"]
    assert data["created_at"]


def test_create_business_with_custom_currency(session, business_chain):
    owner, _, _, _, _ = business_chain

    response = TestClient(app).post(
        "/businesses",
        json={"name": "Kenyan Shop", "currency": "KES"},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 201
    assert response.json()["currency"] == "KES"


def test_create_business_normalizes_currency(session, business_chain):
    """' usd ' is stored as USD — case and padding are user error, not data."""
    owner, _, _, _, _ = business_chain

    response = TestClient(app).post(
        "/businesses",
        json={"name": "Casual Shop", "currency": " usd "},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 201
    assert response.json()["currency"] == "USD"


def test_create_business_requires_auth(session):
    response = TestClient(app).post("/businesses", json={"name": "No Owner"})

    assert response.status_code == 401


def test_create_business_with_blank_name_rejected(session, business_chain):
    owner, _, _, _, _ = business_chain

    response = TestClient(app).post(
        "/businesses", json={"name": "   "}, headers=auth_headers_for(owner)
    )

    assert response.status_code == 422


def test_create_business_with_invalid_currency_rejected(session, business_chain):
    owner, _, _, _, _ = business_chain

    response = TestClient(app).post(
        "/businesses",
        json={"name": "Bad Cur", "currency": "US"},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 422


def test_created_business_is_persisted_in_db(session, business_chain):
    """Proof the row really landed — query it back through the repository."""
    owner, _, _, _, _ = business_chain

    response = TestClient(app).post(
        "/businesses", json={"name": "Persisted Shop"}, headers=auth_headers_for(owner)
    )
    created_id = response.json()["id"]

    saved = BusinessRepository(session).get(uuid.UUID(created_id))
    assert saved is not None
    assert saved.name == "Persisted Shop"
    assert saved.owner_id == owner.id


def test_created_business_appears_in_my_businesses(session, business_chain):
    """The loop closes: create through the API, then it shows in GET /businesses."""
    owner, _, _, _, _ = business_chain

    client = TestClient(app)
    headers = auth_headers_for(owner)
    created = client.post("/businesses", json={"name": "Loop Shop"}, headers=headers).json()

    mine = client.get("/businesses", headers=headers).json()
    assert created["id"] in {b["id"] for b in mine}
    assert any(b["name"] == "Loop Shop" for b in mine)
