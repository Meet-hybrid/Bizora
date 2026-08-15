# Bizora — Tuesday Pitch Script

**Deck:** `docs/Bizora_Domain_Architecture.pptx` (11 slides, yellow/gold palette)
**Full talking points** for every slide live in the deck's **speaker notes** (View → Notes in PowerPoint / Lark).
This page is the 2-minute version — the arc to remember, plus the numbers to hit.

---

## The arc (one sentence per slide)

1. **Title** — Bizora is your AI business mentor: it teaches, tracks, and advises.
2. **Domain overview** — 96% of Nigerian businesses are SMEs; ~80% fail within 5 years; a consultant costs ₦100k+. That gap is the mission.
3. **Sub-sectors** — retail, food & beverage, services, digital sellers — different habits, one shared truth: nobody keeps books.
4. **New vs existing businesses** — capital tracking for new, sales/expenses/P&L for existing. One product, both models.
5. **Customer dynamics** — the owner is the whole company. One tool, not a suite.
6. **Operational rules** — no jargon, separate capital from spending, phone-first, earn trust before asking for numbers.
7. **Architecture** — React → FastAPI → PostgreSQL. Transactions are events; P&L is computed; the AI reads a real business snapshot.
8. **Legacy vs Bizora** — notebook and guesswork become structured records and computed P&L, at a subscription price.
9. **The three tests** — desirable, viable, feasible → all three pass, so we build.
10. **Takeaways** — business-scoped ownership, events-not-balances, plain language everywhere.
11. **Docs** — use case, class diagram, activity flow, ERD — all in the repo as editable `.drawio` for Lark.

---

## The numbers to hit (memorize these)

| Stat | Value |
|---|---|
| SMEs as % of Nigerian businesses | **96%** |
| SME share of employment | ~84% |
| SME share of GDP | ~48% |
| SMEs failing within 5 years (NBS 2023) | **~80%** |
| Typical consultant engagement | ₦100k+ per session |
| Bizora's price | ₦-per-month subscription |

## The one-liner

> "Bizora is your AI business mentor — a single product that teaches small business
> owners, tracks their finances, and advises them from their own numbers."

## The three tests (if asked "why build this?")

1. **Desirable** — every owner asks "am I making profit?" daily. Universal, felt pain.
2. **Viable** — a ₦-per-month product replacing a ₦100k+ consultant, with 96% of businesses as the market.
3. **Feasible** — already built and clickable: FastAPI + React + PostgreSQL + OpenAI, 99 tests.

## Honest caveats (if pushed)

- The AI assistant **works but the OpenAI account needs billing credits** for live answers (UI already handles the graceful 502).
- Roadmap after the pitch: pagination, friendly names in history, error middleware, CI — then the Learning Hub (Qdrant) and Insights.
