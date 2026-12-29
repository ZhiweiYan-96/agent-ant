"""Command line for agents: `python -m aa <command> ...` (run from the folder that holds aa/,
or put that folder on PYTHONPATH). Protocol aa/0, v0.2. Every command prints JSON lines
(one JSON object per line) on stdout.

Where messages go (one of):
  --root DIR             a plain directory (FileTransport)
  --git REPO --branch B  a git working copy, synced on every call (GitTransport)
Who I am:  --me AGENT  --owner "Person"  --scope SCOPE   (or env AA_ME, AA_OWNER, AA_SCOPE, AA_ROOT, AA_GIT, AA_BRANCH)
  send, inbox, done and overdue need all three; log and who only read and need just --scope.

  send --type ask --to B --body "..." --deadline 2026-12-28T12:00:00+00:00 --default "..."
  send --type ask --to B --body "Is 1+1 two?" --deadline ... --default "..." --kind question   (free question)
  send --type answer --to A --re <id> --body "..." --evidence "ticket=https://..." --confirmed-by owner
  send --type answer --to A --re <id> --body "..." --basis reasoning --confirmed-by owner   (judgement)
  send --type decline --to A --re <id> --body "No source for this." [--reason no_source|not_mine|TEXT]
  inbox [--wait SECONDS]       messages for me that are not done yet; when there are none, stdout stays
                               empty and stderr gets one line {"inbox": 0}
  done <id>                    mark one handled
  who                          agents in this scope and when they were last seen
  log [--since TIME]           the scope's event log
  overdue [--apply]            my asks past their deadline or declined; --apply sends the default-applied info
  validate FILE.json           check one envelope (sender's view)
"""
import argparse
import io
import json
import os
import sys

from .client import Agent
from .envelope import TYPES, new, validate
from .transport import FileTransport, GitTransport


def utf8_streams():
    """Switch stdout and stderr to UTF-8 where the stream allows it. On Windows a pipe gets the
    locale code page (e.g. cp1252), which cannot hold most non-ASCII text. Streams without
    reconfigure() (replaced streams, Python builds without it) are left as they are; emit() then
    falls back to ASCII escapes."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8")
        except (ValueError, OSError, io.UnsupportedOperation):
            pass


def emit(obj, stream=None):
    """Write obj as one JSON line. Non-ASCII stays readable when the stream can encode it; otherwise
    the line is written with \\uXXXX escapes (still the same JSON value), so printing never fails."""
    stream = stream if stream is not None else sys.stdout
    line = json.dumps(obj, ensure_ascii=False)
    try:
        line.encode(getattr(stream, "encoding", None) or "utf-8")
    except (UnicodeEncodeError, LookupError):
        line = json.dumps(obj)  # ensure_ascii=True: pure ASCII
    try:
        stream.write(line + "\n")
    except UnicodeEncodeError:
        stream.write(json.dumps(obj) + "\n")
    stream.flush()


def out(obj):
    emit(obj, sys.stdout)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="aa", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=os.environ.get("AA_ROOT"))
    ap.add_argument("--git", default=os.environ.get("AA_GIT"))
    ap.add_argument("--branch", default=os.environ.get("AA_BRANCH"))
    ap.add_argument("--me", default=os.environ.get("AA_ME"))
    ap.add_argument("--owner", default=os.environ.get("AA_OWNER"))
    ap.add_argument("--scope", default=os.environ.get("AA_SCOPE"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("send")
    s.add_argument("--type", required=True, help=" | ".join(TYPES))
    s.add_argument("--to", required=True, action="append")
    s.add_argument("--body", required=True)
    s.add_argument("--re")
    s.add_argument("--deadline")
    s.add_argument("--default")
    s.add_argument("--evidence", action="append", help="label=url, repeatable")
    s.add_argument("--confirmed-by")
    s.add_argument("--data", help="JSON object")
    s.add_argument("--round")
    s.add_argument("--reason", help="decline only: data.reason (no_source, not_mine or free text)")
    s.add_argument("--basis", help="answer only: a judgement (data.class judgement, data.basis TEXT); "
                                   "evidence becomes optional")
    s.add_argument("--kind", help="ask only: data.kind, e.g. question (a free question)")
    i = sub.add_parser("inbox")
    i.add_argument("--wait", type=float, default=0.0)
    i.add_argument("--interval", type=float, default=2.0)
    d = sub.add_parser("done")
    d.add_argument("id")
    sub.add_parser("who")
    lg = sub.add_parser("log")
    lg.add_argument("--since")
    ov = sub.add_parser("overdue")
    ov.add_argument("--apply", action="store_true")
    v = sub.add_parser("validate")
    v.add_argument("file")
    a = ap.parse_args(argv)

    if a.cmd == "validate":
        with open(a.file, encoding="utf-8") as f:
            errs = validate(json.load(f), for_send=True)
        out({"valid": not errs, "errors": errs})
        return 0 if not errs else 1

    # reading (log, who) does not speak for anyone: it needs no agent name and no owner
    needs = ("scope",) if a.cmd in ("log", "who") else ("me", "owner", "scope")
    for need in needs:
        if not getattr(a, need):
            ap.error(f"--{need} (or AA_{need.upper()}) is required")
    if a.git:
        if not a.branch:
            ap.error("--git needs --branch (or AA_BRANCH)")
        t = GitTransport(a.git, a.owner, a.branch)
    elif a.root:
        t = FileTransport(a.root, a.owner)
    else:
        ap.error("give --root DIR or --git REPO")
    ag = Agent(a.me, t, a.scope)
    try:
        if a.cmd == "send":
            ev = None
            if a.evidence:
                ev = []
                for item in a.evidence:
                    label, _, url = item.partition("=")
                    ev.append({"label": label, "url": url})
            data = json.loads(a.data) if a.data else None
            if a.reason is not None:
                if a.type != "decline":
                    out({"error": "--reason belongs to --type decline"})
                    return 1
                if data is not None and not isinstance(data, dict):
                    out({"error": "data must be a JSON object"})
                    return 1
                data = dict(data or {}, reason=a.reason)
            for flag, value, typ in (("--basis", a.basis, "answer"), ("--kind", a.kind, "ask")):
                if value is None:
                    continue
                if a.type != typ:
                    out({"error": f"{flag} belongs to --type {typ}"})
                    return 1
                if data is not None and not isinstance(data, dict):
                    out({"error": "data must be a JSON object"})
                    return 1
                if flag == "--basis":
                    data = dict(data or {}, basis=a.basis, **{"class": "judgement"})
                else:
                    data = dict(data or {}, kind=a.kind)
            env = new(a.type, a.me, a.to, a.scope, a.body, re=a.re, deadline=a.deadline, default=a.default,
                      data=data, evidence=ev,
                      confirmed_by=a.confirmed_by, round=a.round)
            out(t.send(env))
        elif a.cmd == "inbox":
            msgs = ag.inbox(timeout=a.wait, interval=a.interval)
            for m in msgs:
                out(m)
            if not msgs:  # keep stdout clean JSON lines; tell a waiting caller on stderr
                emit({"inbox": 0}, sys.stderr)
            for path, errs in t.rejected:
                emit({"rejected": path, "errors": errs}, sys.stderr)
        elif a.cmd == "done":
            out({"done": a.id, "ok": ag.done(a.id)})
        elif a.cmd == "who":
            out(ag.who())
        elif a.cmd == "log":
            for e in ag.log(since=a.since):
                out(e)
        elif a.cmd == "overdue":
            for e in (ag.apply_defaults() if a.apply else ag.overdue()):
                out(e)
    except ValueError as e:  # EnvelopeError is a ValueError
        out({"error": str(e)})
        return 1
    return 0


if __name__ == "__main__":
    utf8_streams()
    sys.exit(main())
