"""AI Business Assistant — TDD.

Contract for POST /businesses/{id}/assistant:
- 200 {reply: str} for an authenticated owner with a question
- The LLM call is INJECTED — tests use a fake, never the real API
- 401 without a token; 404 for a foreign/unknown business; 422 blank message
- 503 when OPENAI_API_KEY isn't configured (the real-client path)

Service (application/services/assistant.py):
- build_business_context renders profit/loss, accounts, categories, and
  recent transactions into a snapshot the LLM can read
- ask_assistant sends system + user messages and returns the reply
"""
import datetime

import openai
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from application.services.assistant import (
    SYSTEM_PROMPT,
    ask_assistant,
    build_business_context,
)
from application.services.finance import calculate_profit_loss
from domain.models import Transaction, TransactionType, User

from helpers import auth_headers_for

from presentation.main import _llm_client, app


# --- fake LLM client -------------------------------------------------------


class _FakeMessage:
    def __init__(self, content):
        self.content = content


class _FakeChoice:
    def __init__(self, content):
        self.message = _FakeMessage(content)


class _FakeChatCompletion:
    def __init__(self, content):
        self.choices = [_FakeChoice(content)]


class FakeLLMClient:
    """Mimics the exact OpenAI surface ask_assistant uses, recording the request:

        client.chat.completions.create(model=..., messages=[...])
            -> response.choices[0].message.content
    """

    def __init__(self, reply="Based on your data, your profit is healthy."):
        self._reply = reply
        self.sent_messages = None
        self.sent_model = None

    class _Completions:
        def __init__(self, outer):
            self._outer = outer

        def create(self, **kwargs):
            self._outer.sent_messages = kwargs.get("messages")
            self._outer.sent_model = kwargs.get("model")
            return _FakeChatCompletion(self._outer._reply)

    class _Chat:
        def __init__(self, outer):
            self.completions = FakeLLMClient._Completions(outer)

    @property
    def chat(self):
        return FakeLLMClient._Chat(self)


class _FailingLLMClient:
    """LLM client whose call raises an OpenAI API error (simulates an outage:
    quota exhausted, rate limit, network failure)."""

    class _Completions:
        def create(self, **kwargs):
            raise openai.APIError("simulated provider outage", request=None, body=None)

    class _Chat:
        def __init__(self):
            self.completions = _FailingLLMClient._Completions()

    @property
    def chat(self):
        return _FailingLLMClient._Chat()


@pytest.fixture()
def fake_llm():
    """Point the app's _llm_client dependency at a fake for one test."""
    fake = FakeLLMClient()
    app.dependency_overrides[_llm_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(_llm_client, None)


# --- endpoint contract -----------------------------------------------------


def test_assistant_returns_reply_for_owner(session, business_chain, fake_llm):
    owner, business, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{business.id}/assistant",
        json={"message": "How is my business doing?"},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 200
    assert response.json() == {"reply": fake_llm._reply}


def test_assistant_requires_auth(session, business_chain, fake_llm):
    _, business, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{business.id}/assistant", json={"message": "Hi"}
    )

    assert response.status_code == 401


def test_assistant_returns_404_for_foreign_business(session, business_chain, fake_llm):
    _, business, _, _, _ = business_chain
    intruder = User(email="sneaky@bizora.dev", name="Sneaky")
    session.add(intruder)
    session.commit()

    response = TestClient(app).post(
        f"/businesses/{business.id}/assistant",
        json={"message": "Hi"},
        headers=auth_headers_for(intruder),
    )

    assert response.status_code == 404


def test_assistant_rejects_blank_message(session, business_chain, fake_llm):
    owner, business, _, _, _ = business_chain

    response = TestClient(app).post(
        f"/businesses/{business.id}/assistant",
        json={"message": "   "},
        headers=auth_headers_for(owner),
    )

    assert response.status_code == 422


def test_assistant_sends_business_context_to_llm(session, business_chain, fake_llm):
    """The injected fake records exactly what the endpoint asked the model."""
    owner, business, account, sales_cat, _ = business_chain
    session.add(
        Transaction(
            business_id=business.id,
            account_id=account.id,
            category_id=sales_cat.id,
            type=TransactionType.sale,
            amount_cents=50000,
            currency="USD",
            occurred_at=datetime.datetime.now(datetime.timezone.utc),
        )
    )
    session.commit()

    TestClient(app).post(
        f"/businesses/{business.id}/assistant",
        json={"message": "What were my sales?"},
        headers=auth_headers_for(owner),
    )

    assert fake_llm.sent_model  # the configured model was passed through
    assert [m["role"] for m in fake_llm.sent_messages] == ["system", "user"]
    user_content = fake_llm.sent_messages[1]["content"]
    assert "Chain Shop" in user_content  # the business's data is in the prompt
    assert "What were my sales?" in user_content


# --- service: context snapshot ---------------------------------------------


def test_build_business_context_contains_finance_snapshot(session, business_chain):
    owner, business, account, sales_cat, expense_cat = business_chain
    now = datetime.datetime.now(datetime.timezone.utc)
    txs = [
        Transaction(
            business_id=business.id, account_id=account.id, category_id=sales_cat.id,
            type=TransactionType.sale, amount_cents=50000, currency="USD",
            occurred_at=now, description="Walk-in sale",
        ),
        Transaction(
            business_id=business.id, account_id=account.id, category_id=expense_cat.id,
            type=TransactionType.expense, amount_cents=15000, currency="USD",
            occurred_at=now, description="Rent",
        ),
    ]
    session.add_all(txs)
    session.commit()

    context = build_business_context(
        business, [account], [sales_cat, expense_cat], txs, calculate_profit_loss(txs)
    )

    assert "Chain Shop" in context
    assert "500.00 NGN" in context  # sale amount rendered from cents (fixture business defaults to NGN)
    assert "Profit: 350.00 NGN" in context  # 500 - 150, computed from the data
    assert "sale" in context
    assert "Walk-in sale" in context
    assert "Sales" in context  # category names (not raw UUIDs)
    assert "Rent" in context


def test_build_business_context_handles_empty_business(session, business_chain):
    _, business, _, _, _ = business_chain

    context = build_business_context(business, [], [], [], calculate_profit_loss([]))

    assert "Chain Shop" in context
    assert "0.00 NGN" in context  # fixture business defaults to NGN


# --- service: prompt + reply -----------------------------------------------


def test_ask_assistant_sends_system_prompt_and_returns_reply():
    fake = FakeLLMClient(reply="Yes — expenses are under control.")

    reply = ask_assistant(
        "Are my expenses too high?", "Business: Shop\nProfit: 100.00 USD", fake
    )

    assert reply == "Yes — expenses are under control."
    assert fake.sent_messages[0]["role"] == "system"
    assert SYSTEM_PROMPT in fake.sent_messages[0]["content"]
    user_content = fake.sent_messages[1]["content"]
    assert "Business: Shop" in user_content
    assert "Are my expenses too high?" in user_content


# --- provider failure path -------------------------------------------------


def test_assistant_maps_llm_failure_to_clean_502(session, business_chain):
    """A provider outage (quota, rate limit, network) must be a clean 502 —
    never a raw 500 that leaks provider internals."""
    owner, business, _, _, _ = business_chain
    app.dependency_overrides[_llm_client] = lambda: _FailingLLMClient()

    try:
        response = TestClient(app).post(
            f"/businesses/{business.id}/assistant",
            json={"message": "How am I doing?"},
            headers=auth_headers_for(owner),
        )
    finally:
        app.dependency_overrides.pop(_llm_client, None)

    assert response.status_code == 502
    assert "unavailable" in response.json()["detail"].lower()


# --- no-key path -----------------------------------------------------------


def test_llm_client_requires_api_key(monkeypatch):
    """Without OPENAI_API_KEY the real client path is a clean 503, not a crash."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(HTTPException) as exc:
        _llm_client()

    assert exc.value.status_code == 503
