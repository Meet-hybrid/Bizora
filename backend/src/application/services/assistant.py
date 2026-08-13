"""AI Business Assistant (Application layer).

Pure logic around one idea: give the LLM the business's REAL numbers and
let it answer as a mentor. Two functions:

- ``build_business_context``: renders the business's finance data
  (profit/loss, accounts, categories, recent transactions) into a compact
  text snapshot. No I/O — pure data -> text.

- ``ask_assistant``: sends the snapshot + the user's question to the LLM
  through an INJECTED client and returns the reply. The client is injected
  (not created here) so tests can fake it — tests never hit the real API
  and never need an API key.

Why no RAG for the MVP: a business's finance data is small (hundreds of
rows). Injecting the whole snapshot is cheaper and more accurate than
retrieval. Embeddings + vector search become worth it when the context
outgrows the prompt window.
"""
import os

from application.services.finance import ProfitLoss

# How many recent transactions the snapshot shows — keeps the prompt bounded.
MAX_TRANSACTIONS = 20

# Read at import time (same pattern as TOKEN_EXPIRE_MINUTES in auth).
ASSISTANT_MODEL = os.getenv("ASSISTANT_MODEL", "gpt-4o-mini")

SYSTEM_PROMPT = (
    "You are Bizora, an AI business mentor for small business owners and "
    "entrepreneurs. Answer the user's question about their business using "
    "ONLY the data provided. Be friendly, practical, and concrete. Money "
    "amounts are in the business's currency. If the data does not contain "
    "the answer, say so and suggest what to track."
)


def _money(cents: int, currency: str) -> str:
    """Render integer cents as a readable amount: 35000 -> '350.00 USD'."""
    return f"{cents / 100:,.2f} {currency}"


def build_business_context(
    business, accounts, categories, transactions, profit_loss: ProfitLoss
) -> str:
    """Render the business's finance data as a compact text snapshot.

    The LLM reads this. It includes the numbers that answer most questions:
    profit/loss, where money lives, how transactions are labelled, and the
    recent activity behind it all.
    """
    lines = []
    lines.append(f"Business: {business.name}")
    lines.append(f"Currency: {business.currency}")
    lines.append("")
    lines.append("Profit & Loss (all time):")
    lines.append(f"- Sales: {_money(profit_loss.sales_cents, business.currency)}")
    lines.append(f"- Expenses: {_money(profit_loss.expenses_cents, business.currency)}")
    lines.append(f"- Profit: {_money(profit_loss.profit_cents, business.currency)}")
    lines.append("")
    lines.append("Accounts:")
    for account in accounts:
        lines.append(
            f"- {account.name} ({account.type.value}): opening balance "
            f"{_money(account.opening_balance_cents, business.currency)}"
        )
    lines.append("")
    lines.append("Categories:")
    for category in categories:
        lines.append(f"- {category.name} ({category.kind.value})")
    lines.append("")
    lines.append(f"Recent transactions (newest first, up to {MAX_TRANSACTIONS}):")
    category_names = {category.id: category.name for category in categories}
    for txn in transactions[:MAX_TRANSACTIONS]:
        when = txn.occurred_at.strftime("%Y-%m-%d")
        category = category_names.get(txn.category_id, "uncategorized")
        description = f" — {txn.description}" if txn.description else ""
        lines.append(
            f"- {when}: {txn.type.value} of "
            f"{_money(txn.amount_cents, business.currency)} ({category}){description}"
        )
    return "\n".join(lines)


def ask_assistant(question: str, context: str, client) -> str:
    """Ask the LLM a question about the business, returning its reply.

    ``client`` is injected (an OpenAI client in production, a fake in
    tests). It must expose ``chat.completions.create(model=..., messages=...)``.
    """
    response = client.chat.completions.create(
        model=ASSISTANT_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "Here is the business's current data:\n"
                    f"{context}\n\nQuestion: {question}"
                ),
            },
        ],
    )
    return response.choices[0].message.content or ""
