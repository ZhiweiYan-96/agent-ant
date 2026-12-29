"""Run from clients/python: python -m unittest discover -s tests -t . -v"""
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import warnings
from datetime import timedelta
from pathlib import Path

from aa import FileTransport, GitTransport, new, validate
from aa.envelope import iso, now
from tests.conformance import EV, Conformance

HERE = Path(__file__).resolve().parent.parent


def _make_writable(func, path, _exc):
    """rmtree error hook: git (and Windows) leave read-only files; clear the read-only bit on the
    path and its folder, then retry. Same signature for onerror (3.8-3.11) and onexc (3.12+)."""
    for p in (os.path.dirname(path), path):
        try:
            os.chmod(p, os.stat(p).st_mode | stat.S_IWRITE)
        except OSError:
            pass
    func(path)


def rmtree(path):
    """Remove a temp dir even when git made its objects read-only (Windows refuses to delete those)."""
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_make_writable)
    else:
        shutil.rmtree(path, onerror=_make_writable)


class TestEnvelope(unittest.TestCase):
    def test_valid_ask(self):
        env = new("ask", "a", ["b"], "s", "q?", deadline=iso(now() + timedelta(hours=1)), default="d")
        self.assertEqual(validate(env), [])

    def test_rules(self):
        base = new("info", "a", ["b"], "s", "hi")
        self.assertEqual(validate(base), [])
        self.assertTrue(validate(dict(base, colour="red")))            # unknown field
        self.assertEqual(validate(dict(base, **{"x-demo-role": "reviewer"})), [])  # x- extensions are fine
        self.assertTrue(validate(dict(base, time="2026-12-26T10:00:00")))  # no zone
        self.assertTrue(validate(dict(base, to=["a"])))                 # to itself
        self.assertTrue(validate(dict(base, type="shout")))
        dec = new("decline", "a", ["b"], "s", "no source", re="1", data={"reason": "no_source"})
        self.assertEqual(validate(dec), [])                              # no evidence, no confirmed_by needed
        self.assertTrue(validate(dict(dec, re=None)))                    # needs re
        self.assertTrue(validate({k: v for k, v in dec.items() if k != "re"}))
        self.assertTrue(validate(dict(dec, data={"reason": ""})))        # reason, if given, is text
        ans = new("answer", "a", ["b"], "s", "x", re="1", evidence=EV, confirmed_by="standing:")
        self.assertTrue(validate(ans))                                   # empty standing rule name
        self.assertEqual(validate(dict(ans, confirmed_by="standing:tracker-labels")), [])
        self.assertTrue(validate(dict(ans, evidence=[{"label": "x", "url": "ftp://x"}])))

    def test_judgement_answer(self):
        """v0.2: data.class judgement needs data.basis; evidence becomes optional but is checked if given."""
        j = new("answer", "a", ["b"], "s", "2.", re="1", data={"class": "judgement", "basis": "reasoning"},
                confirmed_by="owner")
        self.assertEqual(validate(j), [])                                # no evidence needed
        self.assertEqual(validate(dict(j, evidence=EV)), [])             # evidence allowed
        self.assertEqual(validate(dict(j, evidence=[])), [])             # an empty list is no evidence
        self.assertTrue(validate(dict(j, evidence=[{"label": "x", "url": "ftp://x"}])))   # given: still checked
        self.assertTrue(validate(dict(j, evidence="https://x")))         # given: must be a list
        for bad in ({"class": "judgement"}, {"class": "judgement", "basis": ""},
                    {"class": "judgement", "basis": "  "}, {"class": "judgement", "basis": 7}):
            errs = validate(dict(j, data=bad))
            self.assertTrue(any("basis" in e for e in errs), bad)         # basis missing or not text
        self.assertTrue(any("confirmed_by" in e for e in validate({k: v for k, v in j.items() if k != "confirmed_by"})))
        self.assertEqual(validate(dict(j, data={"class": "judgement", "basis": "reasoning", "text": "2"})), [])

    def test_fact_answer_still_needs_evidence(self):
        for data in (None, {"class": "fact"}, {"class": "hunch", "basis": "reasoning"}, {"class": "Judgement", "basis": "r"},
                     {"basis": "reasoning"}):
            ans = new("answer", "a", ["b"], "s", "x", re="1", data=data, confirmed_by="owner")
            self.assertTrue(any("evidence" in e for e in validate(ans)), data)   # fact or unknown class: source needed
            self.assertEqual(validate(dict(ans, evidence=EV)), [], data)
        st = new("status", "a", ["b"], "s", "x", data={"class": "judgement", "basis": "reasoning"}, confirmed_by="owner")
        self.assertTrue(any("evidence" in e for e in validate(st)))      # judgement is an answer class only
        q = new("ask", "a", ["b"], "s", "1+1?", deadline=iso(now() + timedelta(hours=1)), default="d",
                data={"kind": "question"})
        self.assertEqual(validate(q), [])                                # a free question is a plain ask


class TestFileTransport(Conformance, unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="aa_test_")

    def tearDown(self):
        rmtree(self.dir)

    def make(self, identity):
        return FileTransport(self.dir, identity)


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True)


class TestGitTransport(Conformance, unittest.TestCase):
    """Two clones of one bare repository stand in for two machines and a GitHub branch."""
    BRANCH = "aa-test"

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="aa_git_"))
        _git(self.dir, "init", "-q", "--bare", "remote.git")
        seed = self.dir / "seed"
        _git(self.dir, "clone", "-q", str(self.dir / "remote.git"), "seed")
        _git(seed, "checkout", "-q", "-b", self.BRANCH)
        (seed / "README.md").write_text("aa test mailbox\n")
        _git(seed, "add", "README.md")
        _git(seed, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "seed")
        _git(seed, "push", "-q", "origin", self.BRANCH)
        self.clones = {}

    def tearDown(self):
        rmtree(self.dir)

    def make(self, identity):
        if identity not in self.clones:
            path = self.dir / f"clone_{identity}"
            _git(self.dir, "clone", "-q", "-b", self.BRANCH, str(self.dir / "remote.git"), path.name)
            _git(path, "config", "user.name", identity)
            _git(path, "config", "user.email", f"{identity}@example.invalid")
            self.clones[identity] = path
        return GitTransport(self.clones[identity], identity, self.BRANCH)


class TestRmtree(unittest.TestCase):
    """tearDown must remove a tree with read-only files and folders (git objects on Windows)."""

    def _tree(self):
        d = Path(tempfile.mkdtemp(prefix="aa_ro_"))
        objs = d / "objects" / "ab"
        objs.mkdir(parents=True)
        f = objs / "cdef"
        f.write_text("blob")
        os.chmod(f, stat.S_IREAD)
        os.chmod(objs, stat.S_IREAD | stat.S_IEXEC)  # read-only folder: unlink fails on POSIX too
        return d

    def test_rmtree_read_only(self):
        d = self._tree()
        rmtree(d)
        self.assertFalse(d.exists())

    def test_both_hook_forms(self):
        forms = ["onerror"] + (["onexc"] if sys.version_info >= (3, 12) else [])
        for kw in forms:
            d = self._tree()
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", DeprecationWarning)  # onerror is deprecated in 3.12+
                shutil.rmtree(d, **{kw: _make_writable})
            self.assertFalse(d.exists(), kw)


class TestCli(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="aa_cli_")

    def tearDown(self):
        rmtree(self.dir)

    def run_aa(self, me, owner, *args):
        env = dict(os.environ, PYTHONPATH=str(HERE), AA_ROOT=self.dir, AA_SCOPE="demo")
        for key in ("AA_ME", "AA_OWNER", "AA_GIT", "AA_BRANCH"):
            env.pop(key, None)
        if me is not None:
            env["AA_ME"] = me
        if owner is not None:
            env["AA_OWNER"] = owner
        r = subprocess.run([sys.executable, "-m", "aa", *args], cwd=str(HERE), env=env, capture_output=True, text=True)
        return r.returncode, [json.loads(l) for l in r.stdout.splitlines()], r.stderr  # every stdout line is JSON

    def aa(self, me, owner, *args):
        rc, out, _ = self.run_aa(me, owner, *args)
        return rc, out

    def test_round_trip(self):
        rc, out = self.aa("coordinator-agent", "Alice", "send", "--type", "ask", "--to", "reporter-agent", "--body", "milestone 3?",
                          "--deadline", iso(now() + timedelta(hours=1)), "--default", "keep")
        self.assertEqual(rc, 0)
        ask_id = out[0]["id"]
        rc, out = self.aa("reporter-agent", "Bob", "inbox")
        self.assertEqual([m["id"] for m in out], [ask_id])
        rc, out = self.aa("reporter-agent", "Bob", "send", "--type", "answer", "--to", "coordinator-agent", "--re", ask_id,
                          "--body", "Jan 20", "--evidence", "tracker=https://example.invalid/t", "--confirmed-by", "owner")
        self.assertEqual(rc, 0)
        rc, out = self.aa("reporter-agent", "Bob", "send", "--type", "answer", "--to", "coordinator-agent", "--re", ask_id,
                          "--body", "no source")
        self.assertEqual(rc, 1)
        self.assertIn("evidence", out[0]["error"])
        rc, out = self.aa("coordinator-agent", "Alice", "log")
        self.assertEqual([e["type"] for e in out], ["ask", "answer"])

    def test_decline_then_default(self):
        rc, out = self.aa("coordinator-agent", "Alice", "send", "--type", "ask", "--to", "reporter-agent", "--body", "milestone 3?",
                          "--deadline", iso(now() + timedelta(hours=1)), "--default", "keep last round's value")
        ask_id = out[0]["id"]
        rc, out = self.aa("reporter-agent", "Bob", "send", "--type", "decline", "--to", "coordinator-agent", "--body", "no source")
        self.assertEqual(rc, 1)
        self.assertIn("decline needs re", out[0]["error"])
        rc, out = self.aa("reporter-agent", "Bob", "send", "--type", "decline", "--to", "coordinator-agent", "--re", ask_id,
                          "--body", "No source for milestone 3 here.", "--reason", "no_source")
        self.assertEqual(rc, 0)
        self.assertEqual(out[0]["data"], {"reason": "no_source"})
        rc, out = self.aa("coordinator-agent", "Alice", "overdue")
        self.assertEqual([e["id"] for e in out], [ask_id])
        rc, out = self.aa("coordinator-agent", "Alice", "overdue", "--apply")
        self.assertEqual([(e["type"], e["re"], e["data"]["default_applied"]) for e in out], [("info", ask_id, True)])
        rc, out = self.aa("reporter-agent", "Bob", "send", "--type", "info", "--to", "coordinator-agent", "--body", "x",
                          "--reason", "no_source")
        self.assertEqual(rc, 1)                                          # --reason is for decline only

    def test_free_question_and_judgement(self):
        """v0.2 CLI: --kind question on an ask, --basis on an answer (a judgement; no evidence needed)."""
        rc, out = self.aa("reporter-agent", "Bob", "send", "--type", "ask", "--to", "coordinator-agent", "--body", "What is 1+1?",
                          "--deadline", iso(now() + timedelta(hours=1)), "--default", "no answer", "--kind", "question")
        self.assertEqual(rc, 0, out)
        q = out[0]
        self.assertEqual(q["data"], {"kind": "question"})
        rc, out = self.aa("coordinator-agent", "Alice", "send", "--type", "answer", "--to", "reporter-agent", "--re", q["id"],
                          "--body", "2.", "--basis", "reasoning", "--confirmed-by", "owner")
        self.assertEqual(rc, 0, out)
        self.assertEqual(out[0]["data"], {"class": "judgement", "basis": "reasoning"})
        self.assertNotIn("evidence", out[0])
        rc, out = self.aa("reporter-agent", "Bob", "overdue")
        self.assertEqual(out, [])                                        # the judgement settled the question
        rc, out = self.aa("coordinator-agent", "Alice", "send", "--type", "answer", "--to", "reporter-agent", "--re", q["id"],
                          "--body", "2.", "--basis", "", "--confirmed-by", "owner")
        self.assertEqual(rc, 1)
        self.assertIn("basis", out[0]["error"])
        rc, out = self.aa("coordinator-agent", "Alice", "send", "--type", "info", "--to", "reporter-agent", "--body", "x",
                          "--basis", "reasoning")
        self.assertEqual((rc, out[0]["error"]), (1, "--basis belongs to --type answer"))
        rc, out = self.aa("coordinator-agent", "Alice", "send", "--type", "info", "--to", "reporter-agent", "--body", "x",
                          "--kind", "question")
        self.assertEqual((rc, out[0]["error"]), (1, "--kind belongs to --type ask"))

    def test_read_without_speaking(self):
        self.aa("coordinator-agent", "Alice", "send", "--type", "info", "--to", "reporter-agent", "--body", "round r1 starts")
        rc, out, err = self.run_aa(None, None, "log")
        self.assertEqual(rc, 0, err)
        self.assertEqual([e["body"] for e in out], ["round r1 starts"])
        rc, out, err = self.run_aa(None, None, "who")
        self.assertEqual(rc, 0, err)
        self.assertEqual(sorted(out[0]), ["coordinator-agent", "reporter-agent"])
        for cmd in (["send", "--type", "info", "--to", "x", "--body", "y"], ["inbox"], ["done", "1"], ["overdue"]):
            rc, out, err = self.run_aa("reporter-agent", None, *cmd)
            self.assertEqual(rc, 2, cmd)                                 # speaking needs an owner
            self.assertIn("--owner", err)
        rc, out, err = self.run_aa(None, "Bob", "inbox")
        self.assertEqual(rc, 2)
        self.assertIn("--me", err)

    def test_inbox_wait_timeout_stdout_clean(self):
        rc, out, err = self.run_aa("reporter-agent", "Bob", "inbox", "--wait", "0.3", "--interval", "0.1")
        self.assertEqual(rc, 0)
        self.assertEqual(out, [])                                        # nothing on stdout
        self.assertEqual([json.loads(l) for l in err.splitlines() if l.strip()], [{"inbox": 0}])
        self.aa("coordinator-agent", "Alice", "send", "--type", "info", "--to", "reporter-agent", "--body", "hi")
        rc, out, err = self.run_aa("reporter-agent", "Bob", "inbox", "--wait", "0.3", "--interval", "0.1")
        self.assertEqual([m["body"] for m in out], ["hi"])
        self.assertNotIn('"inbox"', err)

    def test_non_ascii_through_cp1252_pipe(self):
        """Windows pipes use the locale code page; cp1252 cannot hold most non-ASCII text."""
        body = "Zo\u00eb: \u03bf\u03c1\u03cc\u03c3\u03b7\u03bc\u03bf 3 \u2192 Jan 20"   # e-umlaut, Greek, arrow
        env = dict(os.environ, PYTHONPATH=str(HERE), AA_ROOT=self.dir, AA_SCOPE="demo", AA_OWNER="Alice",
                   AA_ME="coordinator-agent", PYTHONIOENCODING="cp1252")
        for key in ("AA_GIT", "AA_BRANCH", "PYTHONUTF8"):
            env.pop(key, None)
        for args in (["send", "--type", "info", "--to", "reporter-agent", "--body", body], ["log"]):
            r = subprocess.run([sys.executable, "-m", "aa", *args], cwd=str(HERE), env=env, capture_output=True)
            self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
            lines = [json.loads(l) for l in r.stdout.decode("utf-8").splitlines()]
            self.assertEqual([m["body"] for m in lines], [body])
            self.assertIn(body.encode("utf-8"), r.stdout)                 # stdout switched to UTF-8, not escaped


class TestEmit(unittest.TestCase):
    """A stream that cannot be switched to UTF-8 still gets a valid JSON line (ASCII escapes)."""

    def test_fallback_to_ascii(self):
        from aa.__main__ import emit
        raw = io.BytesIO()
        stream = io.TextIOWrapper(raw, encoding="cp1252", newline="\n")
        obj = {"body": "Zo\u00eb \u03b1\u03b2\u03b3"}
        emit(obj, stream)
        line = raw.getvalue().decode("ascii")
        self.assertEqual(json.loads(line), obj)
        raw2 = io.BytesIO()
        stream2 = io.TextIOWrapper(raw2, encoding="cp1252", newline="\n")
        emit({"body": "Zo\u00eb"}, stream2)                     # cp1252 can hold this one: kept readable
        self.assertEqual(raw2.getvalue().decode("cp1252"), '{"body": "Zo\u00eb"}\n')


if __name__ == "__main__":
    unittest.main()
