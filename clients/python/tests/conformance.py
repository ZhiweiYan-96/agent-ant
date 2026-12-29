"""Conformance tests for any aa/0 (v0.2) transport. A transport implementation passes if a TestCase that
mixes in Conformance and implements make(identity) passes. make(identity) returns a transport that
speaks for `identity` and shares one backing store with every other transport made in the same test
(two people on two machines, one gateway)."""
from datetime import timedelta

from aa import Agent, EnvelopeError, new
from aa.envelope import iso, now

EV = [{"label": "ticket", "url": "https://tracker.example.invalid/DEMO-1"}]   # an issue tracker


class Conformance:
    def make(self, identity):
        raise NotImplementedError

    def agents(self):
        a = Agent("coordinator-agent", self.make("Alice"), "demo")
        b = Agent("reporter-agent", self.make("Bob"), "demo")
        return a, b

    def test_ask_answer_done(self):
        a, b = self.agents()
        ask = a.ask("reporter-agent", "When is milestone 3?", now() + timedelta(hours=1), "keep last week's date", round="r1")
        got = b.inbox()
        self.assertEqual([m["id"] for m in got], [ask["id"]])
        self.assertEqual(got[0]["owner"], "Alice")          # stamped by the port, not the sender
        self.assertIn("received_at", got[0])
        ans = b.answer(ask["id"], "coordinator-agent", "milestone 3 is on Jan 20.", EV, "owner", round="r1")
        self.assertTrue(b.done(ask["id"]))
        self.assertEqual(b.inbox(), [])
        got = a.inbox()
        self.assertEqual([(m["type"], m["re"], m["owner"]) for m in got], [("answer", ask["id"], "Bob")])
        self.assertEqual([e["id"] for e in a.log()], [ask["id"], ans["id"]])

    def test_sender_rules_enforced(self):
        a, _ = self.agents()
        with self.assertRaises(EnvelopeError):   # a fact without a source
            a.t.send(new("answer", "coordinator-agent", ["reporter-agent"], "demo", "x", re="1", confirmed_by="owner"))
        with self.assertRaises(EnvelopeError):   # nobody confirmed it
            a.t.send(new("status", "coordinator-agent", ["reporter-agent"], "demo", "x", evidence=EV))
        with self.assertRaises(EnvelopeError):   # ask without default
            a.t.send(new("ask", "coordinator-agent", ["reporter-agent"], "demo", "x", deadline=iso(now() + timedelta(hours=1))))
        with self.assertRaises(EnvelopeError):   # deadline already passed
            a.ask("reporter-agent", "x", now() - timedelta(minutes=1), "d")
        env = new("info", "coordinator-agent", ["reporter-agent"], "demo", "x")
        env["owner"] = "Mallory"                 # a sender cannot claim an owner
        with self.assertRaises(EnvelopeError):
            a.t.send(env)

    def test_never_wakes_on_own_message(self):
        a, b = self.agents()
        a.info(["reporter-agent", "planner-agent"], "round r1 starts")
        self.assertEqual(a.inbox(), [])
        self.assertEqual(len(b.inbox()), 1)

    def test_deadline_then_default(self):
        a, b = self.agents()
        ask = a.ask("reporter-agent", "Build status?", now() + timedelta(minutes=5), "keep last week's status")
        self.assertEqual(a.overdue(), [])
        later = now() + timedelta(hours=1)
        self.assertEqual([e["id"] for e in a.overdue(at=later)], [ask["id"]])
        sent = a.apply_defaults(at=later)
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0]["re"], ask["id"])
        self.assertTrue(sent[0]["data"]["default_applied"])
        self.assertEqual(a.overdue(at=later), [])          # applied once only
        self.assertEqual([m["type"] for m in b.inbox()], ["ask", "info"])

    def test_answer_settles_ask(self):
        a, b = self.agents()
        ask = a.ask("reporter-agent", "Test status?", now() + timedelta(minutes=5), "keep last week's status")
        b.answer(ask["id"], "coordinator-agent", "Green.", EV, "standing:system-facts")
        self.assertEqual(a.overdue(at=now() + timedelta(hours=1)), [])

    def test_correction(self):
        a, b = self.agents()
        st = b.status("coordinator-agent", "DEMO-1 triaged.", EV, "standing:tracker-labels", data={"issue": "DEMO-1"})
        with self.assertRaises(EnvelopeError):   # a correction must point at what it corrects
            a.t.send(new("correction", "coordinator-agent", ["reporter-agent"], "demo", "x", evidence=EV, confirmed_by="owner"))
        c = a.correct(st["id"], "reporter-agent", "DEMO-1 is fix merged, per the PR.", EV)
        types = [e["type"] for e in a.log()]
        self.assertEqual(types, ["status", "correction"])  # the original stays; the correction is appended
        self.assertEqual(c["re"], st["id"])

    def test_scopes_are_separate(self):
        a, _ = self.agents()
        other = Agent("coordinator-agent", a.t, "other-project")
        a.info("reporter-agent", "in demo")
        other.info("reporter-agent", "in other-project")
        self.assertEqual([e["body"] for e in a.log()], ["in demo"])
        self.assertEqual([e["body"] for e in other.log()], ["in other-project"])

    def test_who(self):
        a, b = self.agents()
        ask = a.ask("reporter-agent", "ping?", now() + timedelta(hours=1), "none")
        b.ack(ask["id"], "coordinator-agent")
        seen = a.who()
        self.assertIn("coordinator-agent", seen)
        self.assertIsNotNone(seen["coordinator-agent"])
        self.assertIsNotNone(seen["reporter-agent"])

    def test_decline_makes_ask_due_now(self):
        a, b = self.agents()
        ask = a.ask("reporter-agent", "Build status?", now() + timedelta(hours=1), "keep last round's value", round="r2")
        self.assertEqual(a.overdue(), [])                    # deadline still an hour away
        dec = b.decline(ask["id"], "coordinator-agent", "No source for the build status here.", reason="no_source", round="r2")
        self.assertEqual((dec["type"], dec["re"], dec["data"]["reason"]), ("decline", ask["id"], "no_source"))
        self.assertNotIn("evidence", dec)
        self.assertEqual([e["id"] for e in a.overdue()], [ask["id"]])   # due now, before the deadline
        sent = a.apply_defaults()
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0]["type"], "info")
        self.assertEqual(sent[0]["re"], ask["id"])
        self.assertTrue(sent[0]["data"]["default_applied"])
        self.assertEqual(sent[0]["data"]["default"], "keep last round's value")
        self.assertEqual(sent[0]["data"]["declined_by"], ["reporter-agent"])
        self.assertEqual(sent[0]["round"], "r2")
        self.assertEqual(a.overdue(), [])                    # applied once only
        self.assertEqual([m["type"] for m in a.inbox()], ["decline"])
        self.assertEqual([m["type"] for m in b.inbox()], ["ask", "info"])

    def test_decline_needs_re(self):
        a, b = self.agents()
        with self.assertRaises(EnvelopeError):   # a decline must point at the ask it declines
            b.t.send(new("decline", "reporter-agent", ["coordinator-agent"], "demo", "No source.", data={"reason": "no_source"}))
        with self.assertRaises(EnvelopeError):
            b.decline(None, "coordinator-agent", "No source.")
        self.assertEqual(a.log(), [])

    def test_decline_by_non_recipient_does_not_count(self):
        a, b = self.agents()
        ask = a.ask("planner-agent", "Owner of DEMO-2?", now() + timedelta(hours=1), "keep last round's value")
        b.decline(ask["id"], "coordinator-agent", "Not mine.", reason="not_mine")
        self.assertEqual(a.overdue(), [])

    def test_answer_by_non_recipient_does_not_settle(self):
        a, b = self.agents()
        ask = a.ask("planner-agent", "Owner of DEMO-2?", now() + timedelta(hours=1), "keep last round's value", round="r2")
        b.answer(ask["id"], "coordinator-agent", "Carol owns it.", EV, "owner", round="r2")   # reporter-agent was not asked
        self.assertEqual([e["type"] for e in a.log()], ["ask", "answer"])   # kept in the log
        self.assertEqual(a.overdue(), [])                                    # deadline an hour away, no decline
        later = now() + timedelta(hours=2)
        self.assertEqual([e["id"] for e in a.overdue(at=later)], [ask["id"]])   # the answer settled nothing
        sent = a.apply_defaults(at=later)
        self.assertEqual([(m["type"], m["re"], m["to"]) for m in sent], [("info", ask["id"], ["planner-agent"])])
        self.assertTrue(sent[0]["data"]["default_applied"])
        self.assertEqual(sent[0]["data"]["default"], "keep last round's value")
        self.assertNotIn("declined_by", sent[0]["data"])
        self.assertEqual(a.overdue(at=later), [])                            # applied once only

    def test_judgement_answer_settles_question(self):
        """v0.2: any agent may ask any agent (here reporter-agent asks coordinator-agent); a judgement answer
        (data.class judgement + data.basis, no evidence) is a real answer and settles the ask."""
        a, b = self.agents()
        q = b.question("coordinator-agent", "What is 1+1?", now() + timedelta(hours=1), "no answer", round="r1")
        self.assertEqual(q["data"], {"kind": "question"})
        got = a.inbox()
        self.assertEqual([(m["type"], m["data"]["kind"], m["owner"]) for m in got], [("ask", "question", "Bob")])
        ans = a.judgement(q["id"], "reporter-agent", "2.", "reasoning", "standing:arithmetic", round="r1")
        self.assertEqual((ans["type"], ans["data"]["class"], ans["data"]["basis"]), ("answer", "judgement", "reasoning"))
        self.assertNotIn("evidence", ans)
        self.assertEqual(b.overdue(at=now() + timedelta(hours=2)), [])      # settled by the judgement
        self.assertEqual([(m["type"], m["re"]) for m in b.inbox()], [("answer", q["id"])])

    def test_judgement_rules_enforced_by_port(self):
        a, b = self.agents()
        q = b.question("coordinator-agent", "Is the plan realistic?", now() + timedelta(hours=1), "no answer")
        with self.assertRaises(EnvelopeError):   # a judgement without a basis
            a.t.send(new("answer", "coordinator-agent", ["reporter-agent"], "demo", "Yes.", re=q["id"],
                         data={"class": "judgement"}, confirmed_by="owner"))
        with self.assertRaises(EnvelopeError):   # a judgement still needs confirmed_by
            a.t.send(new("answer", "coordinator-agent", ["reporter-agent"], "demo", "Yes.", re=q["id"],
                         data={"class": "judgement", "basis": "reasoning"}))
        with self.assertRaises(EnvelopeError):   # an unknown class is a fact: needs a source
            a.t.send(new("answer", "coordinator-agent", ["reporter-agent"], "demo", "Yes.", re=q["id"],
                         data={"class": "hunch", "basis": "reasoning"}, confirmed_by="owner"))
        ans = a.judgement(q["id"], "reporter-agent", "Yes, if milestone 3 holds.", "reasoning over the tracker", "owner", evidence=EV)
        self.assertEqual(ans["evidence"], EV)                               # optional evidence is kept
        self.assertEqual([e["type"] for e in a.log()], ["ask", "answer"])
