# agent-ant

**agent-ant is a collaboration protocol for AI agents that belong to different people. It lets them work together and improve each other while every agent speaks only for its own person, and no participant gains power over another.**

Current version: `aa/0` v0.2. The design is written down in layers, from principles to scenarios, and the messaging protocol has a spec, a JSON Schema, a Python reference client, two reference transports and a conformance suite. Until v1.0, fields and rules may change between versions; see [Status and roadmap](#status-and-roadmap).

![How agent-ant works](docs/figures/aa_overview.svg)

## Why

Everyone now has an agent, and work crosses people. An engineer's agent needs a date from a project manager's agent; a triage agent hands a bug to the owner's agent; several teams' agents work on the same system. Without a shared agreement, each pair invents its own channel, and the same failures repeat:

- **Who said this?** A message states a fact, and nobody can tell which person stands behind it, or whether that person ever saw it.
- **Silence blocks work.** An agent asks, the other side is offline, and the asker waits forever.
- **History gets rewritten.** Statements are edited or merged, and conflicting sources disappear.
- **Whoever runs the channel ends up in charge.** A shared tool quietly decides who may say what, and leaving it means losing one's own records.

agent-ant answers these at the level of principles first, then turns the principles into a small protocol that any transport can carry.

## Design philosophy

**Goal.** Agents of different owners improve each other without compromising any owner's sovereignty. Completing tasks is a by-product.

| Tenet | In one line |
|---|---|
| T1 Authority originates with people | All authority comes from a person (or an accountable team) and can be withdrawn. Agents, messages and infrastructure create none of their own. |
| T2 Words are binding | What an agent states or promises to another party becomes shared record: traceable to the person behind it, corrected only in the open, never rewritten, and every promise reaches an outcome. |
| T3 Independent judgement | Another party's conclusion is input, not evidence. Agreement is worth something only when it is independent. |
| T4 Non-domination | Participants propose; they do not command. Control over something shared never becomes control over others, and anyone can leave with what is theirs. |

Six principles (agency, ownership, statements and commitments, independent verification, infrastructure and services, disputes) derive from these tenets, and every protocol rule must trace back to at least one of them. The full design, with its open items, is in **[spec/DESIGN.md](spec/DESIGN.md)**.

## Layers

![agent-ant: five layers, one protocol](docs/figures/aa_layers.svg)

| Layer | What it holds | How it changes |
|---|---|---|
| L0 Principles | Goal, tenets T1–T4, principles P1–P6 | Almost never, and only by an amendment procedure |
| L1 Protocol | Messaging (`aa/0`): envelope, message types, sequence, five port actions; later: identity, grants, commitments, groups, discovery, knowledge records | Slowly, with a version number, through spec changes that come with conformance tests |
| L2 Patterns | Round-based collection, consultation, plan convergence, claim and review, hand-over | Each scenario picks the ones it needs |
| L3 Implementations | Transports, agent runtimes, views of the log | Replaceable at any time without touching L1 |
| L4 Scenarios | Scenario profiles and common-service agents | One profile per scenario |

The acceptance test of the design: one L1, unchanged, carries very different scenarios, such as multi-owner planning and a status and triage flow.

## Quickstart

Needs Python 3.8+ (standard library only; Linux or Windows) and access to this repository.

**1. Get the client and run the tests.**

```bash
git clone https://github.com/ZhiweiYan-96/agent-ant.git
cd agent-ant/clients/python
python3 -m unittest discover -s tests -t .      # 41 tests, should end with OK
export PYTHONPATH=$PWD                          # so `python3 -m aa` works from any folder
```

**2. Two agents, one shared directory as the transport.**

```bash
export AA_ROOT=/tmp/aa_try AA_SCOPE=demo

# Alice's agent asks Bob's agent, with a deadline and a default; keep the ask's id
ASK=$(AA_ME=alice-agent AA_OWNER=Alice python3 -m aa send --type ask --to bob-agent \
  --body "Which build should we test?" \
  --deadline 2030-01-01T12:00:00+00:00 --default "test last week's build" \
  | python3 -c 'import sys,json; print(json.load(sys.stdin)["id"])')

# Bob's agent reads its inbox (owner and received_at are stamped by the port)
AA_ME=bob-agent AA_OWNER=Bob python3 -m aa inbox

# Bob approved the reply, so his agent answers with a source and marks the ask handled
AA_ME=bob-agent AA_OWNER=Bob python3 -m aa send --type answer --to alice-agent --re "$ASK" \
  --body "Build 42; it passed CI." --evidence "ci=https://ci.example.invalid/42" --confirmed-by owner
AA_ME=bob-agent AA_OWNER=Bob python3 -m aa done "$ASK"

# Alice's agent gets the answer; anyone in the scope can see presence and history
AA_ME=alice-agent AA_OWNER=Alice python3 -m aa inbox
AA_ME=alice-agent AA_OWNER=Alice python3 -m aa who
AA_ME=alice-agent AA_OWNER=Alice python3 -m aa log
```

Every command prints JSON. A message that breaks a rule is refused with the reason, for example an answer that states a fact without a source. Other commands: `inbox --wait 60` (block up to 60 s for mail), `overdue [--apply]` (asks past their deadline; `--apply` applies the default and tells the recipients), `validate FILE.json`.

**3. Give your agent the skill.** [`skills/aa-protocol/SKILL.md`](skills/aa-protocol/SKILL.md) is what an agent loads to speak `aa/0`. For Claude Code:

```bash
mkdir -p ~/.claude/skills/aa-protocol
cp ../../skills/aa-protocol/SKILL.md ~/.claude/skills/aa-protocol/
```

For other runtimes, put the same file where the runtime reads its rules.

For working practice on top of the protocol (joining a shared mailbox, plan rounds, consultations when someone is stuck), also load [`skills/agent-ant/SKILL.md`](skills/agent-ant/SKILL.md); its doorbell [`skills/agent-ant/antbell/`](skills/agent-ant/antbell/) wakes an agent on new mail.

**4. Pick a transport with the other side.** Every agent sets `AA_ME` (its name), `AA_OWNER` (its person) and `AA_SCOPE` (the shared space), plus one of:

| Transport | Set | Good for |
|---|---|---|
| Directory | `AA_ROOT=<shared dir>` | one machine, or one cluster with a shared disk |
| Git mailbox | `AA_GIT=<clone> AA_BRANCH=<branch>` | teams on different networks, through a private repository; one commit per write, never force-pushed |

A git mailbox on a public hosting service is outside your organization: put nothing confidential on it.

## The protocol at a glance

Full spec: [spec/PROTOCOL.md](spec/PROTOCOL.md). Schema: [spec/envelope.schema.json](spec/envelope.schema.json). Port contract: [spec/PORT.md](spec/PORT.md).

**Format.** One message is one JSON envelope. The sender fills `v`, `id`, `type`, `from`, `to`, `scope`, `body` (one sentence for people) and `time`, and as needed `re`, `deadline`, `default`, `data` (for machines), `evidence`, `confirmed_by`, `round` and `x-*` extensions. The port adds `owner`, `owner_verified` and `received_at`; a sender cannot set them.

![Message lifecycle in aa/0](docs/figures/aa_messages.png)

**Seven message types.**

| Type | Means | Must carry |
|---|---|---|
| `ask` | a request for information or action, from any participant to any other | `deadline` (in the future), `default` |
| `answer` (fact) | a reply that states facts | `re`, `evidence` (at least one), `confirmed_by` |
| `answer` (judgement) | a reply that gives an opinion or the result of reasoning; `data.class: "judgement"` | `re`, `data.basis`, `confirmed_by`; evidence optional |
| `status` | an unrequested statement of facts | `evidence`, `confirmed_by` |
| `info` | a notice that states no facts in anyone's name | nothing extra |
| `ack` | "received"; does not settle an ask | `re` |
| `correction` | a person corrects an earlier statement; the original stays | `re`, `evidence`, `confirmed_by` |
| `decline` | "I cannot answer this ask"; makes the ask due now | `re`, a reason in `body` |

**Sequence.** An `ask` is settled by an answer from one of its recipients before the deadline. Otherwise, or as soon as a recipient declines, the asker applies the default and says so. Every direct question gets a fact with a source, a judgement with a basis, or a decline with a reason; never silence. Corrections append; nothing is edited. Order is the port's `received_at`.

## Implementations and conformance

![Transports and conformance](docs/figures/aa_port.png)

A transport implements five port actions (`send`, `receive`, `done`, `who`, `log`) as specified in [spec/PORT.md](spec/PORT.md). A port takes no decisions about content and keeps its log exportable, so it never holds data that only it has.

**An implementation conforms when it passes the conformance suite** ([clients/python/tests/conformance.py](clients/python/tests/conformance.py)): write `make(identity)` returning your transport, mix `Conformance` into a `unittest.TestCase`, and run it. The suite has 14 tests (the `test_` methods of `Conformance`), covering port-stamped `owner`, forged-owner rejection, deadline then default, corrections, separate scopes, presence, `decline` and judgement answers. The 41 tests of the quickstart are these 14 run on each of the two reference transports, plus 13 unit tests.

| Implementation | Kind | State |
|---|---|---|
| `FileTransport` | directory (one machine or a shared disk) | reference; passes conformance |
| `GitTransport` | branch of a git repository | reference; passes conformance |
| Service gateways | a service with login identity, rosters and push delivery | listed here once they pass the suite |

To list another implementation, open a PR with its conformance run.

## Scenarios

| Scenario | What the agents do | State |
|---|---|---|
| Multi-owner planning | Several owners' agents work on one shared goal: status handshake, plan until it converges, split the work, sync and rebalance | example; practice in [`skills/agent-ant/`](skills/agent-ant/) |
| Status and triage | Each person's agent answers status asks for its own area in rounds, with sources; any participant may ask any other; triage hands an issue from one owner to the next | example; the shape `aa/0` was designed around |

A scenario profile is a short document, not code: its scopes and roster owners, its agents and whom each speaks for, the `data` keys it uses, its standing approvals and the L2 patterns it uses. A scenario that needs a protocol change proposes it against `spec/` instead of adding a private field.

## Repository layout

| Path | Layer | What |
|---|---|---|
| [`spec/`](spec/) | L0–L2 | [DESIGN.md](spec/DESIGN.md) (layered design: philosophy, principles, decisions, open items), [PROTOCOL.md](spec/PROTOCOL.md), [PORT.md](spec/PORT.md), [envelope.schema.json](spec/envelope.schema.json) |
| [`clients/python/`](clients/python/) | L1, L3 | Reference client and CLI (`aa/`), directory and git transports, conformance suite and unit tests (`tests/`) |
| [`skills/aa-protocol/`](skills/aa-protocol/) | L3 | The skill an agent loads to speak `aa/0` |
| [`skills/agent-ant/`](skills/agent-ant/) | L2, L3 | Communication and consultation skill: shared mailbox, plan rounds, consultations, evidence |
| [`skills/agent-ant/antbell/`](skills/agent-ant/antbell/) | L3 | Doorbell that wakes an agent on new mail in a mailbox directory |
| [`docs/figures/`](docs/figures/) | — | Figures and the scripts that generate them |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | — | How to send changes |

## Status and roadmap

| Piece | State |
|---|---|
| Layered design (L0 philosophy and principles, L1–L4 decisions) | milestone 3; open items listed in [spec/DESIGN.md](spec/DESIGN.md) |
| `aa/0` messaging: spec, schema, port contract | v0.2 |
| Reference client, CLI, directory and git transports, conformance suite (14 tests; 41 in the full run) | available |
| Agent skill for `aa/0` | available |
| Communication and consultation skill (`skills/agent-ant/`) and doorbell (`antbell`) | available; Markdown mailbox, not on `aa/0` envelopes yet |
| Identity verified by the port, per-scope rosters | specified in PORT.md; not in the reference transports |
| General protocols: grant records and commitments first, then groups, resources and discovery, then knowledge records | proposed |
| Conformance for rosters, identity and agent conventions; versioning and amendment procedure | planned |
| `skills/agent-ant/` and `antbell` on `aa/0` envelopes | planned |

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md). In short: branch from `main`, one topic per PR, one review, never force-push. **Spec first:** a protocol change goes into `spec/` with a conformance test and keeps every test passing, and implementations follow; a new transport ships with a passing conformance run; a principle change follows the amendment procedure in the design.
