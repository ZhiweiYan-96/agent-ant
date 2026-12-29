"""agent-ant protocol v0: the transport port and two reference implementations.

A port has five actions: send, receive, done, who, log. Any transport (a gateway, a shared
directory, a git mailbox, ...) that implements them, and passes tests/conformance.py, can carry aa/0.

FileTransport  - a directory; for tests and single-machine use.
GitTransport   - the same layout inside a git working copy, synced by pull/commit/push
                 (the GitHub mailbox). It cannot verify who sent a message: owner_verified=false.
"""
import json
import os
import subprocess
import time
import uuid
from pathlib import Path

from .envelope import check, iso, now, parse_time, validate


class Transport:
    """Interface. `identity` is the person this port speaks for; a real gateway takes it from the
    organization's login instead of trusting the caller."""
    identity = None
    verified = False

    def send(self, env):
        raise NotImplementedError

    def receive(self, me, timeout=0.0, interval=2.0):
        raise NotImplementedError

    def done(self, me, msg_id):
        raise NotImplementedError

    def who(self, scope):
        raise NotImplementedError

    def log(self, scope, since=None):
        raise NotImplementedError


def _write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)  # atomic on Linux and Windows: a reader never sees half a file


def _read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _safe(name):
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in name)


class FileTransport(Transport):
    """Layout under root:
      log/<scope>/<received>_<id>.json   every message, append-only (the event log)
      inbox/<agent>/<id>.json            messages addressed to <agent>, not yet done
      done/<agent>/<id>.json             messages <agent> has handled
      presence/<agent>.json              last time <agent> sent, received or finished something
    """
    presence_on_receive = True

    def __init__(self, root, identity, verified=False):
        self.root = Path(root)
        self.identity = identity
        self.verified = verified
        self.rejected = []  # (path, errors) of malformed messages found while receiving

    # hooks for subclasses that sync the directory elsewhere
    def _sync_in(self):
        pass

    def _after_write(self, paths, summary):
        pass

    def _touch(self, agent):
        p = self.root / "presence" / f"{_safe(agent)}.json"
        _write_json(p, {"agent": agent, "last_seen": iso(now())})
        return p

    def send(self, env):
        check(env, for_send=True)
        self._sync_in()
        stamped = dict(env, owner=self.identity, owner_verified=self.verified,
                       received_at=now().isoformat(timespec="microseconds"))  # orders the log
        stamp = stamped["received_at"].replace(":", "").replace("-", "").replace("+", "p")
        paths = [self.root / "log" / _safe(env["scope"]) / f"{stamp}_{env['id']}.json"]
        paths += [self.root / "inbox" / _safe(to) / f"{env['id']}.json" for to in env["to"]]
        for p in paths:
            _write_json(p, stamped)
        paths.append(self._touch(env["from"]))
        self._after_write(paths, f"aa {env['type']} {env['from']} -> {','.join(env['to'])}: {env['body'][:60]}")
        return stamped

    def _pending(self, me):
        box = self.root / "inbox" / _safe(me)
        out = []
        for p in sorted(box.glob("*.json")) if box.is_dir() else []:
            try:
                env = _read_json(p)
            except (OSError, ValueError) as e:
                self.rejected.append((str(p), [f"unreadable: {e}"]))
                continue
            errs = validate(env, for_send=False)
            if errs:
                self.rejected.append((str(p), errs))
                continue
            if env.get("from") == me:  # never wake on our own message
                continue
            out.append(env)
        out.sort(key=lambda e: e["received_at"])
        return out

    def receive(self, me, timeout=0.0, interval=2.0):
        """Messages for `me` not yet done. With timeout > 0, block until there is at least one."""
        end = time.time() + timeout
        while True:
            self._sync_in()
            msgs = self._pending(me)
            if msgs or time.time() >= end:
                if self.presence_on_receive:
                    self._touch(me)
                return msgs
            time.sleep(interval)

    def done(self, me, msg_id):
        self._sync_in()
        src = self.root / "inbox" / _safe(me) / f"{_safe(msg_id)}.json"
        dst = self.root / "done" / _safe(me) / src.name
        if not src.exists():
            return False
        dst.parent.mkdir(parents=True, exist_ok=True)
        os.replace(src, dst)
        self._after_write([src, dst, self._touch(me)], f"aa done {me} {msg_id}")
        return True

    def log(self, scope, since=None):
        self._sync_in()
        d = self.root / "log" / _safe(scope)
        out = [_read_json(p) for p in sorted(d.glob("*.json"))] if d.is_dir() else []
        if since is not None:
            t0 = parse_time(since)
            out = [e for e in out if parse_time(e["received_at"]) > t0]
        out.sort(key=lambda e: e["received_at"])
        return out

    def who(self, scope):
        """Agents that appear in this scope's log, with their last-seen time."""
        agents = set()
        for e in self.log(scope):
            agents.add(e["from"])
            agents.update(e["to"])
        res = {}
        for a in sorted(agents):
            p = self.root / "presence" / f"{_safe(a)}.json"
            res[a] = _read_json(p)["last_seen"] if p.exists() else None
        return res


class GitTransport(FileTransport):
    """FileTransport inside a git working copy (e.g. a clone of a mailbox branch), under aa/.
    Every write is one commit, pushed at once; never force-pushes. Receiving does not write presence
    (that would commit on every poll); presence updates on send and done."""
    presence_on_receive = False

    def __init__(self, repo, identity, branch, subdir="aa"):
        super().__init__(Path(repo) / subdir, identity, verified=False)
        self.repo = Path(repo)
        self.branch = branch

    def _git(self, *args, check_rc=True):
        r = subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True)
        if check_rc and r.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
        return r

    def _sync_in(self):
        self._git("pull", "-q", "--rebase", "origin", self.branch, check_rc=False)

    def _after_write(self, paths, summary):
        rels = [str(Path(p).relative_to(self.repo)) for p in paths]
        self._git("add", "-A", "--", *rels)
        if self._git("diff", "--cached", "--quiet", check_rc=False).returncode == 0:
            return
        self._git("commit", "-q", "-m", summary)
        for i in range(5):
            if self._git("push", "-q", "origin", f"HEAD:{self.branch}", check_rc=False).returncode == 0:
                return
            time.sleep(1 + 2 * i)
            self._git("pull", "-q", "--rebase", "origin", self.branch)
        raise RuntimeError("push failed 5 times")
