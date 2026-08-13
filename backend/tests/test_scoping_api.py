"""Auth Session B (RED): every business endpoint is locked to the logged-in user.

Contract:
- GET /businesses returns ONLY the authenticated user's businesses (it
  replaced the old "list everything" demo endpoint)
- Every business endpoint returns 401 without a valid Bearer token
- Someone else's business is indistinguishable from a missing one: 404 —
  existence is hidden, so business UUIDs can't be enumerated
- POST /transactions refuses to write to a business the user doesn't own
"""
import uuid

from fastapi.testclient import TestClient

from domain.models import Business, User

from helpers import auth_headers_for

from presentation.main import app


def _other_business(session):
    """A business owned by a DIFFERENT user than the fixture owner."""
    intruder = User(email="intruder@bizora.dev", name="Intruder")
    session.add(intruder)
    session.commit()
    business = Business(owner_id=intruder.id, name="Intruder Shop")
    session.add(business)
    session.commit()
    return intruder, business


def _transaction_payload(business, account):
    return {
        "business_id": str(business.id),
        "account_id": str(account.id),
        "type": "sale",
        "amount_cents": 1000,
        "currency": "USD",
        "occurred_at": "2026-08-11T12:00:00Z",
    }


# --- GET /businesses = "my businesses" ------------------------------------


def test_list_businesses_requires_auth(session):
    response = TestClient(app).get("/businesses")

    assert response.status_code == 401


def test_list_businesses_returns_only_my_businesses(session, business_chain):
    owner, _, _, _, _ = business_chain
    second = Business(owner_id=owner.id, name="Second Shop")
    session.add(second)
    session.commit()
    intruder, _ = _other_business(session)

    client = TestClient(app)
    mine = client.get("/businesses", headers=auth_headers_for(owner))
    theirs = client.get("/businesses", headers=auth_headers_for(intruder))

    assert mine.status_code == 200
    assert {b["name"] for b in mine.json()} == {"Chain Shop", "Second Shop"}
    assert theirs.status_code == 200
    assert [b["name"] for b in theirs.json()] == ["Intruder Shop"]


def test_list_businesses_is_empty_for_new_user(session):
    owner = User(email="fresh@bizora.dev", name="Fresh")
    session.add(owner)
    session.commit()

    response = TestClient(app).get("/businesses", headers=auth_headers_for(owner))

    assert response.status_code == 200
    assert response.json() == []


# --- every business endpoint 401s without a token -------------------------


def test_business_read_endpoints_require_auth(session, business_chain):
    _, business, _, _, _ = business_chain

    client = TestClient(app)
    for path in (
        f"/businesses/{business.id}/transactions",
        f"/businesses/{business.id}/accounts",
        f"/businesses/{business.id}/categories",
        f"/businesses/{business.id}/profit-loss",
    ):
        assert client.get(path).status_code == 401


def test_business_write_endpoints_require_auth(session, business_chain):
    _, business, account, _, _ = business_chain

    client = TestClient(app)
    assert (
        client.post(
            f"/businesses/{business.id}/accounts",
            json={"name": "Cash", "type": "cash"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            f"/businesses/{business.id}/categories",
            json={"name": "Sales", "kind": "income"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/transactions",
            json=_transaction_payload(business, account),
        ).status_code
        == 401
    )


def test_business_endpoint_rejects_invalid_token(session, business_chain):
    _, business, _, _, _ = business_chain

    response = TestClient(app).get(
        f"/businesses/{business.id}/accounts",
        headers={"Authorization": "Bearer not.a.jwt"},
    )

    assert response.status_code == 401


# --- someone else's business -> 404 (existence hidden) --------------------


def test_cannot_read_foreign_business(session, business_chain):
    _, business, _, _, _ = business_chain
    intruder, intruder_business = _other_business(session)

    headers = auth_headers_for(intruder)
    client = TestClient(app)
    for path in (
        f"/businesses/{business.id}/transactions",
        f"/businesses/{business.id}/accounts",
        f"/businesses/{business.id}/categories",
        f"/businesses/{business.id}/profit-loss",
    ):
        # A foreign business 404s exactly like a nonexistent one
        assert client.get(path, headers=headers).status_code == 404

    # The intruder CAN read their own business
    assert (
        client.get(
            f"/businesses/{intruder_business.id}/accounts", headers=headers
        ).status_code
        == 200
    )


def test_cannot_write_to_foreign_business(session, business_chain):
    _, business, account, _, _ = business_chain
    intruder, _ = _other_business(session)

    headers = auth_headers_for(intruder)
    client = TestClient(app)
    assert (
        client.post(
            f"/businesses/{business.id}/accounts",
            json={"name": "Cash", "type": "cash"},
            headers=headers,
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/businesses/{business.id}/categories",
            json={"name": "Sales", "kind": "income"},
            headers=headers,
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/transactions",
            json=_transaction_payload(business, account),
            headers=headers,
        ).status_code
        == 404
    )


def test_unknown_business_still_404s_with_valid_token(session, business_chain):
    """Sanity: the 404 path still covers genuinely missing businesses."""
    owner, _, _, _, _ = business_chain

    response = TestClient(app).get(
        f"/businesses/{uuid.uuid4()}/accounts",
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 404
