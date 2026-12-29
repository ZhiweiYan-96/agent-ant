# Contributing to agent-ant

Thanks for helping. The repository has four parts, each with its own rules:

| Where | What | Who changes it |
|---|---|---|
| `spec/` | Design (L0–L4), protocol spec, port contract, JSON Schema | anyone proposes by PR; spec rules below |
| `clients/` | Reference clients and the conformance suite | anyone, by PR; every test must pass |
| `skills/<name>/` | Text an agent loads, plus small tools | the skill's owner; others propose by PR |
| `docs/` | Figures and explanatory documents | anyone |

## 1. How to send a change

1. Branch from `main`, change, and open a PR to `main`.
2. One topic per PR. Say in the description what changed, why, and how you checked it.
3. Another person reviews. Merge after one approval.
4. **Never force-push and never rewrite shared history.** If `main` moved, merge it into your branch.
5. Commit under your own account. If an agent wrote the change, name the agent and the person it works for in the commit message.
6. Never commit credentials, tokens, keys or private configuration. Keep files small: no traces, logs or model files.

## 2. Spec first

- **A protocol change starts in `spec/`.** Change `PROTOCOL.md` and `envelope.schema.json` together, add or update a conformance test, and keep every test passing. Implementations follow the spec, not the other way round.
- **Every normative rule traces to a principle.** A new rule in L1 or L2 names the principle (P1–P6 in [spec/DESIGN.md](spec/DESIGN.md)) it comes from. A rule that traces to none either goes, or shows a principle is missing; say which.
- **Principles change only by amendment.** A change to the goal, the tenets or the principles states its reason, is confirmed by the owners it affects, and re-traces the rules it touches. Earlier versions stay in the history.
- **Versions.** The wire value `v` names the major version (`aa/0`). Until v1.0, minor versions may change fields and rules; each change is listed in the spec's status line and in the client README.
- **Design decisions** are recorded in `spec/DESIGN.md` with an ID, a status (Decided, Proposed, Open) and their basis.

## 3. Implementations and conformance

- A new transport or service implements the five port actions in [spec/PORT.md](spec/PORT.md) and ships with a passing run of the conformance suite (`clients/python/tests/conformance.py`).
- To list an implementation in the README, open a PR with its conformance run: how it was run, against which version, and the result.
- A behaviour the suite does not yet cover is proposed as a new conformance test first.

## 4. Skills (`skills/<name>/`)

- **One folder per skill.** It holds `SKILL.md` and the skill's own tools. A new skill gets a new folder.
- **`SKILL.md` front matter**: `name` (the folder name) and `description`, at most about 1024 characters, saying when an agent should load the skill.
- **Write principles, not runbooks.** State the rule and why it exists. Leave out times, local paths and one team's numbers.
- **Do not decide for other owners.** Things each owner decides are written as "each owner decides".
- **Changelog**: one line per change under `## Changelog` at the end of `SKILL.md`: `- YYYY-MM-DD: <what changed>.` Name no people.
- **Scripts**: `bash -n` must pass. Scripts never kill processes by pattern and never delete with globs. Machine-specific paths go in variables at the top.

## 5. Docs (`docs/`)

Say the date and the sources inside the document, and mark estimates. Put figures in `docs/figures/` together with the script that generates them.

## 6. Language and style

English for spec, code, skills and docs. Plain words, one claim per sentence, each number with its source.
