"""TDD cycle 3: GET /businesses/{id}/profit-loss.

The full vertical slice:
HTTP -> get_db -> TransactionRepository (real Postgres) -> calculate_profit_loss
(sales - expenses; capital/withdrawals ignored) -> JSON response.
"""
import datetime
import uuid

from fastapi.testclient import TestClient

from domain.models import Transaction, TransactionType

from helpers import auth_headers_for

from presentation.main import app


def test_profit_loss_returns_calculated_values(session, business_chain):
    owner, business, account, sales_cat, expense_cat = business_chain

    # 2 sales + 1 expense + capital + withdrawal.
    # Expected profit: sales(50000+25000) - expenses(15000) = 60000.
    # Capital/withdrawal must NOT affect profit.
    now = datetime.datetime.now(datetime.timezone.utc)
    session.add_all(
        [
            Transaction(
                business_id=business.id, account_id=account.id, category_id=sales_cat.id,
                type=TransactionType.sale, amount_cents=50000, currency="USD", occurred_at=now,
            ),
            Transaction(
                business_id=business.id, account_id=account.id, category_id=sales_cat.id,
                type=TransactionType.sale, amount_cents=25000, currency="USD", occurred_at=now,
            ),
            Transaction(
                business_id=business.id, account_id=account.id, category_id=expense_cat.id,
                type=TransactionType.expense, amount_cents=15000, currency="USD", occurred_at=now,
            ),
            Transaction(
                business_id=business.id, account_id=account.id,
                type=TransactionType.capital, amount_cents=100000, currency="USD", occurred_at=now,
            ),
            Transaction(
                business_id=business.id, account_id=account.id,
                type=TransactionType.withdrawal, amount_cents=20000, currency="USD", occurred_at=now,
            ),
        ]
    )
    session.commit()

    response = TestClient(app).get(
        f"/businesses/{business.id}/profit-loss", headers=auth_headers_for(owner)
    )

    assert response.status_code == 200
    assert response.json() == {
        "sales_cents": 75000,
        "expenses_cents": 15000,
        "profit_cents": 60000,
    }


def test_profit_loss_returns_zeros_for_business_without_transactions(business_chain):
    owner, business, _, _, _ = business_chain

    response = TestClient(app).get(
        f"/businesses/{business.id}/profit-loss", headers=auth_headers_for(owner)
    )

    assert response.status_code == 200
    assert response.json() == {"sales_cents": 0, "expenses_cents": 0, "profit_cents": 0}


def test_profit_loss_returns_404_for_unknown_business(session, business_chain):
    owner, _, _, _, _ = business_chain

    response = TestClient(app).get(
        f"/businesses/{uuid.uuid4()}/profit-loss", headers=auth_headers_for(owner)
    )

    assert response.status_code == 404
