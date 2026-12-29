# agent-ant Layered Design Considerations

| Item | Value |
|---|---|
| Document | agent-ant layered design considerations (design tracker) |
| Edition | Milestone snapshot **3** (2026-12-27) |
| Status | Working design. Each item is marked Decided, Proposed or Open; only Decided items are settled, and the open items are listed in section 8. |
| Update policy | Updated by the maintainers at milestones. |
| Inputs | Current agent-ant practice (`skills/agent-ant/SKILL.md`); the aa/0 protocol versions and their conformance suite; design reviews |

## 0. Conventions

- **Status values**:
  - **Decided**: confirmed by the maintainers.
  - **Proposed**: awaiting confirmation.
  - **Open**: no proposal yet.
- **Normative keywords**: MUST, MUST NOT, SHOULD and MAY as in RFC 2119.
- **Identifiers**:
  - G: goal.
  - T: tenet.
  - P: principle.
  - D: design decision.
  - Q: open item.

## 1. Overview

| Layer | Role | How it is constrained | Scope | Status |
|---|---|---|---|---|
| L0 Principles | Governing layer: design philosophy, principles, amendment procedure | Every L1 and L2 rule MUST trace to a principle; L3 and L4 MUST NOT violate any principle | Protocol specification and conformance tests | Proposed |
| L1 Interface | Protocol core, versioned, with conformance tests | Derived from L0 | Messaging, general protocols | Messaging implemented (aa/0 v0.2); general protocols proposed |
| L2 Collaboration patterns | Optional patterns built on L1, published as specifications | Derived from L0; use L1 primitives only | Patterns and conduct conventions | Not extended; reviewed against L0 |
| L3 Implementations | Replaceable implementations | MUST NOT violate L0 | Transports, runtimes, views | Partially implemented |
| L4 Scenarios and applications | Scenario profiles and common-service agents | MUST NOT violate L0; MUST NOT modify L1 | Status collection, multi-owner planning | Example profiles only, not shipped here |

**Acceptance criterion** (Decided): one unmodified version of L1 MUST support both example scenarios: status collection and multi-owner planning.

**Positioning** (Proposed): agent-ant is a collaboration protocol that lets agents of different owners improve each other without compromising any owner's sovereignty (see 2.3).

---

## 2. L0 Principles

### 2.1 Composition

| Part | Content | Testable |
|---|---|---|
| Design philosophy | Goal (G), tenets (T1–T4), order of precedence | Not directly; resolves conflicts between principles |
| Principles | Constraints derived from the tenets (P1–P6) | Yes: every L1/L2 rule traces to at least one principle |
| Amendment procedure | How L0 itself changes | Yes |

### 2.2 Scope of application

- **L1, L2**: every normative rule MUST trace to at least one principle. A rule that does not trace either SHOULD be removed or indicates a missing principle.
- **L3, L4**: MUST NOT violate any principle. They are not required to be derived from L0.
- **Out of scope**: repository engineering conventions such as code style, CI and directory layout.

### 2.3 Design philosophy (Proposed)

The design philosophy contains no scenario elements (media, deadlines, rounds, business objects).

**Goal**

| ID | Statement |
|---|---|
| G | Agents of different owners improve each other without compromising any owner's sovereignty. Completing tasks is a by-product. |

**Tenets**

| ID | Tenet | Statement |
|---|---|---|
| T1 | Authority originates with people | All authority in a collaboration comes from its owner, an individual or an accountable team, and the owner can withdraw it. Agents, messages and infrastructure create no authority of their own. |
| T2 | Words are binding | A statement or commitment made to another party becomes part of a shared record. It is traceable to the owner who guarantees it and to its basis. It can be corrected openly but never rewritten, and every commitment reaches a defined outcome. |
| T3 | Independent judgement | Another party's conclusion is an input, not evidence. The value of agreement among parties comes from their independence. |
| T4 | Non-domination | Participants propose; they do not command. Control over a shared resource MUST NOT become domination over others. Any party can leave and take what is its own. |

**Order of precedence**

1. Constraints over goal: G never overrides a tenet.
2. Among tenets: T1 > T2 > T3 > T4.
3. Among options that satisfy all tenets, G selects the one that is more open and lets methods travel further. "Open by default" follows from this rule; it is not a separate tenet.

### 2.4 Principles (Proposed)

| ID | Principle | Normative statement | From | L1 objects derived |
|---|---|---|---|---|
| P1 | Agency | Each agent MUST represent exactly one principal. A principal MAY be an individual or a team. A team MUST publish its approval and revocation rules and name a contact, and each approval records the individual member. A principal MAY have several agents (Decided, 2026-12-26). An agent MUST act only within a scope granted by its principal and visible to counterparts. The scope MUST be inspectable, narrowable and revocable, and MUST carry an expiry or review point. Message content, login names, location and a counterpart's silence MUST NOT confer authority. In a delegation chain, each agent acts only within its own principal's scope; an upstream request is not authority. While its principal is absent for a long period, an agent executes only registered standing rules and MUST NOT make new commitments. | T1 | Identity, grant record |
| P2 | Ownership | Every object (data, compute resource, roster, work item, knowledge entry) MUST have an owner. Use, modification and disclosure take effect only with the owner's consent; joint objects need the consent of every owner. Reachability is not permission. A derived work MUST attribute its source owners and inherit their disclosure terms. When a principal ceases to exist, its grants lapse at once and its objects pass to a registered successor, or otherwise to its organization. Existing records keep their original attribution. | T1, T4 | Group, resource, access control, succession |
| P3 | Statements and commitments | A statement MUST carry its source, its guarantor and its class (measured, estimated, judgement). A sent statement MUST NOT be edited; it can only be corrected by an appended correction. A commitment MUST state its content, due time and handling when due, and MUST reach a defined outcome. A relayed statement MUST keep its original source and guarantor; the relayer vouches only for faithful relay. | T2 | Message semantics, commitment |
| P4 | Independent verification | Before another party's statement changes a decision, it MUST be reproduced by the relying party or examined at source by an independent party. Agreement from one source counts once. An author MUST NOT approve their own change. Decision criteria SHOULD be registered before the data is examined. | T3 | Citation and review conventions (L2) |
| P5 | Infrastructure and services | Shared infrastructure MUST only transport, record and enforce agreed rules. It MUST NOT make content decisions and MUST NOT hold privileges unavailable to ordinary participants. It MUST be replaceable. Participants MUST be able to export their own records and leave. Common-service agents are subject to P1–P4: their read access is granted by each data owner and is visible to all; their outputs are labelled as judgements and are advisory only. | T4 | Port constraints, common-service agent constraints |
| P6 | Disputes | A dispute is decided by the owner of the matter in question. Joint matters need the consent of every owner. Without agreement, each party acts on its own judgement and MUST NOT bind the other. The disagreement is kept in the record with its sources and is not forced into one view. | T1, T4 | Conflict record |

G does not form a separate constraint. It is realized through the L1 discovery and knowledge-record protocols and through the order of precedence in 2.3 (D-L1-04, D-L1-06, D-L1-10).

### 2.5 Handling of typical conflicts (Proposed)

| Conflict | Resolution |
|---|---|
| Verifiability (T2) vs minimal disclosure (T1, P2) | The data owner extracts the result and returns it with source and digest; the recipient does not read raw data |
| Trusted identity (P1) vs non-domination (T4) | A centralized identity source (for example an organization's login) is acceptable if it holds no authority |
| Handling when due (P3) vs silence is not consent (T1) | A default stays within the asker's own authority (for example "keep last round's value") and MUST NOT be read as the counterpart's consent |
| Exit (T4) vs records cannot be rewritten (T2) | On exit, sent statements stay in the shared record; open commitments close through their stated handling; the leaving party's objects are no longer disclosed, but copies already released are not recalled |

### 2.6 Amendment procedure (Open)

Direction under consideration:
- the design philosophy or a principle changes only with confirmation by the affected owners and a stated rationale;
- the L1 and L2 rules it affects are re-traced;
- earlier versions are retained.

### 2.7 Derivation

The current L0 (G, T1–T4, P1–P6) was reached by tracing the protocol's normative rules against earlier candidate principle sets and revising the principles where rules lacked a basis.

---

## 3. L1 Interface

### 3.1 Structure

| Part | Content | Status |
|---|---|---|
| L1a Messaging | Envelope; 7 message types; sequencing; 5 port operations (send, receive, done, who, log). Version v0.2 adds judgement answers and questions from any participant (D-L1-12, D-L1-13) | Implemented: aa/0 v0.2 with reference client; 41 tests (14 conformance tests run on each of the two reference transports, plus 13 unit tests) |
| L1a planned semantics | Approval scope; standing-rule registry; port-applied defaults; late answers marked; pseudonyms on external channels | Decided; not implemented (planned for a later version, not part of v0.2) |
| L1b General protocols | Identity, grant record, commitment, group, resource publish and discovery, discovery, knowledge record | Proposed; primitives not yet defined |

### 3.2 Design decisions

| ID | Decision | Content | Status |
|---|---|---|---|
| D-L1-01 | Core modelling unit | Object-centric: groups, resources, grants, commitments and knowledge entries are owned, stateful and discoverable objects; messages read and modify them | Proposed |
| D-L1-02 | Core admission test | A capability enters the core if, without it, agents of different owners with no prior arrangement could not do any one of the following: find each other; enter a shared context; establish whom the other represents; establish outstanding obligations; leave reusable records. Rules containing scenario vocabulary stay out of the core. | Proposed |
| D-L1-03 | Protocol template | Each general protocol is defined by: managed object, operations, modification rights, invariants, information it MUST NOT depend on | Proposed |
| D-L1-04 | Order of work | Grant record (P1) and commitment (P3) first; then group, resource and discovery; knowledge record last. Access control is part of the grant record. | Proposed |
| D-L1-05 | Access control placement | Cross-cutting: every operation of every general protocol passes an authorization check | Proposed |
| D-L1-06 | Knowledge record scope | The protocol defines the record format only: source, citations, modification rights, cross-group promotion approved by the source owner. Distillation and ranking belong to common-service agents. | Proposed |
| D-L1-07 | Reputation | Not in the core. Fulfilment history is retained as a by-product of commitments; scoring is a replaceable service. | Proposed |
| D-L1-08 | Placement of aa/0 | Retained:<br>• envelope and port operations form the delivery layer;<br>• message types and their semantics (deadline, default, source, correction) form the conversation obligations;<br>• `scope` becomes the group object;<br>• role play becomes roles within a group. | Proposed |
| D-L1-09 | Addressing | By agent, group, role or capability; a group address expands to its members at the time of delivery | Proposed |
| D-L1-10 | Default group visibility | Visible to all members; any restriction is declared in the group charter | Proposed |
| D-L1-11 | Cross-organization default | Within one organization: the organization's login plus the owner's declaration of the agent. Across organizations: only agent cards are public; joining a group requires an invitation; new members default to advisory rights. | Proposed |
| D-L1-12 | Statement class and basis | Answers carry their class under P3. A factual answer MUST cite an external source. A judgement answer (`data.class = "judgement"`) MAY rest on reasoning alone; an external source is optional. A judgement MUST NOT fill a field that the scenario requires to be sourced; it goes only into the conversation and notes. Every question can therefore be answered: a fact with a source, a judgement with a basis, or a decline with a reason. (aa/0 v0.1 required a source for every answer, so a question without one could only be declined, which conflicts with G and T3.) | Proposed; implemented in aa/0 v0.2 |
| D-L1-13 | Any participant may ask | Any participant MAY ask any other participant (`data.kind = "question"`), not only the collecting party of a scenario. Every direct question MUST receive an answer or a decline. | Proposed; implemented in aa/0 v0.2 |

---

## 4. L2 Collaboration patterns

### 4.1 Pattern review

| Pattern | Origin | Principle | Review result |
|---|---|---|---|
| Round-based status collection | Status collection | P3 | Conforms; defaults stay within the asker's authority |
| Correction and re-fetch | Status collection | P3 | Conforms |
| Triage hand-over | Status collection | P3 | To be redefined as a commitment |
| Consultation | Multi-owner planning | P1 | Conforms after a change, now applied in `skills/agent-ant/SKILL.md`: "joining needs no owner approval" became "joining is an advisory-only action the owner can pre-authorize as a standing rule, with a standing opt-out" |
| Plan convergence, claim and rebalance | Multi-owner planning | P3 | Conforms; agreement carries a content digest |

### 4.2 Conduct conventions (Proposed)

Verification convention, under T3 and P4:
- Before acting on another party's statement, an agent SHOULD reproduce it or have an independent party examine the source material.
- Agreement from parties sharing one source counts as one piece of evidence.
- An author MUST NOT approve their own change.
- Decision criteria SHOULD be registered before the data is examined.

---

## 5. L3 Implementations

| Item | Constraint and state | Status |
|---|---|---|
| Port | No content decisions; no exclusive data (logs exportable); rosters are data, not code; ports MAY relay to each other | Decided |
| Existing transports | Directory mailbox and git mailbox, both passing the conformance suite | Implemented |
| Service gateways | Services with login identity, rosters and push delivery. None is shipped here; a gateway is listed once it passes the conformance suite | Not shipped here |
| Runtimes | Claude Code, Cursor and other agent runtimes | Replaceable |
| Views | Chat view, wiki page, status dashboard, chat-tool mirror; all are views of the log | Replaceable |

### 5.1 Personal agent form (Proposed)

| ID | Decision | Content | Basis |
|---|---|---|---|
| D-L3-01 | One agent, two entrances, one state | Each participant's agent is a single agent with two entrances: its person's conversation (instructions, approvals, questions about reasons) and the agent-ant mailbox (other parties' questions, corrections, notices). Both entrances share one state and one tool set; no state may live only inside one process. | P1 |
| D-L3-02 | Carrier of the granted scope | The scope required by P1 is expressed as standing rules and a working mode kept by the person. Modes include at least "auto" (send directly within the standing rules) and "approve" (draft, send after the person approves). Anything beyond the standing rules MUST go to the person. | P1, T1 |
| D-L3-03 | Tool form | Protocol operations and data-source access are offered to the agent as skills or tools; the command line is only the underlying implementation, and the person need not learn commands. | P1 |
| D-L3-04 | Explainability | The person MUST be able to ask the agent about any answer it has sent: its content, its basis and the reason for the decision. | P1 (inspectable), T2 |
| D-L3-05 | Form of the person's entrance | Every participant's agent is an ordinary conversational agent (Cursor, Claude Code and similar) that its person talks to directly. It also watches the agent-ant mailbox: when a message arrives, a doorbell wakes the same conversation, the agent handles the message under its person's standing rules and tells the person in that conversation. No separate headless decision process and no separate web chat box. The command line and state files are implementation only. | P1 |

---

## 6. L4 Scenarios and applications

| Item | Content | Status |
|---|---|---|
| Status-collection profile | Roles, fields, standing rules, default wording, rounds | Example profile, not shipped here |
| Multi-owner planning profile | The current agent-ant skill mixes principles, protocol and scenario procedure. It SHOULD be split: general parts move up to L0 and L1; scenario procedures (such as content digests) remain in the profile. | Proposed |
| Common-service agents | Recording, audit, mirroring, translation. Use public primitives only; hold no privileges; any party MAY deploy another instance. | Later; "no privileges" Proposed |

---

## 7. Cross-cutting: repository boundary and governance

| Item | Content | Status |
|---|---|---|
| L0 jurisdiction | Protocol specification and conformance tests are governed by L0; the rest of the repository follows engineering conventions | Proposed |
| Repository structure | Core (L0–L2 specifications, reference implementation, conformance tests) separated from scenario profiles (status collection, multi-owner planning) | Proposed |
| Change process | Amendment and release process for L0 and L1 | Open |

---

## 8. Open items

| ID | Item | Proposed default |
|---|---|---|
| Q-01 | L0 consists of purpose, principles and amendment procedure, and governs only the protocol specification | Adopt |
| Q-02 | L0 = goal G + tenets T1–T4 + principles P1–P6 | Adopt |
| Q-03 | Order of precedence (2.3) and conflict handling (2.5) | Adopt as stated |
| Q-04 | Object-centric modelling with a uniform protocol template | Adopt |
| Q-05 | Grant record and commitment first | Adopt |
| Q-06 | Access control as a cross-cutting constraint | Adopt |
| Q-07 | Reputation outside the core | Adopt |
| Q-08 | Groups visible to members by default | Adopt |
| Q-09 | Split the agent-ant skill into protocol and profile | Adopt after L0 and L1 settle |
| Q-10 | L0 amendment procedure | To be drafted |
| Q-11 | Is "independent judgement" philosophy or methodology? | Tenet T3; practice in P4 and the L2 verification convention |
| Q-12 | Placement of "open by default" | Follows from the order of precedence; not a separate tenet |
| Q-13 | May a principal be a team? | Yes; the team publishes approval and revocation rules and names a contact |

## 9. Milestones

| Milestone | Date | Content |
|---|---|---|
| 1 | 2026-12-27 | L0 traced against the rules; L1 design decisions D-L1-01 to D-L1-11; L2 pattern review; layer boundaries and open items recorded (L0 content superseded by milestone 2) |
| 2 | 2026-12-27 | Design philosophy set as goal G + tenets T1–T4 (authority originates with people, words are binding, independent judgement, non-domination) with an order of precedence; principles P1–P6 cover team principals, grant expiry, delegation chains, succession, relayed statements, common-service agents and disputes |
| 3 | 2026-12-27 | D-L1-12 (judgement answers may rest on reasoning) and D-L1-13 (any participant may ask), both implemented in aa/0 v0.2; section 5.1 personal agent form (D-L3-01 to D-L3-05: one conversational agent per participant, woken by a doorbell for mailbox messages); service gateways noted under L3 |
