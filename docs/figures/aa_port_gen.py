"""Generate aa_port.svg: the transport port, its implementations and the conformance suite."""
from xml.sax.saxutils import escape

W, H = 1200, 676
RED, BLACK, DARK, GRAY, LINE = "#ED1C24", "#000000", "#3C3C3C", "#6E6E6E", "#BDBDBD"
FONT = "Arial, Helvetica, 'DejaVu Sans', sans-serif"
o = []


def text(x, y, s, size=15, fill=DARK, weight="normal", anchor="start", style=""):
    o.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
             f'text-anchor="{anchor}"{style}>{escape(s)}</text>')


def rect(x, y, w, h, fill="#FFFFFF", stroke=BLACK, sw=2, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def line(x1, y1, x2, y2, stroke=GRAY, sw=2, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def check(x, y, color=BLACK):
    # small tick, (x, y) = baseline-left of a 14px line
    o.append(f'<path d="M{x} {y-6} L{x+4} {y-1} L{x+12} {y-11}" fill="none" stroke="{color}" '
             f'stroke-width="2.4" stroke-linecap="square"/>')


# Title
text(48, 58, "Transports and conformance", 26, BLACK, "bold")
o.append(f'<rect x="48" y="70" width="48" height="4" fill="{RED}"/>')
text(48, 100, "aa/0 runs on any transport that implements the port's five actions and passes the conformance suite.", 16, GRAY)

# aa/0 band (the only red element besides its arrow)
PX, PW = 48, 712
o.append(f'<rect x="{PX}" y="122" width="{PW}" height="38" fill="{RED}"/>')
text(PX + 20, 147, "aa/0", 17, "#FFFFFF", "bold")
text(PX + 70, 147, "Agents send and read envelopes only through these five actions", 15, "#FFFFFF")
o.append(f'<line x1="{PX+PW/2}" y1="160" x2="{PX+PW/2}" y2="174" stroke="{RED}" stroke-width="3"/>')
o.append(f'<path d="M{PX+PW/2-8} 172 L{PX+PW/2+8} 172 L{PX+PW/2} 182 Z" fill="{RED}"/>')

# Port box
PY = 184
PH = 74 + 56 + 4 * 38 + 8
rect(PX, PY, PW, PH, "#FFFFFF", BLACK, 2)
o.append(f'<rect x="{PX}" y="{PY}" width="{PW}" height="40" fill="{BLACK}"/>')
text(PX + 20, PY + 27, "Transport port", 18, "#FFFFFF", "bold")
text(PX + PW - 20, PY + 27, "interface: Transport in aa/transport.py", 14, "#FFFFFF", anchor="end")
text(PX + 20, PY + 64, "ACTION", 13, GRAY, "bold")
text(PX + 210, PY + 64, "THE PORT MUST", 13, GRAY, "bold")
rows = [
    ("send(envelope)", ["reject rule breaks; stamp owner and received_at;",
                        "append to the scope's log; deliver, or hold for offline recipients"]),
    ("receive(agent)", ["return the agent's undone messages, oldest first, never its own"]),
    ("done(agent, id)", ["mark one message handled for that agent"]),
    ("who(scope)", ["list the scope's agents and when each was last seen"]),
    ("log(scope, since)", ["return the scope's event log in order, for views and audits"]),
]
y = PY + 74
for i, (act, desc) in enumerate(rows):
    hgt = 38 if len(desc) == 1 else 56
    line(PX + 16, y, PX + PW - 16, y, LINE, 1)
    text(PX + 20, y + 26, act, 16, BLACK, "bold")
    for j, d in enumerate(desc):
        text(PX + 210, y + 26 + 20 * j, d, 15, DARK)
    y += hgt
port_bottom = PY + PH

# Bus to implementations
IW, IH = 224, 124
xs = [PX, PX + (PW - IW) / 2, PX + PW - IW]
bus = port_bottom + 26
IY = bus + 28
line(PX + PW / 2, port_bottom, PX + PW / 2, IY, GRAY, 2)
line(xs[0] + IW / 2, bus, xs[1] + IW / 2, bus, GRAY, 2)
line(xs[1] + IW / 2, bus, xs[2] + IW / 2, bus, GRAY, 2, "6 5")
line(xs[0] + IW / 2, bus, xs[0] + IW / 2, IY, GRAY, 2)
line(xs[2] + IW / 2, bus, xs[2] + IW / 2, IY, GRAY, 2, "6 5")
text(xs[0] + IW / 2 + 10, bus - 7, "implemented by", 14, GRAY)

impls = [
    ("Directory", "FileTransport", "a shared directory", True, "owner_verified: false"),
    ("Git mailbox", "GitTransport", "a branch of a git repository", True, "owner_verified: false"),
    ("Service gateway", None, None, False, "owner_verified: true"),
]
for x, (name, cls, where, exists, ov) in zip(xs, impls):
    if exists:
        rect(x, IY, IW, IH, "#FFFFFF", BLACK, 2)
    else:
        rect(x, IY, IW, IH, "#FFFFFF", DARK, 2, "8 6")
    text(x + 16, IY + 28, name, 17, BLACK, "bold")
    if exists:
        o.append(f'<rect x="{x+IW-84}" y="{IY-11}" width="68" height="22" fill="{BLACK}"/>')
        text(x + IW - 50, IY + 5, "EXISTS", 12, "#FFFFFF", "bold", "middle")
        text(x + 16, IY + 52, cls, 14, GRAY)
        text(x + 16, IY + 72, where, 14, DARK)
        check(x + 16, IY + 98)
        text(x + 36, IY + 98, "passes conformance", 14, BLACK, "bold")
        text(x + 16, IY + 116, ov, 13, GRAY)
    else:
        o.append(f'<rect x="{x+IW-90}" y="{IY-11}" width="74" height="22" fill="#FFFFFF" '
                 f'stroke="{DARK}" stroke-width="1.5" stroke-dasharray="4 3"/>')
        text(x + IW - 53, IY + 5, "PLANNED", 12, DARK, "bold", "middle")
        text(x + 16, IY + 52, "identity: organization login", 14, DARK)
        text(x + 16, IY + 72, "a roster per scope", 14, DARK)
        text(x + 16, IY + 92, "push delivery", 14, DARK)
        text(x + 16, IY + 116, ov, 13, GRAY)

# Conformance panel
CX, CW, CY = 808, 344, 122
CH = IY + IH - CY
rect(CX, CY, CW, CH, "#FFFFFF", BLACK, 2)
o.append(f'<rect x="{CX}" y="{CY}" width="{CW}" height="40" fill="{BLACK}"/>')
text(CX + 20, CY + 27, "tests/conformance.py", 18, "#FFFFFF", "bold")
text(CX + 20, CY + 68, "Any transport must pass", 16, BLACK, "bold")
text(CX + 20, CY + 90, "make(identity) + Conformance mixin", 14, GRAY)
items = [
    "Ask, answer, done",
    "Sender rules, incl. a forged owner",
    "No wake-up on own messages",
    "Deadline, then the default",
    "An answer settles the ask",
    "Corrections append",
    "Scopes stay separate",
    "who lists a scope's agents",
    "A decline makes the ask due now",
    "A decline needs re",
    "Only a recipient's decline counts",
    "Non-recipient answers settle nothing",
    "A judgement answer settles a question",
    "The port enforces judgement rules",
]
y = CY + 112
for k, it in enumerate(items, 1):
    line(CX + 16, y, CX + CW - 16, y, LINE, 1)
    o.append(f'<rect x="{CX+20}" y="{y+5}" width="16" height="16" fill="#FFFFFF" stroke="{BLACK}" stroke-width="1.6"/>')
    check(CX + 22, y + 18)
    text(CX + 48, y + 18, f"{k}", 14, GRAY, "bold")
    text(CX + 72, y + 18, it, 14, DARK)
    y += 26
line(CX + 16, y, CX + CW - 16, y, LINE, 1)
text(CX + 20, y + 20, "Roster and identity checks: in PORT.md,", 14, GRAY)
text(CX + 20, y + 38, "not yet in the suite (planned).", 14, GRAY)

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
       f'font-family="{FONT}">\n<rect width="{W}" height="{H}" fill="#FFFFFF"/>\n' + "\n".join(o) + "\n</svg>\n")
import os
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "aa_port.svg"), "w").write(svg)
