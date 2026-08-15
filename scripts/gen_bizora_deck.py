#!/usr/bin/env python3
"""Generate docs/Bizora_Domain_Architecture.pptx — the Bizora domain deck for Tuesday's pitch.

Reuses ~/Downloads/FoodTech_Domain_Architecture.pptx as the package skeleton
(theme, masters, layout, notes master, doc props) and replaces the slide +
notes content with Bizora's, in the yellow/gold palette used by the
use-case and class diagrams (#FFF2CC / #B8860B / #4d3800).

Usage:  python scripts/gen_bizora_deck.py [template.pptx] [output.pptx]
"""

import os
import re
import sys
import zipfile

EMU = 914400  # EMU per inch

# ---------------- palette (matches class & use-case diagrams) ----------------
BG        = "FFFDF5"   # warm near-white page
PANEL     = "FFF2CC"   # diagram fill
PANEL_ALT = "FFEBBB"   # slightly deeper cream
GOLD      = "B8860B"   # diagram stroke / accents
GOLD_DK   = "8A6508"
INK       = "4d3800"   # diagram text
MUTED     = "8A6D3B"
WHITE     = "FFFFFF"

FONT = "Segoe UI"


def E(inches: float) -> int:
    return int(inches * EMU)


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def run(text, sz=1400, b=False, i=False, color=INK, font=FONT):
    flags = (' b="1"' if b else "") + (' i="1"' if i else "")
    return (
        f'<a:r><a:rPr lang="en-US" sz="{sz}"{flags}>'
        f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
        f'<a:latin typeface="{font}" pitchFamily="34" charset="0"/>'
        f"</a:rPr><a:t>{esc(text)}</a:t></a:r>"
    )


def para(runs, align="l", before=80, after=80, bullet=False, color=INK):
    if bullet:
        ppr = f'<a:pPr algn="{align}" marL="228600" indent="-228600">'
        bullet_xml = '<a:buFont typeface="Arial" pitchFamily="34" charset="0"/><a:buChar char="•"/>'
    else:
        ppr = f'<a:pPr algn="{align}" marL="0" indent="0">'
        bullet_xml = "<a:buNone/>"
    spacing = ""
    if before:
        spacing += f'<a:spcBef><a:spcPts val="{before}"/></a:spcBef>'
    if after:
        spacing += f'<a:spcAft><a:spcPts val="{after}"/></a:spcAft>'
    return f"<a:p>{ppr}{spacing}{bullet_xml}</a:pPr>{''.join(runs)}<a:endParaRPr lang='en-US'/></a:p>"


def _geom(round_pct=None):
    if round_pct is None:
        return '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
    return (
        f'<a:prstGeom prst="roundRect"><a:avLst>'
        f'<a:gd name="adj" fmla="val {round_pct}"/></a:avLst></a:prstGeom>'
    )


def _fill(fill=None):
    return f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"


def _line(stroke=None, line_w=12700):
    if stroke:
        return (
            f'<a:ln w="{line_w}"><a:solidFill><a:srgbClr val="{stroke}"/></a:solidFill>'
            "<a:round/><a:headEnd/><a:tailEnd type=\"none\"/></a:ln>"
        )
    return "<a:ln><a:noFill/></a:ln>"


def sp_text(sid, x, y, w, h, paras, anchor="ctr", fill=None, stroke=None,
            round_pct=None, line_w=12700):
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Text {sid}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>'
        f"{_geom(round_pct)}{_fill(fill)}{_line(stroke, line_w)}</p:spPr>"
        f'<p:txBody><a:bodyPr wrap="square" rtlCol="0" anchor="{anchor}" '
        f'lIns="91440" tIns="45720" rIns="91440" bIns="45720"/>'
        f"<a:lstStyle/>{''.join(paras)}</p:txBody></p:sp>"
    )


def sp_rect(sid, x, y, w, h, fill, stroke=None, round_pct=None, line_w=12700):
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Shape {sid}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>'
        f"{_geom(round_pct)}{_fill(fill)}{_line(stroke, line_w)}</p:spPr>"
        "<p:txBody><a:bodyPr/><a:lstStyle/>"
        '<a:p><a:endParaRPr lang="en-US"/></a:p></p:txBody></p:sp>'
    )


def header(sid, kicker, title):
    """Standard content-slide header: gold kicker, dark title, gold underline."""
    return [
        sp_text(sid, 0.8, 0.42, 11.7, 0.35,
                [para([run(kicker, sz=1300, b=True, color=GOLD)])], anchor="b"),
        sp_text(sid + 1, 0.8, 0.72, 11.7, 0.62,
                [para([run(title, sz=2800, b=True, color=INK)])], anchor="b"),
        sp_rect(sid + 2, 0.82, 1.42, 2.2, 0.055, GOLD),
    ]


# ------------------------------- slide builders -------------------------------

def slide_title():
    sid = 2
    shapes = [
        sp_rect(sid, 0.5, 0.5, 12.33, 6.5, PANEL, stroke=GOLD, round_pct=6000, line_w=25400),
        sp_text(sid + 1, 0.9, 1.35, 11.5, 0.9,
                [para([run("BIZORA DOMAIN ARCHITECTURE", sz=1500, b=True, color=GOLD)],
                      align="ctr")]),
        sp_text(sid + 2, 0.9, 2.1, 11.5, 1.15,
                [para([run("Bizora", sz=5400, b=True, color=INK)], align="ctr"),
                 para([run("Your AI Business Mentor", sz=2200, i=True, color=GOLD_DK)],
                      align="ctr", before=60)]),
        sp_text(sid + 3, 1.4, 4.05, 10.5, 0.9,
                [para([run("& System Knowledge", sz=2600, b=True, color=GOLD)], align="ctr"),
                 para([run("Translating Real-World SME Business Management into Software Design",
                           sz=1500, color=MUTED)], align="ctr", before=120)]),
        sp_text(sid + 4, 1.4, 5.6, 10.5, 0.7,
                [para([run("teach · track · advise — replacing guesswork with clarity",
                           sz=1500, i=True, color=INK)], align="ctr")]),
    ]
    return shapes


def slide_domain_overview():
    sid = 2
    shapes = header(sid, "DOMAIN OVERVIEW", "The Core Mission")
    sid += 3
    shapes += [
        sp_text(sid, 0.8, 1.7, 11.7, 1.15, [
            para([run("“Giving small business owners an affordable mentor that teaches, tracks, "
                      "and advises — replacing guesswork with clarity.”",
                      sz=1800, i=True, color=INK)], align="ctr"),
        ], fill=PANEL, stroke=GOLD, round_pct=5000),
    ]
    cards = [
        ("Extreme Scale, Zero Structure",
         "96% of Nigerian businesses are SMEs — ~48% of GDP, ~84% of employment. Yet most keep no books at all."),
        ("High Mortality from Financial Blindness",
         "~80% fail within 5 years (NBS 2023). Top causes: no records, business money mixed with personal, no guidance."),
        ("Unpayable Expertise",
         "A consultant costs ₦100k+ per engagement — more than many owners earn in a month. AI makes a mentor affordable."),
    ]
    x = 0.8
    for title, body in cards:
        shapes += [
            sp_text(sid, x, 3.15, 3.7, 0.7,
                    [para([run(title, sz=1500, b=True, color=GOLD_DK)], align="ctr")]),
            sp_text(sid + 1, x + 0.12, 3.85, 3.46, 2.6,
                    [para([run(body, sz=1300, color=INK)], align="l")],
                    anchor="t"),
        ]
        sid += 2
        x += 3.9
    return shapes


def slide_sub_sectors():
    sid = 2
    shapes = header(sid, "INDUSTRY SUB-SECTORS", "The Commercial SME Ecosystem")
    sid += 3
    sectors = [
        ("Retail / Trade",
         "Focus", "High volume, low margin",
         "Books", "Notebook & memory",
         "Channel", "Market stalls, shops"),
        ("Food & Beverage (small)",
         "Focus", "Daily cash, perishable stock",
         "Books", "Cash-in-pocket",
         "Channel", "Counter, delivery"),
        ("Services",
         "Focus", "Repeat customers, appointments",
         "Books", "Diary & WhatsApp",
         "Channel", "Walk-ins, bookings"),
        ("Digital / Online sellers",
         "Focus", "Orders, inventory, delivery",
         "Books", "Chat history",
         "Channel", "Social platforms"),
    ]
    x = 0.8
    w = 2.85
    for name, f1, v1, f2, v2, f3, v3 in sectors:
        shapes += [
            sp_rect(sid, x, 1.75, w, 4.7, PANEL, stroke=GOLD, round_pct=6000),
            sp_text(sid + 1, x, 2.0, w, 0.85,
                    [para([run(name, sz=1400, b=True, color=GOLD_DK)], align="ctr")]),
            sp_text(sid + 2, x + 0.15, 2.95, w - 0.3, 3.3, [
                para([run(f1, sz=1200, b=True, color=GOLD)]),
                para([run(v1, sz=1200, color=INK)]),
                para([run(f2, sz=1200, b=True, color=GOLD)], before=160),
                para([run(v2, sz=1200, color=INK)]),
                para([run(f3, sz=1200, b=True, color=GOLD)], before=160),
                para([run(v3, sz=1200, color=INK)]),
            ], anchor="t"),
        ]
        sid += 3
        x += w + 0.2
    return shapes


def slide_new_vs_existing():
    sid = 2
    shapes = header(sid, "THE FINANCE TRACKER", "New vs Existing Businesses — Two Financial Models")
    sid += 3
    panels = [
        ("NEW BUSINESS",
         "Initial Capital · Additional Capital · Sales · Expenses · Withdrawals",
         "Core question",
         "“Am I growing, or burning my capital?”",
         "The model must separate owner money from operating money."),
        ("EXISTING BUSINESS",
         "Sales · Expenses · Profit / Loss",
         "Core question",
         "“Is my business actually profitable?”",
         "The model must compute and explain profit simply."),
    ]
    x = 0.8
    for tag, items, qlabel, q, note in panels:
        shapes += [
            sp_rect(sid, x, 1.75, 5.85, 4.15, PANEL, stroke=GOLD, round_pct=5000),
            sp_text(sid + 1, x, 2.0, 5.85, 0.6,
                    [para([run(tag, sz=1500, b=True, color=GOLD_DK)], align="ctr")]),
            sp_text(sid + 2, x + 0.3, 2.75, 5.25, 1.0,
                    [para([run(items, sz=1300, color=INK)], align="ctr")]),
            sp_text(sid + 3, x + 0.3, 3.95, 5.25, 0.45,
                    [para([run(qlabel, sz=1200, b=True, color=GOLD)], align="ctr")]),
            sp_text(sid + 4, x + 0.3, 4.35, 5.25, 0.7,
                    [para([run(q, sz=1500, b=True, i=True, color=INK)], align="ctr")]),
            sp_text(sid + 5, x + 0.3, 5.15, 5.25, 0.65,
                    [para([run(note, sz=1200, color=MUTED)], align="ctr")]),
        ]
        sid += 6
        x += 6.1
    shapes += [
        sp_text(sid, 0.8, 6.15, 11.7, 0.75, [
            para([run("One product must serve both — the difference is which questions matter, "
                      "not how money is recorded.", sz=1400, b=True, color=GOLD_DK)], align="ctr"),
        ], fill=PANEL_ALT, stroke=GOLD, round_pct=5000),
    ]
    return shapes


def slide_customer_dynamics():
    sid = 2
    shapes = header(sid, "CUSTOMER DYNAMICS", "The One-Person Company")
    sid += 3
    shapes += [
        sp_text(sid, 0.8, 1.7, 11.7, 0.9, [
            para([run("The owner is the whole company — accountant, marketer, HR, and operator "
                      "in one person.", sz=1600, i=True, color=INK)], align="ctr"),
        ], fill=PANEL, stroke=GOLD, round_pct=5000),
    ]
    sid += 1
    personas = [
        ("Aspiring Entrepreneur", "Has an idea, little money, no records yet. Needs to learn the basics and plan."),
        ("Side-Hustler", "Day job + business on the side. Needs speed and a phone-first tool."),
        ("Established Owner", "Years in, cash flowing. Needs insight and reporting, not bookkeeping."),
        ("Struggling Owner", "Survival mode. Needs plain answers right now, in plain language."),
    ]
    x = 0.8
    for name, desc in personas:
        shapes += [
            sp_rect(sid, x, 2.9, 2.85, 2.9, PANEL, stroke=GOLD, round_pct=6000),
            sp_text(sid + 1, x + 0.12, 3.1, 2.61, 0.75,
                    [para([run(name, sz=1300, b=True, color=GOLD_DK)], align="ctr")]),
            sp_text(sid + 2, x + 0.12, 3.9, 2.61, 1.7,
                    [para([run(desc, sz=1200, color=INK)], align="l")], anchor="t"),
        ]
        sid += 3
        x += 3.05
    shapes += [
        sp_text(sid, 0.8, 6.1, 11.7, 0.8, [
            para([run("Key insight: one person wears every hat — the product must be ONE tool, "
                      "not a suite.", sz=1400, b=True, color=GOLD_DK)], align="ctr"),
        ], fill=PANEL_ALT, stroke=GOLD, round_pct=5000),
    ]
    return shapes


def slide_operational_rules():
    sid = 2
    shapes = header(sid, "OPERATIONAL REALITIES", "Financial Rules That Govern the Design")
    sid += 3
    rules = [
        ("No Accounting Literacy",
         "The user must never need to know what a “debit” or “double-entry” is. "
         "Speak money-in / money-out."),
        ("Money Mixing",
         "Owners routinely mix personal and business cash. The model must separate "
         "capital and withdrawals without shame."),
        ("Phone-First, Low-Data",
         "Cheap Android + flaky network. The UI must be light, fast, and forgiving."),
        ("The Trust Deficit",
         "Owners won’t hand financials to a chatbot without seeing value first. "
         "AI must explain the numbers, not just answer."),
    ]
    positions = [(0.8, 1.75), (6.9, 1.75), (0.8, 4.35), (6.9, 4.35)]
    for (x, y), (title, body) in zip(positions, rules):
        shapes += [
            sp_rect(sid, x, y, 5.7, 2.35, PANEL, stroke=GOLD, round_pct=5000),
            sp_text(sid + 1, x + 0.25, y + 0.18, 5.2, 0.5,
                    [para([run(title, sz=1400, b=True, color=GOLD_DK)])]),
            sp_text(sid + 2, x + 0.25, y + 0.75, 5.2, 1.45,
                    [para([run(body, sz=1250, color=INK)], align="l")], anchor="t"),
        ]
        sid += 3
    return shapes


def slide_architecture():
    sid = 2
    shapes = header(sid, "SYSTEM ARCHITECTURE", "From Record to Advice")
    sid += 3
    flow = ["Business Owner", "React Web App", "FastAPI API", "PostgreSQL", "AI Mentor"]
    x = 0.8
    w = 2.05
    for i, label in enumerate(flow):
        shapes.append(
            sp_text(sid, x, 1.75, w, 1.0,
                    [para([run(label, sz=1200, b=True, color=GOLD_DK)], align="ctr")],
                    fill=PANEL, stroke=GOLD, round_pct=7000)
        )
        sid += 1
        x += w
        if i < len(flow) - 1:
            shapes.append(
                sp_text(sid, x + 0.06, 1.9, 0.45, 0.7,
                        [para([run("→", sz=1600, b=True, color=GOLD)], align="ctr")])
            )
            sid += 1
            x += 0.55
    shapes += [
        sp_text(sid, 0.8, 2.95, 11.7, 0.65, [
            para([run("Transactions → computed profit & loss → full business snapshot → "
                      "AI advice (gpt-4o-mini, no RAG for MVP)",
                      sz=1250, i=True, color=MUTED)], align="ctr"),
        ]),
    ]
    sid += 1
    panels = [
        ("Software — the brain",
         ["Auth-scoped ownership — one user, many businesses, zero leakage",
          "Transactions are events; P&L is computed, never stored",
          "Profit = sales − expenses; capital & withdrawals excluded",
          "Context injection — the business snapshot is the prompt"]),
        ("Infrastructure",
         ["React + Vite + TypeScript SPA",
          "FastAPI + SQLAlchemy 2.0 + Alembic",
          "PostgreSQL 16 (UUIDs, enums, real FKs)",
          "OpenAI gpt-4o-mini · future: Qdrant for the Learning Hub"]),
    ]
    x = 0.8
    for title, lines in panels:
        paras = [para([run(title, sz=1400, b=True, color=GOLD_DK)], before=40)]
        for ln in lines:
            paras.append(para([run(ln, sz=1200, color=INK)], bullet=True))
        shapes.append(
            sp_text(sid, x, 3.75, 5.85, 2.95, paras, anchor="t",
                    fill=PANEL, stroke=GOLD, round_pct=5000)
        )
        sid += 1
        x += 6.05
    return shapes


def slide_legacy_vs_bizora():
    sid = 2
    shapes = header(sid, "THE SHIFT", "Legacy vs Bizora — How Owners Run Their Books Today")
    sid += 3
    rows = [
        ("Records", "Notebook, memory, WhatsApp", "Structured, in minutes"),
        ("Profit & loss", "“I think I made profit”", "Computed P&L, always current"),
        ("Advice", "Generic tips, no context", "AI advice grounded in YOUR numbers"),
        ("Cost", "Consultant ₦100k+ / session", "Subscription, ₦-per-month"),
        ("Education", "Scattered YouTube", "Learning Hub (roadmap)"),
    ]
    shapes.append(sp_rect(sid, 0.8, 1.75, 5.85, 4.4, PANEL, stroke=GOLD, round_pct=4000))
    shapes.append(sp_rect(sid + 1, 6.95, 1.75, 5.85, 4.4, PANEL, stroke=GOLD, round_pct=4000))
    shapes.append(sp_text(sid + 2, 1.0, 1.95, 5.45, 0.5,
                          [para([run("TODAY", sz=1400, b=True, color=MUTED)], align="ctr")]))
    shapes.append(sp_text(sid + 3, 7.15, 1.95, 5.45, 0.5,
                          [para([run("WITH BIZORA", sz=1400, b=True, color=GOLD_DK)], align="ctr")]))
    sid += 4
    y = 2.6
    for label, old, new in rows:
        shapes += [
            sp_text(sid, 0.8, y, 5.85, 0.35,
                    [para([run(label, sz=1150, b=True, color=GOLD)])]),
            sp_text(sid + 1, 0.8, y + 0.3, 5.85, 0.45,
                    [para([run(old, sz=1200, color=INK)])]),
            sp_text(sid + 2, 6.95, y + 0.3, 5.85, 0.45,
                    [para([run(new, sz=1200, color=INK)])]),
        ]
        sid += 3
        y += 0.78
    shapes += [
        sp_text(sid, 0.8, 6.35, 11.7, 0.6, [
            para([run("Same owner, same business — the difference is the system.",
                      sz=1400, b=True, color=GOLD_DK)], align="ctr"),
        ], fill=PANEL_ALT, stroke=GOLD, round_pct=5000),
    ]
    return shapes


def slide_three_tests():
    sid = 2
    shapes = header(sid, "DESIGN THINKING", "The Three Tests — D, Not G")
    sid += 3
    tests = [
        ("USER DESIRABILITY",
         "Every owner asks “am I making profit?” and “what do I do next?” — daily, "
         "universally. Bizora answers both, in their language."),
        ("ECONOMIC VIABILITY",
         "Replaces a ₦100k+ consultant with a ₦-per-month subscription. 96% of "
         "businesses in Nigeria is the addressable market."),
        ("TECHNICAL FEASIBILITY",
         "Proven stack (FastAPI · React · PostgreSQL · OpenAI). The Finance Tracker "
         "and AI assistant are already built and clickable."),
    ]
    x = 0.8
    for title, body in tests:
        shapes += [
            sp_rect(sid, x, 1.75, 3.7, 4.15, PANEL, stroke=GOLD, round_pct=6000),
            sp_text(sid + 1, x, 2.0, 3.7, 0.6,
                    [para([run(title, sz=1400, b=True, color=GOLD_DK)], align="ctr")]),
            sp_text(sid + 2, x + 0.2, 2.85, 3.3, 2.9,
                    [para([run(body, sz=1250, color=INK)], align="l")], anchor="t"),
        ]
        sid += 3
        x += 3.9
    shapes += [
        sp_text(sid, 0.8, 6.15, 11.7, 0.75, [
            para([run("Desirable + Viable + Feasible — all three pass, so we build.",
                      sz=1400, b=True, color=GOLD_DK)], align="ctr"),
        ], fill=PANEL_ALT, stroke=GOLD, round_pct=5000),
    ]
    return shapes


def slide_takeaways():
    sid = 2
    shapes = header(sid, "KEY TAKEAWAYS", "Principles for Domain Mastery")
    sid += 3
    takeaways = [
        ("01", "Separate the Business from the Owner",
         "One user, many businesses. Every record is business-scoped — ownership is "
         "enforced in the API, never trusted to the client."),
        ("02", "Store Events, Derive the Story",
         "Transactions are events. P&L is computed from them, never stored — one "
         "source of truth, no drift."),
        ("03", "Meet the User’s Literacy Level",
         "The UI and the AI both translate finance into plain language. The domain’s "
         "job is to remove jargon, not add it."),
    ]
    x = 0.8
    for num, title, body in takeaways:
        shapes += [
            sp_rect(sid, x, 1.9, 3.7, 4.0, PANEL, stroke=GOLD, round_pct=6000),
            sp_text(sid + 1, x, 2.2, 3.7, 0.9,
                    [para([run(num, sz=3200, b=True, color=GOLD)], align="ctr")]),
            sp_text(sid + 2, x + 0.2, 3.15, 3.3, 0.85,
                    [para([run(title, sz=1400, b=True, color=GOLD_DK)], align="ctr")]),
            sp_text(sid + 3, x + 0.2, 4.05, 3.3, 1.7,
                    [para([run(body, sz=1200, color=INK)], align="l")], anchor="t"),
        ]
        sid += 4
        x += 3.9
    return shapes


def slide_docs_mapping():
    sid = 2
    shapes = header(sid, "FROM DOMAIN TO DOCUMENTATION", "The Design Artifacts")
    sid += 3
    docs = [
        ("USE CASE DIAGRAM", "What the owner can do — 9 use cases, one actor, auth required."),
        ("CLASS DIAGRAM", "5 core entities: User, Business, Account, Category, Transaction."),
        ("ACTIVITY FLOW", "Record a transaction: validate → save → P&L + history refresh."),
        ("ERD & SCHEMA", "PostgreSQL: UUIDs, enums, real FKs, business_profit view."),
    ]
    x = 0.8
    for title, body in docs:
        shapes += [
            sp_rect(sid, x, 1.9, 2.85, 3.3, PANEL, stroke=GOLD, round_pct=6000),
            sp_text(sid + 1, x + 0.12, 2.15, 2.61, 0.9,
                    [para([run(title, sz=1300, b=True, color=GOLD_DK)], align="ctr")]),
            sp_text(sid + 2, x + 0.15, 3.15, 2.55, 1.9,
                    [para([run(body, sz=1200, color=INK)], align="l")], anchor="t"),
        ]
        sid += 3
        x += 3.05
    shapes += [
        sp_text(sid, 0.8, 5.5, 11.7, 1.2, [
            para([run("Everything above ships in the repo — docs/uml-diagrams.md with "
                      "editable .drawio files (Lark Boards) + this deck.",
                      sz=1400, i=True, color=MUTED)], align="ctr"),
        ]),
    ]
    return shapes


# ------------------------------ notes / talking points ------------------------------

NOTES = {
    1: "30 seconds: “Bizora is your AI business mentor — a single product that teaches "
       "SME owners, tracks their finances, and advises them. This deck is the domain "
       "story behind it: who we serve, the realities that shape the design, and the "
       "architecture that delivers it.”",
    2: "Open with the numbers, not the idea: 96% of Nigerian businesses are SMEs; ~80% "
       "fail within five years — mostly from no records, no separation of business and "
       "personal money, and no affordable guidance. A consultant costs ₦100k+; the "
       "average owner can’t pay that. That gap is the mission.",
    3: "Show you understand the industry, not just the tech: retail traders, small "
       "food & beverage, service businesses, digital sellers. Different channels, "
       "different habits — but one shared truth: almost none keep books today.",
    4: "This slide maps to the product spec. New businesses need capital tracking "
       "(initial + additional, then withdrawals); existing businesses just need sales, "
       "expenses, and profit/loss. The tracker serves both models.",
    5: "The owner is the whole company. One product, not a suite. Personas show the "
       "range: from the aspiring entrepreneur to the struggling owner who needs a "
       "plain-language answer right now.",
    6: "Four rules that shaped every design decision: no accounting jargon, separate "
       "capital from spending, phone-first under low data, and earn trust before "
       "asking for numbers. If a design violates one, it’s wrong.",
    7: "Clean architecture: React SPA → FastAPI → PostgreSQL. Transactions are events; "
       "P&L is computed, never stored. The AI assistant gets a real business snapshot "
       "as its prompt — no RAG needed at this scale.",
    8: "The shift: notebook and guesswork become structured records and a computed "
       "P&L. Advice stops being generic and becomes grounded in the owner’s own "
       "numbers — at a subscription price, not consultant price.",
    9: "The mentor’s three tests. Desirable: every owner asks these questions daily. "
       "Viable: a ₦-per-month product replacing a ₦100k+ consultant, with 96% of "
       "businesses as the market. Feasible: it’s already built and clickable. "
       "All three pass → we build.",
    10: "Three principles to defend in any review: business-scoped ownership, "
        "events-not-balances, and plain language everywhere. If a reviewer pushes "
        "back, these are the reasons the design is what it is.",
    11: "Close by pointing at the docs: use case, class diagram, activity flow, ERD — "
        "all in the repo as editable .drawio files for Lark. The domain story isn’t "
        "just a slide; it’s the artifact trail behind the product.",
}


def notes_xml(n, text):
    paras = "".join(
        para([run(line, sz=1400, color=INK)], before=60, after=60) for line in text.split("\n")
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:notes xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        '<p:cSld><p:spTree>'
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
        '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Slide Image Placeholder"/>'
        '<p:cNvSpPr><a:spLocks noGrp="1" noRot="1" noChangeAspect="1"/></p:cNvSpPr>'
        '<p:nvPr><p:ph type="sldImg"/></p:nvPr></p:nvSpPr><p:spPr/></p:sp>'
        '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Notes Placeholder"/>'
        '<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
        '<p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr/>'
        f'<p:txBody><a:bodyPr/><a:lstStyle/>{paras}</p:txBody></p:sp>'
        "</p:spTree></p:cSld></p:notes>\n"
    )


def slide_xml(n, shapes):
    body = "".join(shapes)
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        f'<p:cSld name="Slide {n}">'
        f'<p:bg><p:bgPr><a:solidFill><a:srgbClr val="{BG}"/></a:solidFill></p:bgPr></p:bg>'
        "<p:spTree>"
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
        '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        f"{body}</p:spTree></p:cSld>"
        "<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>\n"
    )


SLIDES = [
    slide_title,
    slide_domain_overview,
    slide_sub_sectors,
    slide_new_vs_existing,
    slide_customer_dynamics,
    slide_operational_rules,
    slide_architecture,
    slide_legacy_vs_bizora,
    slide_three_tests,
    slide_takeaways,
    slide_docs_mapping,
]


def build(template_path, out_path):
    with zipfile.ZipFile(template_path) as zin:
        parts = {name: zin.read(name) for name in zin.namelist()}

    n_slides = len(SLIDES)

    # ---- replace slide + notes content, add any extra slides ----
    for i in range(1, n_slides + 1):
        parts[f"ppt/slides/slide{i}.xml"] = slide_xml(i, SLIDES[i - 1]()).encode("utf-8")
        parts[f"ppt/notesSlides/notesSlide{i}.xml"] = notes_xml(i, NOTES[i]).encode("utf-8")
        parts[f"ppt/slides/_rels/slide{i}.xml.rels"] = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" '
            'Target="../slideLayouts/slideLayout1.xml"/>'
            '<Relationship Id="rId2" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide" '
            f'Target="../notesSlides/notesSlide{i}.xml"/>'
            "</Relationships>\n"
        ).encode("utf-8")
        parts[f"ppt/notesSlides/_rels/notesSlide{i}.xml.rels"] = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesMaster" '
            'Target="../notesMasters/notesMaster1.xml"/>'
            '<Relationship Id="rId2" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" '
            f'Target="../slides/slide{i}.xml"/>'
            "</Relationships>\n"
        ).encode("utf-8")

    # ---- presentation.xml: point sldIdLst at the right number of slides ----
    pres = parts["ppt/presentation.xml"].decode("utf-8")
    sld_ids = "".join(
        f'<p:sldId id="{256 + i}" r:id="rId{2 + i}"/>' for i in range(n_slides)
    )
    pres = re.sub(
        r"<p:sldIdLst>.*?</p:sldIdLst>",
        f"<p:sldIdLst>{sld_ids}</p:sldIdLst>",
        pres,
        flags=re.S,
    )
    parts["ppt/presentation.xml"] = pres.encode("utf-8")

    # ---- presentation rels: one relationship per slide ----
    pres_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" '
        'Target="slideMasters/slideMaster1.xml"/>'
        + "".join(
            f'<Relationship Id="rId{2 + i}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" '
            f'Target="slides/slide{i + 1}.xml"/>'
            for i in range(n_slides)
        )
        + '<Relationship Id="rId99" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesMaster" '
        'Target="notesMasters/notesMaster1.xml"/>'
        '<Relationship Id="rId100" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/presProps" '
        'Target="presProps.xml"/>'
        '<Relationship Id="rId101" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/viewProps" '
        'Target="viewProps.xml"/>'
        '<Relationship Id="rId102" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" '
        'Target="theme/theme1.xml"/>'
        "</Relationships>\n"
    )
    parts["ppt/_rels/presentation.xml.rels"] = pres_rels.encode("utf-8")

    # ---- content types: override for every slide + notes slide ----
    ct = parts["[Content_Types].xml"].decode("utf-8")
    overrides = (
        '<Override PartName="/ppt/presentation.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
        '<Override PartName="/ppt/notesMasters/notesMaster1.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.presentationml.notesMaster+xml"/>'
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
        + "".join(
            f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType='
            '"application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
            f'<Override PartName="/ppt/notesSlides/notesSlide{i}.xml" ContentType='
            '"application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>'
            for i in range(1, n_slides + 1)
        )
        + '<Override PartName="/docProps/core.xml" ContentType='
        '"application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
    )
    ct = re.sub(r"<Override PartName=\"/ppt/presentation.xml\".*?</Types>",
                overrides + "</Types>", ct, flags=re.S)
    parts["[Content_Types].xml"] = ct.encode("utf-8")

    # ---- doc props ----
    core = parts["docProps/core.xml"].decode("utf-8")
    core = core.replace("<dc:title>PptxGenJS Presentation</dc:title>",
                        "<dc:title>Bizora Domain Architecture — Your AI Business Mentor</dc:title>")
    parts["docProps/core.xml"] = core.encode("utf-8")

    # ---- write output ----
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for name, data in parts.items():
            if name.endswith(".xml.rels") or name.endswith(".xml"):
                zout.writestr(name, data)
            else:
                zout.writestr(name, data)
    print(f"Wrote {out_path} ({n_slides} slides)")


if __name__ == "__main__":
    template = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Downloads/FoodTech_Domain_Architecture.pptx")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "docs", "Bizora_Domain_Architecture.pptx",
    )
    if not os.path.exists(template):
        sys.exit(f"Template not found: {template}")
    build(template, out)
