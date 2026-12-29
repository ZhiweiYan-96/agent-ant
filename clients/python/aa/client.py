"""agent-ant protocol aa/0 (v0.2): what an agent calls. Builds envelopes, checks them, and keeps
the sequence rules: an ask gets an answer from one of its recipients by its deadline, or the asker applies the
default and says so. An answer from anyone else settles nothing.
A decline does not settle an ask; it makes the ask due now, so the asker applies the default at once.
v0.2: an answer may be a judgement (data.class "judgement" with data.basis; evidence optional); it settles
the ask like a fact answer. Anyone may ask anyone; a free question is an ask with data.kind "question"."""
from .envelope import JUDGEMENT, iso, new, now, parse_time

DECLINE_REASONS = ("no_source", "not_mine")  # suggested values of data.reason; free text is allowed too


class Agent:
    def __init__(self, name, transport, scope):
        self.name = name
        self.t = transport
        self.scope = scope

    def _send(self, type, to, body, **kw):
        return self.t.send(new(type, self.name, to, self.scope, body, **kw))

    # ---- the seven message types
    def ask(self, to, body, deadline, default, data=None, round=None):
        if not isinstance(deadline, str):
            deadline = iso(deadline)
        return self._send("ask", to, body, deadline=deadline, default=default, data=data, round=round)

    def answer(self, re, to, body, evidence, confirmed_by, data=None, round=None):
        return self._send("answer", to, body, re=re, evidence=evidence, confirmed_by=confirmed_by,
                          data=data, round=round)

    def judgement(self, re, to, body, basis, confirmed_by, evidence=None, data=None, round=None):
        """An answer that gives an opinion, not a fact from a source: data.class "judgement",
        data.basis says what it rests on (e.g. "reasoning"). Evidence is optional; if given it must be valid."""
        data = dict(data or {}, **{"class": JUDGEMENT, "basis": basis})
        return self._send("answer", to, body, re=re, evidence=evidence or None, confirmed_by=confirmed_by,
                          data=data, round=round)

    def question(self, to, body, deadline, default, data=None, round=None):
        """A free question (convention): an ask with data.kind "question". Any agent may ask any agent."""
        return self.ask(to, body, deadline, default, data=dict(data or {}, kind="question"), round=round)

    def status(self, to, body, evidence, confirmed_by, data=None, round=None):
        return self._send("status", to, body, evidence=evidence, confirmed_by=confirmed_by, data=data, round=round)

    def info(self, to, body, re=None, data=None, round=None):
        return self._send("info", to, body, re=re, data=data, round=round)

    def ack(self, re, to, body="received", round=None):
        return self._send("ack", to, body, re=re, round=round)

    def correct(self, re, to, body, evidence, confirmed_by="owner", data=None, round=None):
        return self._send("correction", to, body, re=re, evidence=evidence, confirmed_by=confirmed_by,
                          data=data, round=round)

    def decline(self, re, to, body, reason=None, data=None, round=None):
        """"I cannot answer this ask" (no source, not my area). `body` says why, for people;
        `reason` goes to data.reason: "no_source", "not_mine" or free text. Needs no evidence and no
        confirmed_by. It does not settle the ask: it makes the ask due now for the asker."""
        if reason is not None:
            data = dict(data or {}, reason=reason)
        return self._send("decline", to, body, re=re, data=data, round=round)

    # ---- receiving
    def inbox(self, timeout=0.0, interval=2.0):
        return self.t.receive(self.name, timeout=timeout, interval=interval)

    def done(self, msg_id):
        return self.t.done(self.name, msg_id)

    def who(self):
        return self.t.who(self.scope)

    def log(self, since=None):
        return self.t.log(self.scope, since=since)

    # ---- sequence: deadline, decline and default
    def _due(self, events, at):
        """[(ask, [agents that declined it])] for my asks that are due and not settled.
        Only a recipient of the ask can settle it with an answer or decline it; an answer or decline
        from anyone else stays in the log but counts for nothing."""
        applied = {e.get("re") for e in events
                   if e["type"] == "info" and (e.get("data") or {}).get("default_applied")}
        answered = {}  # ask id -> names of the agents that answered it
        declined = {}  # ask id -> names of the agents that declined it
        for e in events:
            if e["type"] == "answer":
                answered.setdefault(e.get("re"), []).append(e["from"])
            elif e["type"] == "decline":
                declined.setdefault(e.get("re"), []).append(e["from"])
        due = []
        for e in events:
            if e["type"] != "ask" or e["from"] != self.name or e["id"] in applied:
                continue
            if any(n in e["to"] for n in answered.get(e["id"], ())):  # settled by a recipient's answer
                continue
            by = [d for d in declined.get(e["id"], ()) if d in e["to"]]  # only a recipient can decline
            if by or parse_time(e["deadline"]) <= at:
                due.append((e, by))
        return due

    def overdue(self, at=None):
        """My asks that are due with no answer from a recipient and no default applied yet: the deadline has passed,
        or a recipient declined the ask (a decline makes the ask due now, even before its deadline)."""
        return [ask for ask, _ in self._due(self.log(), at or now())]

    def apply_defaults(self, at=None):
        """For each due ask: say, to everyone it was sent to, that the default now applies."""
        sent = []
        for ask, by in self._due(self.log(), at or now()):
            data = {"default_applied": True, "default": ask["default"]}
            if by:
                data["declined_by"] = by
                body = f"Declined by {', '.join(by)}; applying the default: {ask['default']}"
            else:
                body = f"No answer by the deadline; applying the default: {ask['default']}"
            sent.append(self.info(ask["to"], body, re=ask["id"], data=data, round=ask.get("round")))
        return sent
