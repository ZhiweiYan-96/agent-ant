#!/usr/bin/env python3
"""Generate aa_messages.svg: message lifecycle in aa/0 (three episodes).

Standard library only. Facts follow spec/PROTOCOL.md and spec/PORT.md.
"""
import os

W = 1200
RED = "#ED1C24"
BLACK = "#000000"
DARK = "#3C3C3C"
GRAY = "#6E6E6E"
LINE = "#BDBDBD"
FONT = "Arial, Helvetica, 'DejaVu Sans', sans-serif"

# lane x positions
XA, XP, XB = 250, 565, 880
STAMP_W, STAMP_H = 166, 28
RES_X = 990  # result column

out = []


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size=14, fill=DARK, weight="normal", anchor="start", italic=False):
    st = ' font-style="italic"' if italic else ""
    out.append(
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
        f'text-anchor="{anchor}"{st}>{esc(s)}</text>'
    )


def tw(s, size=14, weight="normal"):
    """Estimated text width (measured on the rendered PNG: ~0.51em regular, ~0.54em bold)."""
    return len(s) * size * (0.54 if weight == "bold" else 0.51)


def rich(x, y, parts, anchor="middle", size=14):
    """parts: list of (text, weight, fill). Centred by estimate, laid out from the start,
    because cairosvg anchors each tspan separately."""
    if anchor == "middle":
        x = x - sum(tw(t, size, w) for t, w, _ in parts) / 2
    spans = "".join(
        f'<tspan font-weight="{w}" fill="{f}">{esc(t)}</tspan>' for t, w, f in parts
    )
    out.append(f'<text x="{x:.1f}" y="{y}" font-size="{size}" text-anchor="start" xml:space="preserve">{spans}</text>')


def rect(x, y, w, h, fill="#FFFFFF", stroke=BLACK, sw=2, rx=2, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"{d}/>'
    )


def line(x1, y1, x2, y2, stroke=LINE, sw=1, dash=None, marker=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    m = f' marker-end="url(#{marker})"' if marker else ""
    out.append(
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" '
        f'stroke-width="{sw}"{d}{m}/>'
    )


def stamp(y):
    """Port stamp box on the port lifeline."""
    rect(XP - STAMP_W / 2, y - STAMP_H / 2, STAMP_W, STAMP_H, sw=1.5)
    text(XP, y + 5, "+ owner, received_at", size=14, fill=DARK, anchor="middle")


def message(y, src, dst, mtype, fields_above, below=None, body=None):
    """One aa/0 message: sender -> port (stamped) -> receiver, red arrows.

    Labels sit on the sender's segment: type + fields above, more fields below.
    The example body sits above the receiver's segment, in gray.
    """
    sgn = 1 if dst > src else -1
    p_in = XP - sgn * STAMP_W / 2
    p_out = XP + sgn * STAMP_W / 2
    line(src, y, p_in - sgn * 2, y, stroke=RED, sw=2.5, marker="ar")
    line(p_out, y, dst - sgn * 2, y, stroke=RED, sw=2.5, marker="ar")
    stamp(y)
    sx = (src + p_in) / 2
    rx = (p_out + dst) / 2
    parts = [(mtype, "bold", BLACK)]
    if fields_above:
        parts.append(("  " + fields_above, "normal", DARK))
    rich(sx, y - 10, parts)
    if below:
        text(sx, y + 22, below, anchor="middle", fill=DARK)
    if body:
        text(rx, y - 10, body, anchor="middle", fill=GRAY, italic=True)


def action(y, src, label):
    """A port action (not a message): black arrow from an agent to the port."""
    sgn = 1 if XP > src else -1
    p_in = XP - sgn * STAMP_W / 2
    line(src, y, XP - sgn * 4, y, stroke=BLACK, sw=1.5, dash="5 4", marker="ab")
    text((src + p_in) / 2, y - 9, label, anchor="middle", fill=BLACK)


def episode(y, num, title, sub):
    rect(40, y - 20, 28, 28, fill=BLACK, stroke=BLACK, sw=0, rx=2)
    text(54, y - 0.5, str(num), size=16, fill="#FFFFFF", weight="bold", anchor="middle")
    text(80, y, title, size=16, fill=BLACK, weight="bold")
    for i, s in enumerate(sub):
        text(80, y + 21 + 19 * i, s, size=14, fill=GRAY)


def result(y, head, sub):
    line(RES_X - 14, y - 16, RES_X - 14, y + 26, stroke=BLACK, sw=2)
    text(RES_X, y, head, size=15, fill=BLACK, weight="bold")
    text(RES_X, y + 20, sub, size=14, fill=GRAY)


def separator(y):
    line(40, y, W - 40, y, stroke=LINE, sw=1)


# ---------------------------------------------------------------- layout
HY, HH = 100, 44
TOP = HY + HH      # lifelines start (below lane headers)
E1 = 190           # episode 1 first row
E2 = 346
E3 = 532
BOTTOM = 630       # lifelines end
H = 698

# lifelines (drawn first, under everything)
line(XA, TOP, XA, BOTTOM, stroke=LINE, sw=1.5)
line(XB, TOP, XB, BOTTOM, stroke=LINE, sw=1.5)
line(XP, TOP, XP, BOTTOM, stroke=BLACK, sw=1.5, dash="2 4")

# title
text(40, 46, "Message lifecycle in aa/0", size=26, fill=BLACK, weight="bold")
rect(40, 56, 48, 4, fill=RED, stroke=RED, sw=0, rx=0)
text(40, 84, "Every message goes sender → port → receiver. The sender fills the envelope; "
     "the port stamps it and appends it to the scope's log.", size=15, fill=DARK)

# legend (top right)
lx = 868
line(lx, 26, lx + 40, 26, stroke=RED, sw=2.5, marker="ar")
text(lx + 50, 31, "aa/0 message", size=14, fill=BLACK)
line(lx, 50, lx + 40, 50, stroke=BLACK, sw=1.5, dash="5 4", marker="ab")
text(lx + 50, 55, "port action (not a message)", size=14, fill=BLACK)

# lane headers
for x, name, sub in ((XA, "alice-agent", "speaks for Alice"),
                     (XB, "bob-agent", "speaks for Bob")):
    rect(x - 82, HY, 164, HH, sw=2)
    text(x, HY + 19, name, size=15, fill=BLACK, weight="bold", anchor="middle")
    text(x, HY + 37, sub, size=14, fill=GRAY, anchor="middle")
rect(XP - 140, HY, 280, HH, fill=BLACK, stroke=BLACK, sw=0)
text(XP, HY + 19, "Port (any transport)", size=15, fill="#FFFFFF", weight="bold", anchor="middle")
text(XP, HY + 37, "send · receive · done · who · log", size=14, fill="#FFFFFF",
     anchor="middle")
text(RES_X - 14, HY + 28, "Outcome", size=15, fill=BLACK, weight="bold")

# ---------------------------------------------------------------- episode 1
separator(E1 - 30)
episode(E1, 1, "Answered", ["in time"])
message(E1, XA, XB, "ask", "deadline, default",
        body="“Which build should we test?”")
message(E1 + 54, XB, XA, "answer", "re = ask",
        below="evidence, confirmed_by: owner",
        body="“Build 42; it passed CI.”")
action(E1 + 110, XB, "done(ask)")
result(E1 + 50, "Settled by answer", "before the deadline")

# ---------------------------------------------------------------- episode 2
separator(E2 - 30)
episode(E2, 2, "No answer", ["or declined:", "default applies"])
message(E2, XA, XB, "ask", "deadline, default",
        body="“Which build should we test?”")
# bob is silent
text(XB + 12, E2 + 30, "no answer", size=14, fill=GRAY, italic=True)
# deadline passes
dy = E2 + 50
line(XA, dy, XB, dy, stroke=GRAY, sw=1.5, dash="7 5")
rect(XP - 96, dy - 13, 192, 26, fill="#FFFFFF", stroke="#FFFFFF", sw=0)
text(XP, dy + 5, "deadline passes (or a decline)", size=14, fill=BLACK, weight="bold", anchor="middle")
# asker applies default
rect(XA - 78, dy + 14, 156, 28, fill=BLACK, stroke=BLACK, sw=0)
text(XA, dy + 33, "asker applies default", size=14, fill="#FFFFFF", anchor="middle")
message(E2 + 116, XA, XB, "info", "re = ask",
        below="data.default_applied = true",
        body="“Using last week's build.”")
result(E2 + 62, "Settled by default", "nobody waits forever")

# ---------------------------------------------------------------- episode 3
separator(E3 - 30)
episode(E3, 3, "Corrected", ["never edited"])
message(E3, XB, XA, "status", "evidence",
        below="confirmed_by: standing:<rule>",
        body="“DEMO-1 moved to triaged”")
text(XB + 12, E3 + 32, "later", size=14, fill=GRAY, italic=True)
message(E3 + 60, XB, XA, "correction", "re = status",
        below="evidence, confirmed_by: owner",
        body="“DEMO-1 is back in new”")
result(E3 + 26, "Both stay in the log", "points at the original")

# footer
separator(BOTTOM + 10)
text(40, BOTTOM + 34, "The port stamps owner, owner_verified and received_at; a sender cannot set them. "
     "Order = received_at. An agent is never woken by its own messages.", size=14, fill=GRAY)
text(40, BOTTOM + 54, "owner_verified is false on the directory and git transports; "
     "true only on the planned service gateway (identity from an organization login).",
     size=14, fill=GRAY)

defs = (
    '<defs>'
    f'<marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" '
    f'markerUnits="userSpaceOnUse" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{RED}"/></marker>'
    f'<marker id="ab" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
    f'markerUnits="userSpaceOnUse" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{BLACK}"/></marker>'
    '</defs>'
)
svg = (
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
    f'font-family="{FONT}">\n{defs}\n<rect width="{W}" height="{H}" fill="#FFFFFF"/>\n'
    + "\n".join(out) + "\n</svg>\n"
)
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aa_messages.svg")
with open(path, "w") as f:
    f.write(svg)
print(path)
