"""Finance use-case services (Application layer).

These are the business operations the Finance Tracker exposes:
calculate profit/loss from a business's transactions.

Application layer rules (Clean Architecture):
- Depends on the domain (models, enums) — never the other way around.
- Contains no FastAPI/HTTP code and no SQL.
"""
from dataclasses import dataclass
from typing import Iterable

from domain.models import Transaction, TransactionType


@dataclass(frozen=True)
class ProfitLoss:
    """Result of a profit/loss calculation, in integer minor units (cents).

    Named fields instead of a tuple so callers never mix up the values —
    in money code, `result[1]` vs `result[2]` confusion is a real bug.
    """

    sales_cents: int
    expenses_cents: int
    profit_cents: int


def calculate_profit_loss(transactions: Iterable[Transaction]) -> ProfitLoss:
    """Total sales, expenses and profit for a list of transactions.

    Business rule: profit = sales - expenses. Capital and withdrawals are
    owner money movements (not income/expense), so they are ignored here.
    """
    sales_cents = 0
    expenses_cents = 0
    for txn in transactions:
        if txn.type == TransactionType.sale:
            sales_cents += txn.amount_cents
        elif txn.type == TransactionType.expense:
            expenses_cents += txn.amount_cents
    return ProfitLoss(sales_cents, expenses_cents, sales_cents - expenses_cents)
