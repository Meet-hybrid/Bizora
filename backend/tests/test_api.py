"""API-level test: a FastAPI endpoint reads from real Postgres via get_db.

This is the proof that the whole chain works:
HTTP -> FastAPI dependency (get_db) -> repository -> PostgreSQL.
"""
from fastapi.testclient import TestClient

from domain.models import Business, User

from presentation.main import app


def test_health_endpoint():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_businesses_endpoint_reads_postgres(session):
    # Seed data in the test database
    owner = User(email="owner@bizora.dev", name="Owner")
    session.add(owner)
    session.commit()
    session.add(Business(owner_id=owner.id, name="Endpoint Shop"))
    session.commit()

    # Hit the real endpoint — its get_db dependency opens its own session
    client = TestClient(app)
    response = client.get("/businesses")

    assert response.status_code == 200
    names = [b["name"] for b in response.json()]
    assert "Endpoint Shop" in names
