"""TDD cycle 5: Categories — GET/POST /businesses/{id}/categories.

Contract:
- GET: 200 with all of a business's categories (alphabetical), 200 [] when none
- POST: 201 with the persisted category (server assigns id + created_at);
  business_id comes from the PATH (not the body)
- 404 unknown business; 422 invalid kind or blank name
- 409 duplicate name within the same business (enforced by the DB unique
  constraint, not a check-then-insert race)
"""
import uuid

from fastapi.testclient import TestClient

from db.repositories import CategoryRepository
from domain.models import Business, Category, CategoryKind

from helpers import auth_headers_for

from presentation.main import app


def _seed_category(session, business, name, kind=CategoryKind.income):
    category = Category(business_id=business.id, name=name, kind=kind)
    session.add(category)
    session.commit()
    return category


def test_list_categories_returns_all_for_business(session, business_chain):
    owner, business, _, _, _ = business_chain
    _seed_category(session, business, "Inventory", CategoryKind.expense)  # fixture has Sales, Rent

    response = TestClient(app).get(
        f"/businesses/{business.id}/categories", headers=auth_headers_for(owner)
    )

    assert response.status_code == 200
    data = response.json()
    assert [c["name"] for c in data] == ["Inventory", "Rent", "Sales"]  # alphabetical
    assert set(data[0].keys()) == {
        "id", "business_id", "name", "kind", "created_at",
    }
    assert data[0]["kind"] == "expense"


def test_list_categories_returns_empty_for_business_without_categories(session, business_chain):
    owner, _, _, _, _ = business_chain
    business = Business(owner_id=owner.id, name="Empty Shop")
    session.add(business)
    session.commit()

    response = TestClient(app).get(
        f"/businesses/{business.id}/categories", headers=auth_headers_for(owner)
    )

    assert response.status_code == 200
    assert response.json() == []


def test_list_categories_returns_404_for_unknown_business(session, business_chain):
    owner, _, _, _, _ = business_chain

    response = TestClient(app).get(
        f"/businesses/{uuid.uuid4()}/categories", headers=auth_headers_for(owner)
    )

    assert response.status_code == 404


def test_create_category_returns_201_with_assigned_ids(session, business_chain):
    owner, business, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{business.id}/categories",
        json={"name": "Marketing", "kind": "expense"},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Marketing"
    assert data["kind"] == "expense"
    assert data["business_id"] == str(business.id)
    # Server assigned these — proof the row was persisted
    assert data["id"]
    assert data["created_at"]


def test_create_category_with_invalid_kind_rejected(session, business_chain):
    owner, business, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{business.id}/categories",
        json={"name": "Equipment", "kind": "asset"},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 422


def test_create_category_with_blank_name_rejected(session, business_chain):
    owner, business, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{business.id}/categories",
        json={"name": "  ", "kind": "income"},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 422


def test_create_category_duplicate_name_rejected(session, business_chain):
    """Same business already has a 'Sales' category (fixture) — must be 409."""
    owner, business, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{business.id}/categories",
        json={"name": "Sales", "kind": "income"},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 409


def test_same_category_name_allowed_across_different_businesses(session, business_chain):
    """Uniqueness is scoped per business (business_id, name) — a second
    business may have its own 'Sales' category."""
    owner, business_a, _, _, _ = business_chain
    business_b = Business(owner_id=owner.id, name="Second Shop")
    session.add(business_b)
    session.commit()

    response = TestClient(app).post(
        f"/businesses/{business_b.id}/categories",
        json={"name": "Sales", "kind": "income"},  # same name as business_a's fixture category
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Sales"


def test_create_category_returns_404_for_unknown_business(session, business_chain):
    owner, _, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{uuid.uuid4()}/categories",
        json={"name": "Sales", "kind": "income"},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 404


def test_created_category_is_persisted_in_db(session, business_chain):
    """Proof the row really landed — query it back through the repository."""
    owner, business, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{business.id}/categories",
        json={"name": "Utilities", "kind": "expense"},
        headers=auth_headers_for(owner),
    )
    created_id = response.json()["id"]

    saved = CategoryRepository(session).get(uuid.UUID(created_id))
    assert saved is not None
    assert saved.name == "Utilities"
    assert saved.kind.value == "expense"
