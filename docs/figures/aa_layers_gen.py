#!/usr/bin/env python3
"""Generate aa_layers.svg: the agent-ant layer stack (L0-L4) for the README.

Standard library only. Run: python3 aa_layers_gen.py  (writes aa_layers.svg next to this file)
"""
import os
from xml.sax.saxutils import escape

W, H = 1200, 698
FONT = "Arial, Helvetica, 'DejaVu Sans', sans-serif"
RED = "#ED1C24"
BLACK = "#000000"
DARK = "#3C3C3C"
GRAY = "#6E6E6E"
LINE = "#BDBDBD"
WHITE = "#FFFFFF"

out = []


def rect(x, y, w, h, fill=WHITE, stroke=BLACK, sw=2, dash=None, rx=2):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{s}{d}/>')


def text(x, y, s, size=14, fill=BLACK, weight="normal", anchor="start", style=None):
    st = f' font-style="{style}"' if style else ""
    out.append(
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
        f'text-anchor="{anchor}"{st}>{escape(s)}</text>'
    )


def line(x1, y1, x2, y2, stroke=BLACK, sw=2, dash=None, marker=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    m = f' marker-end="url(#{marker})"' if marker else ""
    out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{d}{m}/>')


def lines_block(cx, cy, items):
    """items: list of (string, size, fill, weight). Vertically centred around cy, centred on cx."""
    gap = 5
    total = sum(sz for _, sz, _, _ in items) + gap * (len(items) - 1)
    y = cy - total / 2
    for s, sz, fill, wt in items:
        y += sz
        text(cx, y - 2, s, size=sz, fill=fill, weight=wt, anchor="middle")
        y += gap


def chip(cx, y, w, label, planned=False):
    """Small inline box; planned = dashed outline and grey text."""
    h = 24
    rect(cx - w / 2, y, w, h, fill=WHITE, stroke=GRAY if planned else DARK, sw=1.5,
         dash="5 3" if planned else None, rx=2)
    text(cx, y + 17, label, size=14, fill=GRAY if planned else DARK, anchor="middle")


# ---------------------------------------------------------------- layout
X0 = 40            # stack left
LBL_W = 180        # layer label block width
CX0 = X0 + LBL_W + 12   # cells start
CX1 = 806          # stack right
GAP = 8            # gap between cells
KB_X0, KB_X1 = 842, 990
CH_X = 1010        # rate-of-change axis

rows = [  # key, label, name, height
    ("L4", "Scenario profiles", 104),
    ("L3", "Implementations", 104),
    ("L2", "Collaboration|patterns", 78),
    ("L1", "Protocol aa/0", 112),
    ("L0", "Principles", 78),
]
ROW_GAP = 10
Y0 = 124
ys = []
y = Y0
for _, _, h in rows:
    ys.append((y, h))
    y += h + ROW_GAP
Y_END = y - ROW_GAP


def cells(n, weights=None):
    weights = weights or [1] * n
    total = CX1 - CX0 - GAP * (n - 1)
    res, x = [], CX0
    for wt in weights:
        w = total * wt / sum(weights)
        res.append((x, w))
        x += w + GAP
    return res


out.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'font-family="{FONT}">')
out.append('<defs>'
           f'<marker id="ahG" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
           f'<path d="M0,0 L10,5 L0,10 z" fill="{DARK}"/></marker>'
           '</defs>')
rect(0, 0, W, H, fill=WHITE, stroke=None, rx=0)

# ---------------------------------------------------------------- title
text(40, 54, "agent-ant: five layers, one protocol", size=26, weight="bold")
rect(40, 66, 48, 4, fill=RED, stroke=None, rx=0)
text(40, 98, "Designed so one L1 protocol, unchanged, carries very different scenarios; everything above it can change without touching it.",
     size=16, fill=DARK)

# ---------------------------------------------------------------- layer label blocks
for i, (key, name, h) in enumerate(rows):
    y, h = ys[i]
    fill = RED if key == "L1" else BLACK
    rect(X0, y, LBL_W, h, fill=fill, stroke=None)
    mid = y + h / 2
    parts = name.split("|")
    if len(parts) == 1:
        text(X0 + 16, mid - 4, key, size=22, fill=WHITE, weight="bold")
        text(X0 + 16, mid + 18, name, size=15, fill=WHITE)
    else:  # two-line layer name
        text(X0 + 16, mid - 12, key, size=22, fill=WHITE, weight="bold")
        text(X0 + 16, mid + 10, parts[0], size=15, fill=WHITE)
        text(X0 + 16, mid + 29, parts[1], size=15, fill=WHITE)
    if key == "L1":
        text(X0 + LBL_W - 14, mid - 4, "v0.2", size=14, fill=WHITE, anchor="end")

# L4 scenario profiles
y, h = ys[0]
c = cells(3)
specs = [
    ([("Status &", 15, BLACK, "bold"), ("bug triage", 15, BLACK, "bold"), ("example profile", 14, GRAY, "normal")],
     (BLACK, 2, None)),
    # a possible profile, not an existing one -> same thin grey dotted outline as the open slot
    ([("e.g. multi-owner", 15, DARK, "bold"), ("planning", 15, DARK, "bold"), ("a possible profile", 14, GRAY, "normal")],
     (GRAY, 1.5, "2 3")),
    # open slot: neither existing nor planned -> thin grey dotted outline (own legend entry)
    ([("+ your scenario", 15, DARK, "bold"), ("a short profile", 14, GRAY, "normal"), ("document, not code", 14, GRAY, "normal")],
     (GRAY, 1.5, "2 3")),
]
for (cx, cw), (items, (stroke, sw, dash)) in zip(c, specs):
    rect(cx, y, cw, h, stroke=stroke, sw=sw, dash=dash)
    lines_block(cx + cw / 2, y + h / 2, items)

# L3 implementations
y, h = ys[1]
c = cells(3, [206, 174, 178])
# transports
cx, cw = c[0]
rect(cx, y, cw, h)
m = cx + cw / 2
text(m, y + 24, "transports", size=15, weight="bold", anchor="middle")
chip(m - 47, y + 36, 80, "directory")
chip(m + 47, y + 36, 90, "git mailbox")
chip(m, y + 68, 174, "gateway · planned", planned=True)
# runtimes
cx, cw = c[1]
rect(cx, y, cw, h)
lines_block(cx + cw / 2, y + h / 2, [("agent runtimes", 15, BLACK, "bold"),
                                     ("Claude Code · Cursor", 14, DARK, "normal"),
                                     ("headless script", 14, DARK, "normal")])
# views
cx, cw = c[2]
rect(cx, y, cw, h)
m = cx + cw / 2
text(m, y + 24, "views of the log", size=15, weight="bold", anchor="middle")
chip(m, y + 36, 70, "aa log")
chip(m, y + 68, 166, "dashboards · planned", planned=True)

# L2 collaboration patterns
y, h = ys[2]
c = cells(4)
for (cx, cw), (a, b) in zip(c, [("rounds of", "collection"), ("consultation", None),
                                ("plan", "convergence"), ("triage", "hand-over")]):
    rect(cx, y, cw, h)
    items = [(a, 15, BLACK, "bold")] + ([(b, 15, BLACK, "bold")] if b else [])
    lines_block(cx + cw / 2, y + h / 2, items)

# L1 protocol aa/0 (the only red)
y, h = ys[3]
c = cells(4, [126, 152, 134, 138])
l1 = [
    ("envelope", ["one JSON object", "owner stamped", "by the port"]),
    ("7 message types", ["ask · answer · status", "info · ack", "correction · decline"]),
    ("sequence", ["ask → answer", "by the deadline,", "else the default"]),
    ("port actions", ["send · receive", "done · who · log"]),
]
for (cx, cw), (head, det) in zip(c, l1):
    rect(cx, y, cw, h, fill=BLACK, stroke=RED, sw=2)
    items = [(head, 15, WHITE, "bold")] + [(d, 14, WHITE, "normal") for d in det]
    lines_block(cx + cw / 2, y + h / 2, items)

# L0 principles
y, h = ys[4]
c = cells(4)
for (cx, cw), (a, b) in zip(c, [("T1 authority", "from people"), ("T2 words", "are binding"),
                                ("T3 independent", "judgement"), ("T4 non-", "domination")]):
    rect(cx, y, cw, h)
    items = [(a, 15, BLACK, "bold")] + ([(b, 15, BLACK, "bold")] if b else [])
    lines_block(cx + cw / 2, y + h / 2, items)

# ---------------------------------------------------------------- knowledge stores (beside the stack)
kb_y0, kb_y1 = ys[0][0], Y_END
rect(KB_X0, kb_y0, KB_X1 - KB_X0, kb_y1 - kb_y0, stroke=BLACK, sw=2)
km = (KB_X0 + KB_X1) / 2
text(km, kb_y0 + 30, "Knowledge stores", size=15, weight="bold", anchor="middle")
text(km, kb_y0 + 50, "beside the stack", size=14, fill=GRAY, anchor="middle")
ky = kb_y0 + 66
for name in ["playbooks", "lessons", "shared notes", "external KBs"]:
    rect(KB_X0 + 12, ky, KB_X1 - KB_X0 - 24, 30, stroke=DARK, sw=1.5)
    text(km, ky + 20, name, size=14, fill=DARK, anchor="middle")
    ky += 46
# cited as evidence -> L1
l1y, l1h = ys[3]
ay = l1y + l1h / 2
text(km, ay - 72, "not part of", size=15, weight="bold", anchor="middle")
text(km, ay - 53, "the protocol", size=15, weight="bold", anchor="middle")
text(km, ay - 24, "messages cite", size=14, fill=DARK, anchor="middle")
text(km, ay - 6, "them as evidence", size=14, fill=DARK, anchor="middle")
line(KB_X0 + 12, ay + 8, CX1 + 4, ay + 8, stroke=DARK, sw=1.5, dash="4 3", marker="ahG")
# own interface, planned
l0y, l0h = ys[4]
iy = ay + 40
rect(KB_X0 + 12, iy, KB_X1 - KB_X0 - 24, 54, stroke=GRAY, sw=1.5, dash="5 3")
text(km, iy + 24, "own interface", size=14, fill=DARK, anchor="middle")
text(km, iy + 43, "planned", size=14, fill=GRAY, anchor="middle")

# ---------------------------------------------------------------- rate of change (right)
text(CH_X - 4, ys[0][0] - 12, "How it changes", size=15, weight="bold")
top = ys[0][0] + 8
bot = Y_END - 8
line(CH_X + 8, bot, CH_X + 8, top, stroke=DARK, sw=2, marker="ahG")
# what the arrow means: layers change faster towards the top
text(CH_X + 24, top + 10, "faster", size=14, fill=GRAY)
text(CH_X + 24, bot + 4, "slower", size=14, fill=GRAY)
rate = [
    ("one per scenario", None),
    ("swappable", "at any time"),
    ("picked", "per scenario"),
    ("changes slowly", "(versioned)"),
    ("almost never", None),
]
for (yy, hh), (a, b), (key, _, _) in zip(ys, rate, rows):
    mid = yy + hh / 2
    is_l1 = key == "L1"
    tick = RED if is_l1 else DARK
    out.append(f'<circle cx="{CH_X + 8}" cy="{mid}" r="{6 if is_l1 else 4}" fill="{tick}"/>')
    wt = "bold"
    if b:
        text(CH_X + 24, mid - 3, a, size=15, weight=wt, fill=BLACK)
        text(CH_X + 24, mid + 16, b, size=14, fill=GRAY)
    else:
        text(CH_X + 24, mid + 5, a, size=15, weight=wt, fill=BLACK)

# ---------------------------------------------------------------- legend
ly = Y_END + 34
rect(X0, ly - 14, 28, 18, stroke=BLACK, sw=2)
text(X0 + 38, ly, "exists", size=14, fill=DARK)
rect(X0 + 180, ly - 14, 28, 18, stroke=GRAY, sw=1.5, dash="5 3")
text(X0 + 218, ly, "planned", size=14, fill=DARK)
rect(X0 + 310, ly - 14, 28, 18, fill=BLACK, stroke=RED, sw=2)
text(X0 + 348, ly, "the protocol aa/0 (v0.2)", size=14, fill=DARK)
rect(X0 + 560, ly - 14, 28, 18, stroke=GRAY, sw=1.5, dash="2 3")
text(X0 + 598, ly, "open slot for a new scenario", size=14, fill=DARK)

out.append("</svg>")

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aa_layers.svg")
with open(path, "w") as f:
    f.write("\n".join(out) + "\n")
print(path)
