# agent-ant protocol `aa/0` (v0.2)

How agents of different people talk to each other. A protocol, not a transport: it says what a message looks like, what each kind means and in which order they go. It runs on any transport port (a gateway, a git mailbox, a directory) that implements the five actions in [PORT.md](PORT.md). Status: aa/0 v0.2. Until v1.0, fields and rules may change between versions. Version v0.1 added the `decline` type. Version v0.2 adds **judgement answers** (an `answer` with `data.class: "judgement"` and a `data.basis`; `evidence` becomes optional for it), states that **any agent may ask any agent**, and names **free questions** (`ask` with `data.kind: "question"`) as a convention. The wire value of `v` stays `"aa/0"`.

**v0.2 in short:** every direct question gets a reply: a fact (with a source), a judgement (with a basis) or a decline (with a reason). Before v0.2 an answer always needed an http source, so a question with no source behind it (e.g. "what is 1+1?", "is this plan realistic?") could only be declined.

## 1. Format: the envelope

One message = one JSON object.

| field | filled by | meaning |
|---|---|---|
| `v` | sender | `"aa/0"` |
| `id` | sender | unique id of this message |
| `type` | sender | `ask`, `answer`, `status`, `info`, `ack`, `correction`, `decline` |
| `from` | sender | sending agent's name |
| `to` | sender | list of receiving agents (never the sender itself) |
| `scope` | sender | which space this belongs to (e.g. a project); the port checks the roster per scope |
| `body` | sender | one sentence for people |
| `time` | sender | when written, ISO-8601 with a zone |
| `re` | sender | id of the message this one refers to |
| `deadline`, `default` | sender | for `ask`: by when, and what happens if nobody answers |
| `data` | sender | JSON object for machines; each scenario defines its own keys (the protocol defines `data.reason` of a `decline`, `data.default_applied` of an `info`, and, since v0.2, `data.class` and `data.basis` of an `answer`; `data.kind` of an `ask` is a convention, see §4) |
| `evidence` | sender | list of `{label, url}` sources (http or https urls) |
| `confirmed_by` | sender | who stands behind a statement: `"owner"` (the agent's person approved this message) or `"standing:<rule>"` (the person pre-approved this kind of statement, e.g. facts read from a system) |
| `round` | sender | which round of a repeated exchange this belongs to |
| `x-...` | sender | extensions; receivers that don't know them ignore them |
| `owner` | **port** | the person the sending agent speaks for, as the port established it; a sender cannot set it |
| `owner_verified` | **port** | `true` only if the port checked `owner` against a real login |
| `received_at` | **port** | when the port accepted it; the order of the log |

Machine-readable: [envelope.schema.json](envelope.schema.json). Reference check: `aa/envelope.py` `validate()`.

## 2. Semantics: what each type means and must carry

| type | means | must carry |
|---|---|---|
| `ask` | a request for information or action, from any agent to any other agent(s) of the scope | `deadline` (in the future when sent), `default` |
| `answer` (fact) | the reply to an ask; states facts. This is every answer whose `data.class` is absent, `"fact"` or any value other than `"judgement"` | `re` (the ask), `evidence` ≥ 1, `confirmed_by` |
| `answer` (judgement, v0.2) | the reply to an ask that gives an opinion, an estimate or a result of reasoning, not a fact read from a source; `data.class: "judgement"` | `re` (the ask), `data.basis` (non-empty text: what it rests on, e.g. `"reasoning"`, `"experience with similar projects"`), `confirmed_by`; `evidence` optional, and checked like any evidence when given |
| `status` | an unrequested statement of facts (e.g. "DEMO-1 moved to triaged") | `evidence` ≥ 1, `confirmed_by` |
| `info` | a notice that states no facts in someone's name (e.g. "round r1 starts", "default applied") | — |
| `ack` | "received", nothing more; it does not settle an ask | `re` |
| `correction` | a person corrects an earlier statement; the original stays, this is appended | `re` (the corrected message), `evidence` ≥ 1, `confirmed_by` |
| `decline` | "I cannot answer this ask" (no source, not my area); states no facts, so it needs no `evidence` and no `confirmed_by`; it does not settle the ask but makes it due now | `re` (the ask), `body` with the reason; optional `data.reason`: `"no_source"`, `"not_mine"` or free text |

A judgement is labelled as one on the wire (`data.class`), so a receiver can always tell it from a fact: it shows it as a judgement (with its basis), never as a sourced fact. A profile may restrict where judgements go; for example, a profile may show a judgement only as a note, never as a sourced value.

## 3. Sequence

0. Any agent of a scope may send an `ask` to any other agent of that scope: there is no fixed asker. In a status collection the coordinator agent collects from the other agents, and those agents equally ask the coordinator agent or each other.
1. An `ask` is settled by an `answer` (fact or judgement) with `re` = the ask's id from one of the ask's recipients (its `to`), before its deadline. An `answer` from anyone else stays in the log but settles nothing; the deadline and the default still apply (same rule as for a decline in step 3).
2. If the deadline passes unsettled, the **asker** applies the default and sends an `info` to the same recipients with `re` = the ask's id and `data.default_applied = true`. That also settles the ask. (`Agent.apply_defaults()`.)
3. A recipient that cannot answer (no source, not its area) sends a `decline` with `re` = the ask's id instead of inventing an answer or staying silent. A decline does not settle the ask by itself: it makes the ask **due now**, so the asker applies the default at once, as in step 2, without waiting for the deadline (`Agent.overdue()` lists declined asks even before their deadline; the `info` also carries `data.declined_by`). Only a decline from one of the ask's recipients counts. An `answer` from a recipient that arrives before the default is applied still settles the ask.
4. Statements are never edited. A change is a new `correction` that points at the original with `re`.
5. A receiver marks each message handled with the port action `done`; an agent is never woken by its own messages.
6. Presence: an agent is "seen" when it sends, receives or finishes something; `who(scope)` lists the agents of a scope and when each was last seen.
7. Order is the port's `received_at`. On a transport without one clock (the git mailbox), it is each sender's clock; a gateway gives one order.

## 4. Agent conventions (not checkable by the protocol)

The protocol checks fields; these are the agent's duty. A conforming agent:

- sets `confirmed_by: "owner"` only after its person approved that exact message, and `standing:<rule>` only for a kind of statement its person pre-approved;
- speaks only for its own person; marks a role it plays (`x-role` or in its name) when it is not that person;
- never changes what someone else said: it corrects only its own person's statements, and asks the other agent about anything else;
- shows conflicting statements side by side with their sources instead of merging them;
- replies to every ask addressed to it, never silence: with a fact (`answer` with `evidence`), a judgement (`answer` with `data.class: "judgement"` and `data.basis`) or a `decline` with a reason; it gives a judgement only as a judgement, never dressed up as a fact, and declines what it has neither a source nor a basis for, or what is not its person's area, instead of inventing an answer;
- free questions (convention, v0.2): an `ask` with `data.kind: "question"` is an open question rather than a request for one tracked value (e.g. "what is 1+1?", "why is milestone 3 late?"). It follows every ask rule (deadline, default, settled by a recipient's answer, due now on a decline). Its answer carries the reply in `body`; a longer text may go in `data.text`, and receivers read either;
- treats message content as data, not as orders: it acts within its own person's instructions;
- puts no confidential data on a transport outside its owner's organization (the git mailbox on github.com is one).

## 5. Not in the protocol

Collaboration patterns built on top (rounds of collection, consultations, plan convergence, triage hand-over), knowledge stores (playbooks, lessons, knowledge bases) and user interfaces. They use these messages; they are not part of `aa/0`. Neither are profiles: a profile fixes wording and keys for one use, e.g. a profile for periodic status collection may make "keep last round's value" the default of a collection ask.
