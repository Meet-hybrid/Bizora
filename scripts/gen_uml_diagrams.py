"""Generate editable .drawio (draw.io / diagrams.net) UML diagrams for Bizora.

Produces docs/diagrams/{class,usecase,activity}-diagram.drawio.

These files open and edit natively in Lark:
  - Lark Boards: open a board -> "..." (More) -> Import -> pick the .drawio
  - Lark pages: the "+" menu's Flowchart/UML diagram editor is draw.io inside
  - Or anywhere draw.io runs (desktop app, app.diagrams.net)

Layout mirrors the code merged on main (PRs #1-#10). Re-run anytime the
domain changes:

    python scripts/gen_uml_diagrams.py
"""
import html
import os

OUT = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "docs", "diagrams")
)

INK = "#1f1f1f"


def esc(s):
    return html.escape(s, quote=True)


def mxfile(diagram_name, page_w, page_h, body):
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<mxfile host="app.diagrams.net" agent="Codebuff" version="24.0.0" type="device">\n'
        f'  <diagram id="{diagram_name}" name="{esc(diagram_name)}">\n'
        '    <mxGraphModel dx="0" dy="0" grid="1" gridSize="10" guides="1" '
        'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
        f'pageWidth="{page_w}" pageHeight="{page_h}" math="0" shadow="0">\n'
        "      <root>\n"
        '        <mxCell id="0" />\n'
        '        <mxCell id="1" parent="0" />\n'
        f"{body}"
        "      </root>\n"
        "    </mxGraphModel>\n"
        "  </diagram>\n"
        "</mxfile>\n"
    )


def node(cid, value, style, x, y, w, h):
    return (
        f'        <mxCell id="{cid}" value="{esc(value)}" style="{style}" '
        f'vertex="1" parent="1">\n'
        f'          <mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry" />\n'
        "        </mxCell>\n"
    )


def edge(eid, src, tgt, style, value=""):
    val = f' value="{esc(value)}"' if value else ""
    return (
        f'        <mxCell id="{eid}"{val} style="{style}" edge="1" parent="1" '
        f'source="{src}" target="{tgt}">\n'
        '          <mxGeometry relative="1" as="geometry" />\n'
        "        </mxCell>\n"
    )


def text_node(cid, value, x, y, w, h, fsize=11, bold=False):
    style = (
        "text;html=1;align=center;verticalAlign=middle;"
        f"fontSize={fsize};" + ("fontStyle=1;" if bold else "")
    )
    return node(cid, value, style, x, y, w, h)


# ---------------------------------------------------------------- class diagram

def class_diagram():
    page_w, page_h = 1180, 720
    body = []

    classes = [
        ("User", 60, 70, 280, [
            "+UUID id", "+str email", "+str name",
            "+str hashed_password", "+datetime created_at"]),
        ("Business", 60, 400, 280, [
            "+UUID id", "+UUID owner_id", "+str name",
            "+str currency", "+datetime created_at"]),
        ("Account", 460, 70, 300, [
            "+UUID id", "+UUID business_id", "+str name",
            "+AccountType type", "+int opening_balance_cents",
            "+datetime created_at"]),
        ("Category", 820, 70, 300, [
            "+UUID id", "+UUID business_id", "+str name",
            "+CategoryKind kind", "+datetime created_at"]),
        ("Transaction", 460, 400, 300, [
            "+UUID id", "+UUID business_id", "+UUID account_id",
            "+UUID category_id", "+TransactionType type",
            "+int amount_cents", "+str currency",
            "+datetime occurred_at", "+str description",
            "+datetime created_at"]),
    ]

    style_box = (
        "rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=top;"
        "spacing=12;spacingTop=6;fillColor=#EAF2FB;strokeColor=#2F6FB2;"
        "fontColor=#14365C;fontSize=13;"
    )
    ids = {}
    for i, (title, x, y, w, attrs) in enumerate(classes, start=1):
        cid = f"c{i}"
        ids[title] = cid
        h = 52 + len(attrs) * 22
        value = f"<b>{title}</b><hr size='1'/>{'<br/>'.join(f'&nbsp;&nbsp;{a}' for a in attrs)}"
        body.append(node(cid, value, style_box, x, y, w, h))

    edge_style = (
        "edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;"
        f"strokeColor={INK};endArrow=block;endFill=1;fontSize=12;"
    )
    rels = [
        ("c1", "c2", "owns", "1", "*"),        # User -> Business
        ("c2", "c3", "has", "1", "*"),         # Business -> Account
        ("c2", "c4", "has", "1", "*"),         # Business -> Category
        ("c2", "c5", "records", "1", "*"),     # Business -> Transaction
        ("c3", "c5", "goes through", "1", "*"),  # Account -> Transaction
        ("c4", "c5", "classifies", "0..1", "*"), # Category -> Transaction
    ]
    for i, (src, tgt, label, sm, tm) in enumerate(rels, start=1):
        eid = f"e{i}"
        body.append(edge(eid, src, tgt, edge_style, label))

    body.append(text_node(
        "legend",
        "Multiplicity:  1 = exactly one    * = many   0..1 = optional",
        60, 690, 700, 20, fsize=12,
    ))
    body = "".join(body)
    return mxfile("Class Diagram - Domain Model", page_w, page_h, body), "class-diagram.drawio"


# ---------------------------------------------------------------- use case diagram

def usecase_diagram():
    page_w, page_h = 1320, 700
    body = []

    # system boundary (Bizora)
    body.append(node(
        "boundary", "Bizora",
        "rounded=0;dashed=1;dashPattern=5 5;fillColor=#FAFAFA;strokeColor=#888888;"
        "verticalAlign=top;align=center;fontStyle=1;fontSize=17;html=1;whiteSpace=wrap;",
        260, 80, 1000, 560,
    ))

    # actor (draw.io built-in stick figure)
    body.append(node(
        "actor", "Business Owner",
        "shape=actor;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#333333;"
        "fontSize=14;fontStyle=1;",
        122, 350, 40, 90,
    ))

    usecase_style = (
        "ellipse;whiteSpace=wrap;html=1;align=center;"
        "fillColor=#FFF2CC;strokeColor=#B8860B;fontColor=#4d3800;fontSize=14;"
    )
    cases = [
        ("u1", 310, 140, "Sign up / Log in"),
        ("u2", 620, 140, "Create a business"),
        ("u3", 930, 140, "View my businesses"),
        ("u4", 310, 300, "Add &amp; list accounts"),
        ("u5", 620, 300, "Add &amp; list categories"),
        ("u6", 930, 300, "Record a transaction"),
        ("u7", 310, 460, "View profit &amp; loss"),
        ("u8", 620, 460, "View transaction history"),
        ("u9", 930, 460, "Ask Bizora (AI assistant)"),
    ]
    for cid, x, y, label in cases:
        body.append(node(cid, label, usecase_style, x, y, 280, 80))

    # lines from the actor to every use case (all need login first)
    edge_style = "html=1;strokeColor=#777777;endArrow=none;exitX=1;exitY=0.5;entryX=0;entryY=0.5;"
    for cid, _, _, _ in cases:
        body.append(edge(f"a_{cid}", "actor", cid, edge_style))

    body.append(text_node(
        "caption",
        "Every use case inside the box requires the owner to be signed in first (JWT).",
        280, 610, 900, 24, fsize=13,
    ))
    body = "".join(body)
    return mxfile("Use Case Diagram - Business Owner", page_w, page_h, body), "usecase-diagram.drawio"


# ---------------------------------------------------------------- activity diagram

def activity_diagram():
    page_w, page_h = 800, 1000
    body = []

    body.append(node(
        "start", "Start",
        "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=#D5E8D4;"
        "strokeColor=#82B366;fontSize=15;",
        280, 70, 160, 54,
    ))
    body.append(node(
        "signin", "Sign in (or sign up)",
        "rounded=1;arcSize=10;whiteSpace=wrap;html=1;fillColor=#DAE8FC;"
        "strokeColor=#6C8EBF;fontSize=14;",
        240, 160, 240, 54,
    ))
    body.append(node(
        "open", "Open a business",
        "rounded=1;arcSize=10;whiteSpace=wrap;html=1;fillColor=#DAE8FC;"
        "strokeColor=#6C8EBF;fontSize=14;",
        240, 250, 240, 54,
    ))
    body.append(node(
        "choose", "Choose type: sale / expense / capital / withdrawal",
        "rounded=1;arcSize=10;whiteSpace=wrap;html=1;fillColor=#DAE8FC;"
        "strokeColor=#6C8EBF;fontSize=13;",
        200, 340, 320, 54,
    ))
    body.append(node(
        "fill", "Fill amount, account, date (category only for sale / expense)",
        "rounded=1;arcSize=10;whiteSpace=wrap;html=1;fillColor=#DAE8FC;"
        "strokeColor=#6C8EBF;fontSize=13;",
        170, 430, 380, 70,
    ))
    body.append(node(
        "valid", "Input valid?\namount > 0, account chosen",
        "rhombus;whiteSpace=wrap;html=1;fillColor=#FFE6CC;strokeColor=#D79B00;fontSize=13;",
        240, 550, 240, 100,
    ))
    body.append(node(
        "error", "Show error on the form",
        "rounded=1;arcSize=10;whiteSpace=wrap;html=1;fillColor=#F8CECC;"
        "strokeColor=#B85450;fontSize=13;",
        560, 560, 220, 80,
    ))
    body.append(node(
        "save", "Save transaction",
        "rounded=1;arcSize=10;whiteSpace=wrap;html=1;fillColor=#DAE8FC;"
        "strokeColor=#6C8EBF;fontSize=14;",
        260, 700, 200, 54,
    ))
    body.append(node(
        "refresh", "Refresh profit &amp; loss + history",
        "rounded=1;arcSize=10;whiteSpace=wrap;html=1;fillColor=#DAE8FC;"
        "strokeColor=#6C8EBF;fontSize=14;",
        220, 790, 280, 54,
    ))
    body.append(node(
        "end", "End",
        "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=#D5E8D4;"
        "strokeColor=#82B366;fontSize=15;",
        280, 880, 160, 54,
    ))

    flow_style = (
        "edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;"
        f"strokeColor={INK};endArrow=block;endFill=1;fontSize=13;"
    )
    # main vertical flow
    for eid, src, tgt, ex, ey, enx, eny in [
        ("f1", "start", "signin", 0.5, 1, 0.5, 0),
        ("f2", "signin", "open", 0.5, 1, 0.5, 0),
        ("f3", "open", "choose", 0.5, 1, 0.5, 0),
        ("f4", "choose", "fill", 0.5, 1, 0.5, 0),
        ("f5", "fill", "valid", 0.5, 1, 0.5, 0),
        ("f7", "valid", "save", 0.5, 1, 0.5, 0),
        ("f8", "save", "refresh", 0.5, 1, 0.5, 0),
        ("f9", "refresh", "end", 0.5, 1, 0.5, 0),
    ]:
        style = flow_style + f"exitX={ex};exitY={ey};entryX={enx};entryY={eny};"
        body.append(edge(eid, src, tgt, style))

    # decision branches
    style = flow_style + "exitX=1;exitY=0.5;entryX=0;entryY=0.5;"
    body.append(edge("f6a", "valid", "error", style, "No"))
    style = flow_style + "exitX=0;exitY=0.6;entryX=1;entryY=0.5;"
    body.append(edge("f6b", "error", "fill", style, "fix &amp; retry"))
    style = flow_style + "exitX=0.5;exitY=1;entryX=0.5;entryY=0;"
    body.append(edge("f6c", "valid", "save", style, "Yes"))

    body = "".join(body)
    return mxfile("Activity Diagram - Recording a Transaction", page_w, page_h, body), "activity-diagram.drawio"


# ---------------------------------------------------------------------- main

def main():
    os.makedirs(OUT, exist_ok=True)
    for xml, name in (
        class_diagram(),
        usecase_diagram(),
        activity_diagram(),
    ):
        path = os.path.join(OUT, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(xml)
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
