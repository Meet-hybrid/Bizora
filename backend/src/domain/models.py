"""SQLAlchemy ORM models for Bizora domain (used for Alembic autogeneration).
Note: In strict Clean Architecture, pure domain entities would avoid ORM imports; here we define mapped models to let Alembic autogenerate migrations.
"""
from __future__ import annotations

import datetime
import uuid
from typing import List, Optional

from sqlalchemy import CHAR, DateTime, Integer, String, Text, Enum as SAEnum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def gen_uuid() -> str:
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=gen_uuid)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
    name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    hashed_password: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    businesses: Mapped[List["Business"]] = relationship("Business", back_populates="owner")


class Business(Base):
    __tablename__ = "businesses"

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=gen_uuid)
    owner_id: Mapped[str] = mapped_column(CHAR(36), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    owner: Mapped[User] = relationship("User", back_populates="businesses")
    accounts: Mapped[List["Account"]] = relationship("Account", back_populates="business")
    categories: Mapped[List["Category"]] = relationship("Category", back_populates="business")
    transactions: Mapped[List["Transaction"]] = relationship("Transaction", back_populates="business")


class AccountType(str):
    pass


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=gen_uuid)
    business_id: Mapped[str] = mapped_column(CHAR(36), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(SAEnum("cash", "bank", "other", name="account_type"), nullable=False, default="other")
    opening_balance_cents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    business: Mapped[Business] = relationship("Business", back_populates="accounts")
    transactions: Mapped[List["Transaction"]] = relationship("Transaction", back_populates="account")


class CategoryKind(str):
    pass


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=gen_uuid)
    business_id: Mapped[str] = mapped_column(CHAR(36), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(SAEnum("income", "expense", name="category_kind"), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    business: Mapped[Business] = relationship("Business", back_populates="categories")
    transactions: Mapped[List["Transaction"]] = relationship("Transaction", back_populates="category")


class TransactionType(str):
    pass


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=gen_uuid)
    business_id: Mapped[str] = mapped_column(CHAR(36), nullable=False)
    account_id: Mapped[str] = mapped_column(CHAR(36), nullable=False)
    category_id: Mapped[Optional[str]] = mapped_column(CHAR(36), nullable=True)
    type: Mapped[str] = mapped_column(SAEnum("sale", "expense", "capital", "withdrawal", name="transaction_type"), nullable=False)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    occurred_at: Mapped[datetime.datetime] = mapped_column(DateTime, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    business: Mapped[Business] = relationship("Business", back_populates="transactions")
    account: Mapped[Account] = relationship("Account", back_populates="transactions")
    category: Mapped[Optional[Category]] = relationship("Category", back_populates="transactions")
