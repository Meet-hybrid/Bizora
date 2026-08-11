"""TDD cycle: repository pattern against real Postgres (bizora_test).

These tests define the data-access contract: repositories hide SQLAlchemy
from the rest of the app, and services consume repository results.
"""
import datetime

from domain.models import (
    Account,
    AccountType,
    Business,
    Category,
    CategoryKind,
    Transaction,
    TransactionType,
    User,
)

from application.services.finance import ProfitLoss, calculate_profit_loss
from db.repositories import BusinessRepository, TransactionRepository, UserRepository


def _make_user(session, email: str = "ada@bizora.dev") -> User:
    user = User(email=email, name="Ada")
    session.add(user)
    session.commit()
    return user


def _make_business(session, owner: User, name: str = "Ada's Shop") -> Business:
    business = Business(owner_id=owner.id, name=name)
    session.add(business)
    session.commit()
    return business


def test_user_repository_get_by_email(session):
    repo = UserRepository(session)
    repo.add(User(email="ada@bizora.dev", name="Ada"))
    session.commit()

    found = repo.get_by_email("ada@bizora.dev")
    assert found is not None
    assert found.name == "Ada"

    assert repo.get_by_email("nobody@bizora.dev") is None


def test_business_repository_lists_for_owner(session):
    owner = _make_user(session)
    _make_business(session, owner, name="Shop A")
    _make_business(session, owner, name="Shop B")

    repo = BusinessRepository(session)
    businesses = repo.list_for_owner(owner.id)

    assert {b.name for b in businesses} == {"Shop A", "Shop B"}


def test_business_repository_does_not_leak_other_owners(session):
    owner_a = _make_user(session, email="a@bizora.dev")
    owner_b = _make_user(session, email="b@bizora.dev")
    _make_business(session, owner_a, name="A's Shop")
    _make_business(session, owner_b, name="B's Shop")

    only_a = BusinessRepository(session).list_for_owner(owner_a.id)
    assert [b.name for b in only_a] == ["A's Shop"]


def test_transaction_repository_lists_for_business(session):
    owner = _make_user(session)
    business = _make_business(session, owner)
    account = Account(business_id=business.id, name="Cash", type=AccountType.cash)
    session.add(account)
    session.commit()

    repo = TransactionRepository(session)
    repo.add(
        Transaction(
            business_id=business.id,
            account_id=account.id,
            type=TransactionType.sale,
            amount_cents=5000,
            currency="USD",
            occurred_at=datetime.datetime.now(datetime.timezone.utc),
        )
    )
    repo.add(
        Transaction(
            business_id=business.id,
            account_id=account.id,
            type=TransactionType.expense,
            amount_cents=2000,
            currency="USD",
            occurred_at=datetime.datetime.now(datetime.timezone.utc),
        )
    )
    session.commit()

    transactions = repo.list_for_business(business.id)
    assert len(transactions) == 2
    assert {t.type for t in transactions} == {TransactionType.sale, TransactionType.expense}


def test_profit_loss_from_repository_transactions(session):
    """Integration: repository feeds the pure Profit/Loss service."""
    owner = _make_user(session)
    business = _make_business(session, owner)
    account = Account(business_id=business.id, name="Cash", type=AccountType.cash)
    sales_cat = Category(business_id=business.id, name="Sales", kind=CategoryKind.income)
    session.add_all([account, sales_cat])
    session.commit()

    repo = TransactionRepository(session)
    for cents in (50000, 25000):
        repo.add(
            Transaction(
                business_id=business.id,
                account_id=account.id,
                category_id=sales_cat.id,
                type=TransactionType.sale,
                amount_cents=cents,
                currency="USD",
                occurred_at=datetime.datetime.now(datetime.timezone.utc),
            )
        )
    repo.add(
        Transaction(
            business_id=business.id,
            account_id=account.id,
            type=TransactionType.expense,
            amount_cents=15000,
            currency="USD",
            occurred_at=datetime.datetime.now(datetime.timezone.utc),
        )
    )
    session.commit()

    result = calculate_profit_loss(repo.list_for_business(business.id))
    assert result == ProfitLoss(sales_cents=75000, expenses_cents=15000, profit_cents=60000)
