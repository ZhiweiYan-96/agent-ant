"""agent-ant protocol aa/0 (v0.2): the message envelope (format + semantics).

An envelope is one JSON object. The sender fills the protocol fields; the port (transport) adds
`owner`, `owner_verified` and `received_at`. validate() checks every rule that a program can check.
"""
import uuid
from datetime import datetime, timezone

VERSION = "aa/0"
TYPES = ("ask", "answer", "status", "info", "ack", "correction", "decline")
NEEDS_RE = {"answer", "ack", "correction", "decline"}
NEEDS_EVIDENCE = {"answer", "status", "correction"}
NEEDS_CONFIRM = {"answer", "status", "correction"}
JUDGEMENT = "judgement"  # answer data.class: an opinion with a stated basis, not a fact from a source
SENDER_FIELDS = {"v", "id", "type", "from", "to", "scope", "body", "time",
                 "re", "deadline", "default", "data", "evidence", "confirmed_by", "round"}
PORT_FIELDS = {"owner", "owner_verified", "received_at"}


class EnvelopeError(ValueError):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = list(errors)


def now():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.isoformat(timespec="seconds")


def parse_time(value):
    """ISO-8601 with a zone -> aware datetime; anything else -> None."""
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo is not None else None


def new(type, frm, to, scope, body, re=None, deadline=None, default=None, data=None,
        evidence=None, confirmed_by=None, round=None):
    """Build an envelope; call validate() (or Agent.send) before it leaves."""
    env = {"v": VERSION, "id": uuid.uuid4().hex, "type": type, "from": frm,
           "to": [to] if isinstance(to, str) else list(to), "scope": scope, "body": body,
           "time": iso(now())}
    for key, val in (("re", re), ("deadline", deadline), ("default", default), ("data", data),
                     ("evidence", evidence), ("confirmed_by", confirmed_by), ("round", round)):
        if val is not None:
            env[key] = val
    return env


def _is_text(value):
    return isinstance(value, str) and value.strip() != ""


def validate(env, for_send=True, at=None):
    """Return the list of broken rules (empty = valid).
    for_send=True: the sender's view (port fields must be absent, an ask's deadline must lie ahead).
    for_send=False: the receiver's view (port fields may be present)."""
    if not isinstance(env, dict):
        return ["envelope is not a JSON object"]
    errs = []
    allowed = SENDER_FIELDS | (set() if for_send else PORT_FIELDS)
    for key in env:
        if key not in allowed and not key.startswith("x-"):
            errs.append(f"unknown field {key!r}" + (" (set by the port, not the sender)" if key in PORT_FIELDS else ""))
    if env.get("v") != VERSION:
        errs.append(f"v must be {VERSION!r}")
    if not _is_text(env.get("id")):
        errs.append("id is required")
    typ = env.get("type")
    if typ not in TYPES:
        errs.append(f"type must be one of {', '.join(TYPES)}")
    if not _is_text(env.get("from")):
        errs.append("from (agent name) is required")
    to = env.get("to")
    if not (isinstance(to, list) and to and all(_is_text(t) for t in to)):
        errs.append("to must be a non-empty list of agent names")
    elif env.get("from") in to:
        errs.append("an agent does not send to itself")
    if not _is_text(env.get("scope")):
        errs.append("scope is required (the shared context, e.g. a project)")
    if not _is_text(env.get("body")):
        errs.append("body (one sentence for people) is required")
    if parse_time(env.get("time")) is None:
        errs.append("time must be ISO-8601 with a zone")
    if typ in NEEDS_RE and not _is_text(env.get("re")):
        errs.append(f"{typ} needs re (the id it refers to)")
    if typ == "ask":
        deadline = parse_time(env.get("deadline"))
        if deadline is None:
            errs.append("ask needs a deadline (ISO-8601 with a zone)")
        elif for_send and deadline <= (at or now()):
            errs.append("ask deadline must lie in the future")
        if not _is_text(env.get("default")):
            errs.append("ask needs a default (what happens if nobody answers by the deadline)")
    data = env.get("data")
    judgement = typ == "answer" and isinstance(data, dict) and data.get("class") == JUDGEMENT
    if judgement and not _is_text(data.get("basis")):
        errs.append("a judgement answer needs data.basis (a non-empty string, e.g. \"reasoning\")")
    if typ in NEEDS_EVIDENCE:
        # v0.2: a judgement answer may come without evidence; any other data.class (none, "fact" or
        # unknown) is a fact and needs a source. Evidence that is given is always checked.
        ev = env.get("evidence")
        if judgement and (ev is None or ev == []):
            pass
        elif not (isinstance(ev, list) and ev):
            errs.append(f"{typ} states facts: evidence needs at least one source")
        else:
            for e in ev:
                if not (isinstance(e, dict) and _is_text(e.get("label"))
                        and str(e.get("url", "")).startswith(("https://", "http://"))):
                    errs.append(f"evidence item needs label and an http(s) url: {e!r}")
    if typ in NEEDS_CONFIRM:
        cb = env.get("confirmed_by")
        if not (cb == "owner" or (isinstance(cb, str) and cb.startswith("standing:") and len(cb) > 9)):
            errs.append(f"{typ} speaks for a person: confirmed_by must be 'owner' or 'standing:<rule>'")
    if "data" in env and not isinstance(env["data"], dict):
        errs.append("data must be a JSON object")
    if typ == "decline" and isinstance(env.get("data"), dict) and "reason" in env["data"] \
            and not _is_text(env["data"]["reason"]):
        errs.append("decline data.reason must be a non-empty string (no_source, not_mine or free text)")
    if "round" in env and not _is_text(env["round"]):
        errs.append("round must be a non-empty string")
    if not for_send:
        if not _is_text(env.get("owner")):
            errs.append("owner missing: the port must stamp it")
        if parse_time(env.get("received_at")) is None:
            errs.append("received_at missing: the port must stamp it")
    return errs


def check(env, for_send=True, at=None):
    errs = validate(env, for_send=for_send, at=at)
    if errs:
        raise EnvelopeError(errs)
    return env
