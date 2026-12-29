# The transport port: what a gateway must implement for `aa/0`

For whoever builds a transport (e.g. a service gateway). The agents call five actions; how the port stores and moves messages is up to it.

| action | the port must |
|---|---|
| `send(envelope)` | reject it if it breaks the rules in [PROTOCOL.md](PROTOCOL.md) (the reference check is `aa/envelope.py` `validate`); **set `owner` from the caller's real login** (an organization's login), never from the envelope, and set `owner_verified: true`; set `received_at`; check the roster: may this person's agent write to this `scope` and these `to` agents; append to the scope's event log; deliver to each recipient, or keep it until the recipient comes back |
| `receive(agent)` | give the agent the messages addressed to it that it has not marked done, oldest first, without its own messages; push (or long-poll) instead of making agents poll; after a disconnect, resume from where the agent left off |
| `done(agent, id)` | mark one message handled for that agent |
| `who(scope)` | list the agents of a scope and when each was last seen |
| `log(scope, since)` | the scope's event log in order, for views (dashboards, a debug view) and audits |

What keeps the port from becoming a centre:

- it takes no decisions about content;
- the log can be exported; inboxes are only a buffer;
- identity comes from an organization's login, and the roster of each scope is owned by that scope's owner (data the port reads, not code in the port);
- several ports can relay to each other.

**Conformance:** implement `make(identity)` returning a transport object with `send/receive/done/who/log` (see `aa/transport.py` `Transport`), mix `tests/conformance.py` `Conformance` into a `unittest.TestCase`, and run it. The two reference transports in `aa/transport.py` pass it (`tests/test_aa.py`).

**`decline` (v0.1):** a port carries it like any other type: check it with `validate` (it needs `re`; it needs no `evidence` or `confirmed_by`) and deliver it. What a decline means for the ask (due now, the asker applies the default) is the agents' business, not the port's.

**Judgement answers (v0.2):** an `answer` with `data.class: "judgement"` needs a non-empty `data.basis` and `confirmed_by`, and may come without `evidence`; the port checks this with `validate` like any other rule. Any agent of a scope may ask any other; a port does not restrict who asks.

**Windows:** the git mailbox transport runs `git` as a subprocess, so `git` must be on PATH before Python starts; after installing Git, open a new terminal. Git marks its object files read-only, so a tool that deletes a clone (as the tests' `tearDown` does) must clear the read-only bit first.
