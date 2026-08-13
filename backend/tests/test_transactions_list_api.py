"""TDD cycle 4: GET /businesses/{id}/transactions — the history view.

Contract:
- 200 with ALL of a business's transactions, newest first (history UX)
- ?type=<sale|expense|capital|withdrawal> filters by transaction type
- ?date_from / ?date_to filters by occurred_at (both tz-aware)
- 404 for an unknown business
- 422 for a naive (timezone-less) date filter or an inverted range
"""
import datetime
import uuid

from fastapi.testclient import TestClient

from domain.models import Transaction, TransactionType

from helpers import auth_headers_for

from presentation.main import app


def _seed_transaction(session, business, account, category, txn_type, amount_cents, occurred_at):
    """Insert a transaction directly via the session (POST is already proven)."""
    txn = Transaction(
        business_id=business.id,
        account_id=account.id,
        category_id=category.id if category else None,
        type=txn_type,
        amount_cents=amount_cents,
        currency="USD",
        occurred_at=occurred_at,
    )
    session.add(txn)
    session.commit()
    return txn


def _dt(day, hour=12):
    return datetime.datetime(2026, 8, day, hour, 0, tzinfo=datetime.timezone.utc)


def test_list_returns_all_transactions_newest_first(session, business_chain):
    owner, business, account, sales_cat, expense_cat = business_chain
    _seed_transaction(session, business, account, sales_cat, TransactionType.sale, 5000, _dt(10))
    _seed_transaction(session, business, account, expense_cat, TransactionType.expense, 2000, _dt(12))
    _seed_transaction(session, business, account, sales_cat, TransactionType.sale, 7000, _dt(11))

    response = TestClient(app).get(
        f"/businesses/{business.id}/transactions", headers=auth_headers_for(owner)
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3
    # History reads newest-first
    assert [t["amount_cents"] for t in data] == [2000, 7000, 5000]
    # Full TransactionOut shape — the contract a client can rely on
    assert set(data[0].keys()) == {
        "id", "business_id", "account_id", "category_id", "type",
        "amount_cents", "currency", "occurred_at", "description", "created_at",
    }
    assert data[0]["type"] == "expense"
    assert data[0]["currency"] == "USD"


def test_list_filters_by_type(session, business_chain):
    owner, business, account, sales_cat, expense_cat = business_chain
    _seed_transaction(session, business, account, sales_cat, TransactionType.sale, 5000, _dt(10))
    _seed_transaction(session, business, account, expense_cat, TransactionType.expense, 2000, _dt(11))

    response = TestClient(app).get(
        f"/businesses/{business.id}/transactions?type=sale", headers=auth_headers_for(owner)
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["type"] == "sale"
    assert data[0]["amount_cents"] == 5000


def test_list_rejects_unknown_type_filter(session, business_chain):
    owner, business, _, _, _ = business_chain

    response = TestClient(app).get(
        f"/businesses/{business.id}/transactions?type=lottery_win",
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 422


def test_list_filters_by_date_range(session, business_chain):
    owner, business, account, sales_cat, _ = business_chain
    _seed_transaction(session, business, account, sales_cat, TransactionType.sale, 5000, _dt(10))
    _seed_transaction(session, business, account, sales_cat, TransactionType.sale, 7000, _dt(11))
    _seed_transaction(session, business, account, sales_cat, TransactionType.sale, 2000, _dt(12))

    response = TestClient(app).get(
        f"/businesses/{business.id}/transactions"
        "?date_from=2026-08-11T00:00:00Z&date_to=2026-08-11T23:59:59Z",
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["amount_cents"] == 7000


def test_list_combines_type_and_date_filters(session, business_chain):
    """Filters compose: the WHERE clauses build up cumulatively."""
    owner, business, account, sales_cat, expense_cat = business_chain
    _seed_transaction(session, business, account, sales_cat, TransactionType.sale, 5000, _dt(10))
    _seed_transaction(session, business, account, sales_cat, TransactionType.sale, 7000, _dt(11))
    _seed_transaction(session, business, account, expense_cat, TransactionType.expense, 2000, _dt(11))

    response = TestClient(app).get(
        f"/businesses/{business.id}/transactions?type=sale"
        "&date_from=2026-08-11T00:00:00Z&date_to=2026-08-11T23:59:59Z",
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 200
    data = response.json()
    # Only the Aug 11 sale survives both filters — not the Aug 10 sale,
    # and not the Aug 11 expense.
    assert len(data) == 1
    assert data[0]["amount_cents"] == 7000


def test_list_rejects_naive_date_filter(session, business_chain):
    """Same finance rule as POST: a timestamp without a timezone is ambiguous."""
    owner, business, _, _, _ = business_chain

    response = TestClient(app).get(
        f"/businesses/{business.id}/transactions?date_from=2026-08-11T00:00:00",
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 422


def test_list_rejects_inverted_date_range(session, business_chain):
    owner, business, _, _, _ = business_chain

    response = TestClient(app).get(
        f"/businesses/{business.id}/transactions"
        "?date_from=2026-08-12T00:00:00Z&date_to=2026-08-11T00:00:00Z",
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 422


def test_list_returns_404_for_unknown_business(session, business_chain):
    owner, _, _, _, _ = business_chain

    response = TestClient(app).get(
        f"/businesses/{uuid.uuid4()}/transactions", headers=auth_headers_for(owner)
    )

    assert response.status_code == 404
