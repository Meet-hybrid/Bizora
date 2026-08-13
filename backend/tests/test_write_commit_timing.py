"""Regression test: writes must be durable BEFORE the endpoint returns.

FastAPI runs the exit code of yield-dependencies (get_db's commit) AFTER the
response is sent. So a client that immediately reads what it just wrote can
race the commit and observe pre-write state — e.g. a freshly-signed-up user
hitting /auth/me with the brand-new token and getting 401. This was a real,
reproduced bug: signup -> /auth/me over real HTTP failed intermittently, and
the new row only became visible milliseconds after the 201 went out.

TestClient cannot catch this (it serializes dependency teardown before the
test continues, so the commit always lands first). These tests instead call
the endpoint functions DIRECTLY with a real session and assert the write is
visible from a SEPARATE session the moment the endpoint returns. If an
endpoint ever forgets its explicit commit, the row won't be visible here.
"""
from datetime import datetime, timezone

from db.repositories import (
    AccountRepository,
    BusinessRepository,
    CategoryRepository,
    TransactionRepository,
    UserRepository,
)
from db.session import SessionLocal
from domain.models import Account, AccountType, Business, Category, CategoryKind, User
from presentation.main import (
    create_account,
    create_business,
    create_category,
    create_transaction,
    signup,
)
from presentation.schemas import (
    AccountCreate,
    BusinessCreate,
    CategoryCreate,
    SignupRequest,
    TransactionCreate,
)


def _seed_owner(session) -> User:
    owner = User(email="owner@bizora.dev", name="Owner")
    session.add(owner)
    session.commit()
    return owner


def _seed_business(session, owner: User) -> Business:
    business = Business(owner_id=owner.id, name="Timing Biz")
    session.add(business)
    session.commit()
    return business


def test_signup_user_is_visible_from_another_session(session):
    payload = SignupRequest(
        email="timing@bizora.dev", name="Timing", password="super-secret-123"
    )

    signup(payload, db=session)

    other = SessionLocal()
    try:
        assert UserRepository(other).get_by_email("timing@bizora.dev") is not None
    finally:
        other.close()


def test_create_business_is_visible_from_another_session(session):
    owner = _seed_owner(session)

    create_business(BusinessCreate(name="Timing Shop"), current_user=owner, db=session)

    other = SessionLocal()
    try:
        businesses = BusinessRepository(other).list_for_owner(owner.id)
        assert len(businesses) == 1
        assert businesses[0].name == "Timing Shop"
    finally:
        other.close()


def test_create_account_is_visible_from_another_session(session):
    owner = _seed_owner(session)
    business = _seed_business(session, owner)

    create_account(
        business.id,
        AccountCreate(name="Cash", type=AccountType.cash),
        current_user=owner,
        db=session,
    )

    other = SessionLocal()
    try:
        accounts = AccountRepository(other).list_for_business(business.id)
        assert len(accounts) == 1
        assert accounts[0].name == "Cash"
    finally:
        other.close()


def test_create_category_is_visible_from_another_session(session):
    owner = _seed_owner(session)
    business = _seed_business(session, owner)

    create_category(
        business.id,
        CategoryCreate(name="Sales", kind=CategoryKind.income),
        current_user=owner,
        db=session,
    )

    other = SessionLocal()
    try:
        categories = CategoryRepository(other).list_for_business(business.id)
        assert len(categories) == 1
        assert categories[0].name == "Sales"
    finally:
        other.close()


def test_create_transaction_is_visible_from_another_session(session):
    owner = _seed_owner(session)
    business = _seed_business(session, owner)
    account = Account(business_id=business.id, name="Cash", type=AccountType.cash)
    category = Category(business_id=business.id, name="Sales", kind=CategoryKind.income)
    session.add_all([account, category])
    session.commit()

    payload = TransactionCreate(
        business_id=business.id,
        account_id=account.id,
        category_id=category.id,
        type="sale",
        amount_cents=5000,
        currency="NGN",
        occurred_at=datetime(2026, 8, 13, 12, 0, tzinfo=timezone.utc),
    )
    create_transaction(payload, current_user=owner, db=session)

    other = SessionLocal()
    try:
        transactions = TransactionRepository(other).list_for_business(business.id)
        assert len(transactions) == 1
        assert transactions[0].amount_cents == 5000
    finally:
        other.close()
