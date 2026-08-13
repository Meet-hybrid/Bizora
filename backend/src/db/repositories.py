"""Repository pattern (Infrastructure layer).

A repository owns ALL persistence queries for one model/aggregate.
Endpoints and services call repositories — they never write SQLAlchemy
queries themselves. This:

- keeps SQL in one place per model
- makes services testable with fakes (just swap the repository)
- keeps the domain clean of infrastructure details

Each repository takes the session from ``get_db`` in its constructor.
"""
import datetime
from typing import Generic, List, Optional, TypeVar

from sqlalchemy.orm import Session

from domain.models import (
    Account,
    Business,
    Category,
    Transaction,
    TransactionType,
    User,
)

T = TypeVar("T")


class BaseRepository(Generic[T]):
    """Shared CRUD operations for any model."""

    model: type = None  # subclasses set this

    def __init__(self, db: Session):
        self.db = db

    def add(self, entity: T) -> T:
        """Persist a new entity. Does NOT commit — the Unit of Work (get_db) does."""
        self.db.add(entity)
        self.db.flush()  # assign id/constraints now, commit later
        return entity

    def get(self, entity_id) -> Optional[T]:
        return self.db.get(self.model, entity_id)

    def list_all(self) -> List[T]:
        return self.db.query(self.model).all()


class UserRepository(BaseRepository[User]):
    model = User

    def get_by_email(self, email: str) -> Optional[User]:
        return self.db.query(User).filter(User.email == email).first()


class BusinessRepository(BaseRepository[Business]):
    model = Business

    def list_for_owner(self, owner_id) -> List[Business]:
        return (
            self.db.query(Business)
            .filter(Business.owner_id == owner_id)
            .order_by(Business.created_at)
            .all()
        )


class AccountRepository(BaseRepository[Account]):
    model = Account

    def list_for_business(self, business_id) -> List[Account]:
        # Alphabetical — reference lists (dropdowns) read best sorted by name.
        return (
            self.db.query(Account)
            .filter(Account.business_id == business_id)
            .order_by(Account.name)
            .all()
        )


class CategoryRepository(BaseRepository[Category]):
    model = Category

    def list_for_business(self, business_id) -> List[Category]:
        # Alphabetical — reference lists (dropdowns) read best sorted by name.
        return (
            self.db.query(Category)
            .filter(Category.business_id == business_id)
            .order_by(Category.name)
            .all()
        )


class TransactionRepository(BaseRepository[Transaction]):
    model = Transaction

    def list_for_business(
        self,
        business_id,
        transaction_type: Optional[TransactionType] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
    ) -> List[Transaction]:
        """Transactions for a business, newest first, optionally filtered.

        Filtering happens in the SQL WHERE clause (not in Python) so it can
        use the indexes we defined on the model: idx_business_type and
        idx_business_occurred_at. Passing no filters returns everything.
        """
        query = self.db.query(Transaction).filter(Transaction.business_id == business_id)
        if transaction_type is not None:
            query = query.filter(Transaction.type == transaction_type)
        if date_from is not None:
            query = query.filter(Transaction.occurred_at >= date_from)
        if date_to is not None:
            query = query.filter(Transaction.occurred_at <= date_to)
        return query.order_by(Transaction.occurred_at.desc()).all()
