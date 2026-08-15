"""Generate editable .drawio (draw.io / diagrams.net) UML diagrams for Bizora.

Produces docs/diagrams/{class,usecase}-diagram.drawio.

These files open and edit natively in Lark:
  - Lark Boards: open a board -> "..." (More) -> Import -> pick the .drawio
  - Lark pages: the "+" menu's Flowchart/UML diagram editor is draw.io inside
  - Or anywhere draw.io runs (desktop app, app.diagrams.net)

Layout mirrors the code merged on main (PRs #1-#10). Re-run anytime the
domain changes:

    python scripts/gen_uml_diagrams.py

The activity diagram (docs/diagrams/activity-diagram.drawio) is NOT generated
here anymore - it was hand-edited in Lark/draw.io (colors removed) and is now
maintained by hand.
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


def edge(eid, src, tgt, style, value="", waypoints=None):
    val = f' value="{esc(value)}"' if value else ""
    wp = ""
    if waypoints:
        pts = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in waypoints)
        wp = f"\n            <Array as=\"points\">{pts}</Array>"
    return (
        f'        <mxCell id="{eid}"{val} style="{style}" edge="1" parent="1" '
        f'source="{src}" target="{tgt}">\n'
        f'          <mxGeometry relative="1" as="geometry">{wp}</mxGeometry>\n'
        "        </mxCell>\n"
    )


def edge_label(lid, parent, text, rel_x):
    """A small label hanging off an edge (used for multiplicities)."""
    return (
        f'        <mxCell id="{lid}" value="{esc(text)}" style="edgeLabel;html=1;'
        f'align=center;verticalAlign=middle;fontSize=11;fontColor=#555555;" '
        f'vertex="1" connectable="0" parent="{parent}">\n'
        f'          <mxGeometry x="{rel_x}" relative="1" as="geometry">'
        '<mxPoint as="offset"/></mxGeometry>\n'
        "        </mxCell>\n"
    )


def text_node(cid, value, x, y, w, h, fsize=11, bold=False, color=""):
    style = "text;html=1;align=center;verticalAlign=middle;fontSize=%d;" % fsize
    if bold:
        style += "fontStyle=1;"
    if color:
        style += f"fontColor={color};"
    return node(cid, value, style, x, y, w, h)


# ---------------------------------------------------------------- class diagram

STYLE_BOX = (
    "rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=top;"
    "spacing=12;spacingTop=6;fillColor=#FFF2CC;strokeColor=#B8860B;"
    "fontColor=#4d3800;fontSize=13;"
)
EDGE_STYLE = (
    f"edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor={INK};"
    "endArrow=block;endFill=1;fontSize=12;"
)


def class_diagram():
    page_w, page_h = 760, 740
    body = []

    # (title, x, y, [attributes])  -- id/created_at omitted, see note at bottom
    classes = [
        ("User", 60, 60, ["+str email", "+str name", "+str hashed_password"]),
        ("Business", 60, 300, ["+UUID owner_id", "+str name", "+str currency"]),
        ("Account", 420, 80, [
            "+UUID business_id", "+str name", "+AccountType type",
            "+int opening_balance_cents"]),
        ("Transaction", 420, 280, [
            "+UUID business_id", "+UUID account_id", "+UUID category_id",
            "+TransactionType type", "+int amount_cents", "+str currency",
            "+datetime occurred_at", "+str description"]),
        ("Category", 420, 560, [
            "+UUID business_id", "+str name", "+CategoryKind kind"]),
    ]
    ids = {}
    for i, (title, x, y, attrs) in enumerate(classes, start=1):
        cid = f"c{i}"
        ids[title] = cid
        h = 52 + len(attrs) * 22
        value = f"<b>{title}</b><hr size='1'/>{'<br/>'.join(f'&nbsp;&nbsp;{a}' for a in attrs)}"
        body.append(node(cid, value, STYLE_BOX, x, y, 260, h))

    # edges with explicit routes so nothing crosses
    rels = [
        # eid, src, tgt, label, style extras, waypoints, multiplicity (near src, near tgt)
        ("e1", "c1", "c2", "owns",
         "exitX=0.5;exitY=1;entryX=0.5;entryY=0;", None, "1", "*"),
        ("e2", "c2", "c3", "has",
         "exitX=1;exitY=0.127;entryX=0;entryY=0.5;", [(380, 315), (380, 150)], "1", "*"),
        ("e3", "c2", "c4", "has",
         "exitX=0.25;exitY=1;entryX=0;entryY=0.5;", [(125, 619)], "1", "*"),
        ("e4", "c2", "c5", "records",
         "exitX=1;exitY=0.8;entryX=0;entryY=0.5;", None, "1", "*"),
        ("e5", "c3", "c5", "goes through",
         "exitX=0.5;exitY=1;entryX=0.5;entryY=0;", None, "1", "*"),
        ("e6", "c4", "c5", "classifies",
         "exitX=0.5;exitY=0;entryX=0.5;entryY=1;", None, "0..1", "*"),
    ]
    for eid, src, tgt, label, extras, wps, sm, tm in rels:
        style = EDGE_STYLE + extras
        body.append(edge(eid, src, tgt, style, label, wps))
        body.append(edge_label(f"{eid}_s", eid, sm, 0.06))
        body.append(edge_label(f"{eid}_t", eid, tm, 0.94))

    body.append(text_node(
        "note",
        "All tables share: UUID id (primary key)  \u00b7  datetime created_at \u2014 omitted here for brevity",
        30, 700, 700, 20, fsize=12,
    ))
    body = "".join(body)
    return mxfile("Class Diagram - Domain Model", page_w, page_h, body), "class-diagram.drawio"


# ---------------------------------------------------------------- use case diagram

USECASE_STYLE = (
    "ellipse;whiteSpace=wrap;html=1;align=center;"
    "fillColor=#FFF2CC;strokeColor=#B8860B;fontColor=#4d3800;fontSize=14;"
)
PANEL_STYLE = (
    "rounded=1;arcSize=6;whiteSpace=wrap;html=1;"
    "fillColor=#F5F5F5;strokeColor=#CCCCCC;fontSize=13;"
)


def usecase_diagram():
    page_w, page_h = 1100, 1000
    body = []

    # actor (draw.io UML actor)
    body.append(node(
        "actor", "Business Owner",
        "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;"
        "html=1;outlineConnect=0;",
        40, 430, 140, 270,
    ))

    # system boundary (Bizora)
    body.append(node(
        "boundary", "Bizora",
        "rounded=0;dashed=1;dashPattern=5 5;fillColor=#FAFAFA;strokeColor=#888888;"
        "verticalAlign=top;align=center;fontStyle=1;fontSize=17;html=1;whiteSpace=wrap;",
        240, 80, 820, 860,
    ))

    # cluster panels + titles
    for pid, tid, title, y, h in [
        ("p1", "t1", "Setup", 110, 270),
        ("p2", "t2", "Finance", 400, 380),
        ("p3", "t3", "AI guidance", 795, 120),
    ]:
        body.append(node(pid, "", PANEL_STYLE, 290, y, 720, h))
        body.append(text_node(
            tid, title, 550, y + 14, 200, 20, fsize=13, bold=True, color="#666666"))

    # use cases, grouped by cluster (ellipse y / center y)
    cases = [
        ("u1", 180, "Sign up / Log in"),
        ("u2", 250, "Create a business"),
        ("u3", 320, "List businesses"),
        ("u4", 445, "Manage accounts"),
        ("u5", 511, "Manage categories"),
        ("u6", 577, "Record a transaction"),
        ("u7", 643, "View profit &amp; loss"),
        ("u8", 709, "View transaction history"),
        ("u9", 840, "Ask Bizora"),
    ]
    centers = [y + 27 for _, y, _ in cases]
    for cid, y, label in cases:
        body.append(node(cid, label, USECASE_STYLE, 510, y, 280, 54))

    # lines from the actor to every use case (all need login first).
    # exit points are spread evenly down the actor's edge and targets are in
    # vertical order, so no two lines cross.
    n = len(cases)
    for i, (cid, y, _) in enumerate(cases):
        ey = 0.02 + 0.96 * (i / (n - 1))
        style = (
            f"html=1;strokeColor=#777777;endArrow=none;exitX=1;exitY={ey};"
            "exitDx=0;exitDy=0;exitPerimeter=0;entryX=0;entryY=0.5;entryPerimeter=0;"
        )
        body.append(edge(f"a_{cid}", "actor", cid, style))

    body.append(text_node(
        "caption",
        "Every use case inside the Bizora boundary requires the owner to be signed in (JWT).",
        100, 950, 900, 24, fsize=13,
    ))
    body = "".join(body)
    return mxfile("Use Case Diagram - Business Owner", page_w, page_h, body), "usecase-diagram.drawio"


# ---------------------------------------------------------------------- main

def main():
    os.makedirs(OUT, exist_ok=True)
    for xml, name in (
        class_diagram(),
        usecase_diagram(),
    ):
        path = os.path.join(OUT, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(xml)
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
