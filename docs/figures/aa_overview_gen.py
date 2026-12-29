#!/usr/bin/env python3
"""Generate aa_overview.svg: "How agent-ant works" (one figure for the agent-ant README).

Standard library only. Plain style: white, black, grays, one red accent (#ED1C24)
used only for the aa/0 protocol (its band and frame, and the message arrows).
"""
import os
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aa_overview.svg")

W, H = 1200, 700
RED, BLACK, DARK, GRAY, LINE = "#ED1C24", "#000000", "#3C3C3C", "#6E6E6E", "#BDBDBD"
FONT = "Arial, Helvetica, 'DejaVu Sans', sans-serif"

el = []


def text(x, y, s, size=14, fill=BLACK, weight="normal", anchor="start", style="normal"):
    el.append(
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
        f'text-anchor="{anchor}" font-style="{style}">{escape(s)}</text>'
    )


def spans(x, y, parts, size=14, anchor="start"):
    """One line made of (string, fill, weight) parts."""
    inner = "".join(
        f'<tspan fill="{f}" font-weight="{w}">{escape(s)}</tspan>' for s, f, w in parts
    )
    el.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" '
              f'xml:space="preserve">{inner}</text>')


def rect(x, y, w, h, fill="#FFFFFF", stroke=BLACK, sw=2, dash=None, rx=0):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    el.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"{d}/>'
    )


def line(x1, y1, x2, y2, stroke=GRAY, sw=2, marker=None, dash=None):
    m = f' marker-end="url(#{marker})"' if marker else ""
    d = f' stroke-dasharray="{dash}"' if dash else ""
    el.append(
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{m}{d}/>'
    )


def dot(x, y, fill=GRAY, r=4):
    el.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>')


def tw(s, size=14, bold=False):
    """Rough Arial width estimate (used only to size chips and stamps)."""
    return len(s) * size * (0.60 if bold else 0.54)


# ---------------------------------------------------------------- geometry
LX0, LX1 = 40, 280          # left column
BUSL = 310                  # left bus
MX0, MX1 = 340, 860         # middle column
BUSR = 890                  # right bus
RX0, RX1 = 920, 1160        # right column
ROWS = [195, 297, 399]      # row centres shared by people, cards, views
PORT_Y0, PORT_Y1 = 454, 532
PORT_C = (PORT_Y0 + PORT_Y1) // 2
BOT_Y0, BOT_Y1 = 548, 656   # transports and the two side notes

# ---------------------------------------------------------------- title
text(40, 44, "How agent-ant works", size=26, weight="bold")
rect(40, 54, 48, 4, fill=RED, stroke="none", sw=0)
text(40, 84, "aa/0 is a protocol between the AI agents of different people. "
             "It runs on a transport the way HTTP runs on TCP.", size=15, fill=DARK)

# ---------------------------------------------------------------- left: people and agents
text(LX0, 124, "People and their agents", size=16, weight="bold")
people = [("Ana", "ana-agent"), ("Ben", "ben-agent"), ("Chen", "chen-agent")]
for (person, agent), cy in zip(people, ROWS):
    rect(LX0, cy - 22, 70, 44, stroke=BLACK)
    text(LX0 + 35, cy + 5, person, size=16, weight="bold", anchor="middle")
    rect(150, cy - 22, LX1 - 150, 44, fill=BLACK, stroke=BLACK)
    text((150 + LX1) / 2, cy + 5, agent, size=16, weight="bold", fill="#FFFFFF", anchor="middle")
    line(150, cy, 112, cy, stroke=DARK, sw=2, marker="arrDark")
text(LX0, 148, "each agent speaks for one person", size=14, fill=GRAY)

# left bus: every agent reaches the others only through the port
line(BUSL, ROWS[0], BUSL, PORT_C, stroke=GRAY, sw=2)
for cy in ROWS:
    line(LX1, cy, BUSL, cy, stroke=GRAY, sw=2)
line(BUSL, PORT_C, MX0 - 2, PORT_C, stroke=GRAY, sw=2, marker="arrGray")
for cy in ROWS:
    dot(BUSL, cy)
text(BUSL - 12, PORT_C - 4, "every message goes", size=14, fill=GRAY, anchor="end")
text(BUSL - 12, PORT_C + 14, "through the port", size=14, fill=GRAY, anchor="end")

# ---------------------------------------------------------------- middle: aa/0 frame
FR_Y0, FR_Y1 = 100, 440
rect(MX0, FR_Y0, MX1 - MX0, FR_Y1 - FR_Y0, stroke=RED, sw=2)
rect(MX0, FR_Y0, MX1 - MX0, 36, fill=RED, stroke=RED, sw=2)
text(MX0 + 16, FR_Y0 + 24, "aa/0 protocol v0.2", size=17, weight="bold", fill="#FFFFFF")
text(MX1 - 16, FR_Y0 + 24, "what agents say to each other", size=14, fill="#FFFFFF", anchor="end")

CX0, CX1 = MX0 + 16, MX1 - 16


def card(cy, kind, route, owner, body, extra):
    y0 = cy - 45
    rect(CX0, y0, CX1 - CX0, 90, stroke=BLACK, sw=2)
    spans(CX0 + 14, y0 + 24, [(kind, BLACK, "bold"), ("   " + route, DARK, "normal")], size=15)
    # stamp: set by the port, never by the sender
    sw_ = 128
    rect(CX1 - 10 - sw_, y0 + 10, sw_, 44, fill=BLACK, stroke=BLACK)
    text(CX1 - 10 - sw_ / 2, y0 + 29, f"owner: {owner}", size=15, weight="bold", fill="#FFFFFF",
         anchor="middle")
    text(CX1 - 10 - sw_ / 2, y0 + 47, "set by the port", size=14, fill="#FFFFFF", anchor="middle")
    spans(CX0 + 14, y0 + 52, [("body  ", GRAY, "normal"), (body, BLACK, "normal")])
    spans(CX0 + 14, y0 + 76, extra)


card(ROWS[0], "ask", "ana-agent → ben-agent", "Ana", "Which build should we test?",
     [("deadline  ", GRAY, "normal"), ("Fri 12:00", BLACK, "bold"),
      ("     default  ", GRAY, "normal"), ("test last week's build", BLACK, "bold")])
card(ROWS[1], "answer", "ben-agent → ana-agent   (re: the ask)", "Ben", "Build 42; it passed CI.",
     [("evidence  ", GRAY, "normal"), ("ci / build 42", BLACK, "bold"),
      ("     confirmed_by  ", GRAY, "normal"), ("owner", BLACK, "bold"),
      ("  (Ben approved it)", GRAY, "normal")])

# message arrows (red): from the bus junction to the envelope; the frame shows what is said,
# the gray bus shows how it travels (through the port)
for cy in ROWS[:2]:
    line(BUSL + 5, cy, CX0 - 2, cy, stroke=RED, sw=3, marker="arrRed")

# six types
ty = 356
text(CX0, ty + 18, "seven types", size=14, fill=GRAY)
TYPES = ["ask", "answer", "status", "info", "ack", "correction", "decline"]
CHIP_W = {t: tw(t, 14) * 0.92 + 12 for t in TYPES}
cx = CX1 - (sum(CHIP_W.values()) + 5 * (len(TYPES) - 1))
for t in TYPES:
    w = CHIP_W[t]
    rect(cx, ty, w, 26, stroke=LINE, sw=2)
    text(cx + w / 2, ty + 18, t, size=14, fill=DARK, anchor="middle")
    cx += w + 5
text(CX0, 406, "Facts carry evidence + confirmed_by; corrections append, never edit.",
     size=14, fill=DARK)
text(CX0, 426, "Deadline passed or a decline: asker applies the default, sends info.",
     size=14, fill=DARK)

# ---------------------------------------------------------------- middle: port
rect(MX0, PORT_Y0, MX1 - MX0, PORT_Y1 - PORT_Y0, fill=BLACK, stroke=BLACK)
text(MX0 + 16, PORT_Y0 + 26, "Transport port", size=17, weight="bold", fill="#FFFFFF")
acts = ["send", "receive", "done", "who", "log"]
widths = [tw(a, 14) + 18 for a in acts]
ax = MX1 - 16 - (sum(widths) + 8 * (len(acts) - 1))
for a, w in zip(acts, widths):
    rect(ax, PORT_Y0 + 9, w, 24, fill=BLACK, stroke="#FFFFFF", sw=1.5)
    text(ax + w / 2, PORT_Y0 + 26, a, size=14, fill="#FFFFFF", anchor="middle")
    ax += w + 8
text(MX0 + 16, PORT_Y0 + 50, "stamps owner, owner_verified, received_at",
     size=14, fill="#FFFFFF")
text(MX0 + 16, PORT_Y0 + 69, "no decisions on content  ·  receive: never your own messages",
     size=14, fill="#FFFFFF")

# ---------------------------------------------------------------- middle: transports
gap = 12
bw = (MX1 - MX0 - 2 * gap) / 3
transports = [
    ("Directory", "FileTransport · exists", "identity: declared", "passes conformance", False),
    ("Git mailbox", "GitTransport · exists", "identity: declared", "passes conformance", False),
    ("Service gateway", "planned", "identity: verified login", "rosters, push delivery", True),
]
for i, (name, impl, ident, state, planned) in enumerate(transports):
    x0 = MX0 + i * (bw + gap)
    line(x0 + bw / 2, PORT_Y1, x0 + bw / 2, BOT_Y0, stroke=GRAY, sw=2,
         dash="6 4" if planned else None)
    rect(x0, BOT_Y0, bw, BOT_Y1 - BOT_Y0, stroke=GRAY if planned else BLACK, sw=2,
         dash="7 5" if planned else None)
    text(x0 + 12, BOT_Y0 + 26, name, size=15, weight="bold", fill=DARK if planned else BLACK)
    text(x0 + 12, BOT_Y0 + 48, impl, size=14, fill=GRAY if planned else DARK,
         style="italic" if planned else "normal", weight="bold" if planned else "normal")
    text(x0 + 12, BOT_Y0 + 70, ident, size=14, fill=DARK)
    text(x0 + 12, BOT_Y0 + 91, state, size=14, fill=GRAY)

# ---------------------------------------------------------------- left bottom note
rect(LX0, BOT_Y0, LX1 - LX0, BOT_Y1 - BOT_Y0, stroke=LINE, sw=2)
text(LX0 + 12, BOT_Y0 + 24, "Who stands behind a fact", size=15, weight="bold")
spans(LX0 + 12, BOT_Y0 + 45, [("owner", BLACK, "bold"), (" = the person approved", DARK, "normal")])
text(LX0 + 12, BOT_Y0 + 62, "this exact message", size=14, fill=DARK)
spans(LX0 + 12, BOT_Y0 + 82, [("standing:<rule>", BLACK, "bold"), (" = pre-approved", DARK, "normal")])
text(LX0 + 12, BOT_Y0 + 99, "this kind of statement", size=14, fill=DARK)

# ---------------------------------------------------------------- right: views
text(RX0, 124, "Views that only read the log", size=16, weight="bold")
text(RX0, 148, "read only; today only aa log exists", size=14, fill=GRAY)
VIEW_ROWS = [ROWS[0], ROWS[1] + 35]
views = [("Dashboard", "status per scope"), ("Debug view", "every envelope, in order")]
for (name, desc), cy in zip(views, VIEW_ROWS):
    rect(RX0, cy - 30, RX1 - RX0, 60, stroke=GRAY, sw=2, dash="7 5")
    text(RX0 + 14, cy - 6, name, size=16, weight="bold", fill=DARK)
    text(RX1 - 12, cy - 6, "planned", size=14, fill=GRAY, anchor="end", style="italic")
    text(RX0 + 14, cy + 16, desc, size=14, fill=GRAY)
    line(BUSR, cy, RX0 - 2, cy, stroke=GRAY, sw=2, marker="arrGray", dash="6 4")
# existing: the aa log command
rect(RX0, PORT_C - 30, RX1 - RX0, 60, stroke=BLACK, sw=2)
text(RX0 + 14, PORT_C - 6, "aa log", size=16, weight="bold")
text(RX1 - 12, PORT_C - 6, "exists", size=14, fill=GRAY, anchor="end", style="italic")
text(RX0 + 14, PORT_C + 16, "command line, log(scope, since)", size=14, fill=DARK)
# right bus: from the port's log, one direction only
line(MX1, PORT_C, RX0 - 2, PORT_C, stroke=GRAY, sw=2, marker="arrGray")
line(BUSR, PORT_C, BUSR, VIEW_ROWS[0], stroke=GRAY, sw=2, dash="6 4")
for cy in VIEW_ROWS + [PORT_C]:
    dot(BUSR, cy)

# right bottom note
rect(RX0, BOT_Y0, RX1 - RX0, BOT_Y1 - BOT_Y0, stroke=LINE, sw=2)
text(RX0 + 12, BOT_Y0 + 26, "Nothing only the port has", size=15, weight="bold")
text(RX0 + 12, BOT_Y0 + 50, "the log can be exported", size=14, fill=DARK)
text(RX0 + 12, BOT_Y0 + 70, "inboxes are only a buffer", size=14, fill=DARK)
text(RX0 + 12, BOT_Y0 + 90, "relays between ports: planned", size=14, fill=GRAY)

# ---------------------------------------------------------------- caption + legend
line(40, 668, 1160, 668, stroke=LINE, sw=1)
text(40, 690, "Each agent speaks only for its own person. "
              "The port takes no decisions and holds no data that only it has.",
     size=16, fill=BLACK, weight="bold")
line(920, 39, 956, 39, stroke=RED, sw=3, marker="arrRed")
text(964, 44, "aa/0 message", size=14, fill=DARK)
rect(1080, 32, 22, 14, stroke=GRAY, sw=2, dash="4 3")
text(1110, 44, "planned", size=14, fill=DARK)

# ---------------------------------------------------------------- write
defs = "".join(
    f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="{mw}" markerHeight="{mw}" '
    f'orient="auto-start-reverse" markerUnits="userSpaceOnUse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
    for mid, c, mw in [("arrRed", RED, 12), ("arrGray", GRAY, 10), ("arrDark", DARK, 10)]
)
svg = (
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
    f'font-family="{FONT}">\n<title>How agent-ant works</title>\n<defs>{defs}</defs>\n'
    f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>\n' + "\n".join(el) + "\n</svg>\n"
)
with open(OUT, "w") as f:
    f.write(svg)
print(OUT)
