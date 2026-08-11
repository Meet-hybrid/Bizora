"""TDD cycle 1: Profit/Loss calculation — the core rule of the Finance Tracker.

The business rule under test:
  profit = sales - expenses
  capital and withdrawals are OWNER money movements, not income/expense,
  so they must NOT affect profit.

We test a pure service function (no database, no HTTP) — the fastest
possible TDD loop, and the exact rule the future /profit endpoint will use.
"""
from dataclasses import dataclass

from domain.models import TransactionType

from application.services.finance import ProfitLoss, calculate_profit_loss


@dataclass(frozen=True)
class StubTransaction:
    """Minimal stand-in for a Transaction: only the fields the rule needs.

    Using a stub keeps the test independent of the ORM model — if the
    ORM changes, the business rule tests still describe the rule.
    """

    type: TransactionType
    amount_cents: int


def test_empty_transactions_mean_zero_profit():
    assert calculate_profit_loss([]) == ProfitLoss(0, 0, 0)


def test_single_sale_is_all_profit():
    txs = [StubTransaction(TransactionType.sale, 5000)]
    assert calculate_profit_loss(txs) == ProfitLoss(5000, 0, 5000)


def test_profit_is_sales_minus_expenses():
    txs = [
        StubTransaction(TransactionType.sale, 10000),
        StubTransaction(TransactionType.expense, 3000),
    ]
    assert calculate_profit_loss(txs) == ProfitLoss(10000, 3000, 7000)


def test_multiple_sales_and_expenses_are_summed():
    txs = [
        StubTransaction(TransactionType.sale, 10000),
        StubTransaction(TransactionType.sale, 5000),
        StubTransaction(TransactionType.expense, 2000),
        StubTransaction(TransactionType.expense, 1000),
    ]
    assert calculate_profit_loss(txs) == ProfitLoss(15000, 3000, 12000)


def test_capital_and_withdrawals_do_not_affect_profit():
    """Owner putting money in / taking money out is NOT profit."""
    txs = [
        StubTransaction(TransactionType.capital, 100000),
        StubTransaction(TransactionType.sale, 20000),
        StubTransaction(TransactionType.expense, 5000),
        StubTransaction(TransactionType.withdrawal, 30000),
    ]
    assert calculate_profit_loss(txs) == ProfitLoss(20000, 5000, 15000)


def test_expenses_can_exceed_sales_producing_loss():
    txs = [
        StubTransaction(TransactionType.sale, 2000),
        StubTransaction(TransactionType.expense, 9000),
    ]
    assert calculate_profit_loss(txs) == ProfitLoss(2000, 9000, -7000)
