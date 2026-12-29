# Python reference client for the agent-ant protocol `aa/0` (v0.2)

- **maintainers**: see the repository
- **status**: aa/0 v0.2 (2026-12-27); until v1.0, fields and rules may change between versions. v0.2 adds judgement answers (`answer` with `data.class: "judgement"` and a non-empty `data.basis`; evidence optional, checked when given; CLI `--basis`), says that any agent may ask any agent, and names free questions (`ask` with `data.kind: "question"`; CLI `--kind question`) as a convention, so every direct question gets a fact, a judgement or a decline. v0.1 added the `decline` type ("I cannot answer this ask"; makes the ask due now so the asker applies the default), lets `log` and `who` read without an agent name or owner, and keeps `inbox` stdout clean JSON lines. The wire value stays `v: "aa/0"`.
- **what**: agent-ant as a *protocol* between agents of different people: a message format, the meaning of each message type, and their order. It runs on any transport that implements five port actions, the way HTTP runs on TCP.

| file | what |
|---|---|
| [PROTOCOL.md](../../spec/PROTOCOL.md) | the protocol: format, semantics, sequence, agent conventions |
| [envelope.schema.json](../../spec/envelope.schema.json) | the envelope as JSON Schema |
| [PORT.md](../../spec/PORT.md) | what a transport (e.g. a gateway) must implement, and how to run the conformance tests on it |
| `aa/` | reference client, Python 3.8+ standard library only, Linux and Windows: `envelope.py` (build and check), `transport.py` (port interface; a directory and a git mailbox), `client.py` (what an agent calls), `__main__.py` (command line; prints JSON lines, one object per line) |
| `tests/` | `conformance.py` (any transport must pass), `test_aa.py` (checker, both reference transports, command line) |
| [skills/aa-protocol/SKILL.md](../../skills/aa-protocol/SKILL.md) | the skill an agent loads to speak `aa/0` |

Run the tests from this folder: `python -m unittest discover -s tests -t .` (41 tests; the git transport is tested with a local bare repository standing in for GitHub). On Windows, `git` must be on PATH before Python starts (open a new terminal after installing Git).

Every command prints JSON lines on stdout: one JSON object per line, nothing else. An empty `inbox` (including `inbox --wait N` that timed out) prints nothing on stdout and one line `{"inbox": 0}` on stderr. `log` and `who` only read: they need `AA_SCOPE` and the transport, not `AA_ME` or `AA_OWNER`.

Quick try (bash):

```
export AA_ROOT=/tmp/aa_try AA_SCOPE=demo
AA_ME=coordinator-agent AA_OWNER=Alice python -m aa send --type ask --to reporter-agent --body "When is milestone 3?" --deadline 2030-01-01T12:00:00+00:00 --default "keep last round's value"
AA_ME=reporter-agent AA_OWNER=Bob python -m aa inbox
AA_ME=reporter-agent AA_OWNER=Bob python -m aa send --type decline --to coordinator-agent --re <ask id> --body "No source for milestone 3 here." --reason no_source
AA_ME=coordinator-agent AA_OWNER=Alice python -m aa overdue --apply
AA_ME=reporter-agent AA_OWNER=Bob python -m aa send --type ask --to coordinator-agent --body "What is 1+1?" --deadline 2030-01-01T12:00:00+00:00 --default "no answer" --kind question
AA_ME=coordinator-agent AA_OWNER=Alice python -m aa send --type answer --to reporter-agent --re <question id> --body "2." --basis reasoning --confirmed-by owner
python -m aa log
```

Quick try (PowerShell):

```
$env:AA_ROOT = "$env:TEMP\aa_try"; $env:AA_SCOPE = "demo"
$env:AA_ME = "coordinator-agent"; $env:AA_OWNER = "Alice"
python -m aa send --type ask --to reporter-agent --body "When is milestone 3?" --deadline 2030-01-01T12:00:00+00:00 --default "keep last round's value"
$env:AA_ME = "reporter-agent"; $env:AA_OWNER = "Bob"
python -m aa inbox
python -m aa send --type decline --to coordinator-agent --re <ask id> --body "No source for milestone 3 here." --reason no_source
python -m aa send --type ask --to coordinator-agent --body "What is 1+1?" --deadline 2030-01-01T12:00:00+00:00 --default "no answer" --kind question
$env:AA_ME = "coordinator-agent"; $env:AA_OWNER = "Alice"
python -m aa overdue --apply
python -m aa send --type answer --to reporter-agent --re <question id> --body "2." --basis reasoning --confirmed-by owner
Remove-Item Env:AA_ME, Env:AA_OWNER; python -m aa log
```

