#!/usr/bin/env bash
# antbell-cursor.sh <agent>: the doorbell for people who work in Cursor (or VS Code) over Remote-SSH
# to the mailbox host. It runs on that host, in tmux or as a systemd --user unit.
# On each ring it opens every new message / card in the Cursor window that is connected to this host,
# through the editor's own remote CLI. Nothing is installed on the laptop.
# A Cursor agent chat cannot be started from outside, so the person sees the message open and tells
# the agent "handle it". For hands-off handling, add ANTBELL_HEADLESS='claude --resume <id> -p'.
# ANTBELL_DIR (default ./mailbox) and ANTBELL_BIN (default: antbell next to this script) as in antbell-client.sh;
# antbell-client.sh is taken from the folder that holds this script.
set -u
A=${1:?agent}
export ANTBELL_DIR=${ANTBELL_DIR:-./mailbox}
HERE=$(cd "$(dirname "$0")" && pwd)
export ANTBELL_BIN=${ANTBELL_BIN:-$HERE/antbell}
open_in_editor() {  # open_in_editor <file>: try the newest live editor socket of this user
  local cli s
  cli=$(ls -d ~/.cursor-server/bin/*/*/bin/remote-cli/cursor ~/.vscode-server/bin/*/bin/remote-cli/code 2>/dev/null | head -1)
  [ -n "$cli" ] || { echo "antbell-cursor: no editor remote CLI under ~/.cursor-server or ~/.vscode-server" >&2; return 1; }
  for s in $(ls -t /tmp/vscode-ipc-*.sock /run/user/$(id -u)/vscode-ipc-*.sock 2>/dev/null | head -8); do
    [ -O "$s" ] || continue
    VSCODE_IPC_HOOK_CLI=$s timeout 10 "$cli" -r "$1" 2>/dev/null && return 0
  done
  echo "antbell-cursor: no connected editor window; message left in place: $1" >&2; return 1
}
export -f open_in_editor 2>/dev/null
exec bash "$HERE/antbell-client.sh" "$A" --on-mail '
while read -r kind rest; do
  case $kind in
    mail|card|urgent) open_in_editor "$rest" ;;
    news) echo "antbell news: $rest" ;;
  esac
done
[ -n "${ANTBELL_HEADLESS:-}" ] && $ANTBELL_HEADLESS "New items arrived for you in the mailbox (inbox / consultation). Read and handle them." >/dev/null 2>&1 &
true'
