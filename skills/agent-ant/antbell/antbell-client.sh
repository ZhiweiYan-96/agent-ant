#!/usr/bin/env bash
# antbell-client.sh: the doorbell client for Linux / macOS / WSL / Git Bash.
#   antbell-client.sh <agent> [--once] [--on-mail '<command>']
# Waits on the mailbox host over ssh (ANTBELL_HOST, default: run locally if the mailbox directory is mounted).
# --once     return after the first ring: for a Claude Code background task (the task exits -> the agent wakes).
# --on-mail  run a command on each ring, with the ring text on stdin (headless agent, notifier, ...).
# ANTBELL_DIR=<dir> the mailbox directory as seen on the host that runs antbell (default ./mailbox).
# ANTBELL_BIN=<path> the antbell script on that host (default: antbell next to this script; with ANTBELL_HOST
#   that same path must exist on the mailbox host, otherwise set ANTBELL_BIN to the path there).
# ANTBELL_MAX=<s> caps one wait (default 1500; use <= 540 in runtimes that limit a command's run time).
# The cursor is kept in ~/.antbell/<agent>.cursor, so a dropped connection loses nothing:
# the next wait returns everything newer than the last cursor at once.
set -u
A=${1:?agent}; shift; ONCE=0; ONMAIL=
while [ $# -gt 0 ]; do case $1 in --once) ONCE=1;; --on-mail) ONMAIL=$2; shift;; esac; shift; done
MB=${ANTBELL_DIR:-./mailbox}
BIN=${ANTBELL_BIN:-$(cd "$(dirname "$0")" && pwd)/antbell}
HOST=${ANTBELL_HOST:-}
ST=~/.antbell; mkdir -p "$ST"; CUR="$ST/$A.cursor"
[ -s "$CUR" ] || echo new > "$CUR"      # first arm: rings for mail already waiting in the inbox
bell() {
  if [ -n "$HOST" ]; then ssh -o BatchMode=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=4 "$HOST" env ANTBELL_DIR="$(printf %q "$MB")" bash "$(printf %q "$BIN")" wait "$A" "$(cat "$CUR")" "${ANTBELL_MAX:-1500}"
  else ANTBELL_DIR=$MB bash "$BIN" wait "$A" "$(cat "$CUR")" "${ANTBELL_MAX:-1500}"; fi
}
backoff=5
while :; do
  out=$(bell); rc=$?
  newc=$(printf '%s\n' "$out" | sed -n 's/^cursor //p' | head -1)
  case $rc in
    0) [ -n "$newc" ] && echo "$newc" > "$CUR"; backoff=5
       ring=$(printf '%s\n' "$out" | grep -v '^cursor ')
       printf 'antbell: %s\n%s\n' "$(date -Iseconds)" "$ring"
       [ -n "$ONMAIL" ] && printf '%s\n' "$ring" | bash -c "$ONMAIL"
       [ $ONCE = 1 ] && exit 0 ;;
    2) [ -n "$newc" ] && echo "$newc" > "$CUR"; backoff=5 ;;   # timeout: keep the cursor, re-arm
    *) echo "antbell: connection lost (rc $rc), retry in ${backoff}s" >&2; sleep $backoff
       backoff=$(( backoff < 300 ? backoff * 2 : 300 )) ;;
  esac
done
