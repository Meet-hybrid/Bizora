"""API-level test: a FastAPI endpoint reads from real Postgres via get_db.

This is the proof that the whole chain works:
HTTP -> FastAPI dependency (get_db) -> repository -> PostgreSQL.
"""
from fastapi.testclient import TestClient

from domain.models import Business, User

from helpers import auth_headers_for

from presentation.main import app


def test_health_endpoint():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_businesses_endpoint_reads_postgres(session):
    """GET /businesses is scoped to the authenticated user: it reads the
    owner's businesses from real Postgres through get_db, and nothing else's."""
    # Seed data in the test database
    owner = User(email="owner@bizora.dev", name="Owner")
    session.add(owner)
    session.commit()
    session.add(Business(owner_id=owner.id, name="Endpoint Shop"))
    session.commit()

    # Hit the real endpoint — its get_db dependency opens its own session
    client = TestClient(app)
    response = client.get("/businesses", headers=auth_headers_for(owner))

    assert response.status_code == 200
    names = [b["name"] for b in response.json()]
    assert names == ["Endpoint Shop"]
