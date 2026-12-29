#!/usr/bin/env bash
# claude-urgent.sh: Claude Code PostToolUse hook. Delivers urgent mail between tool calls (antbell).
# A message of type "urgent" in inbox/<agent>/ is shown to the agent right after its next tool call, even in the
# middle of a long turn, once per message. Normal mail still waits for the doorbell.
# Install (the agent does it itself, on a host that mounts the mailbox directory) in the agent's OWN project
# settings (<project>/.claude/settings.json), never in a HOME shared by several agents:
#   "hooks": {"PostToolUse": [{"matcher": "*", "hooks": [{"type": "command",
#      "command": "ANTBELL_AGENT=<agent> ANTBELL_DIR=<mailbox dir> bash <antbell folder>/hooks/claude-urgent.sh"}]}]}
# ANTBELL_DIR defaults to ./mailbox (relative to the directory the hook runs in; prefer an absolute path).
# ANTBELL_BIN defaults to the antbell script one folder above this hook.
# Cost: one directory listing of inbox/<agent>/ per tool call; it is silent when there is nothing urgent.
# It never blocks a tool, and fails open: any error means no output.
MB=${ANTBELL_DIR:-./mailbox}
BIN=${ANTBELL_BIN:-$(cd "$(dirname "$0")/.." && pwd)/antbell}
A=${ANTBELL_AGENT:-}; [ -n "$A" ] || exit 0
cat > /dev/null                                   # the hook's stdin JSON is not needed
SEEN=~/.antbell/$A.urgent_seen; mkdir -p ~/.antbell; touch "$SEEN"
new=$(ANTBELL_DIR=$MB bash "$BIN" urgent "$A" 2>/dev/null | sed 's/^urgent //' | grep -vxF -f "$SEEN")
[ -n "$new" ] || exit 0
printf '%s\n' "$new" >> "$SEEN"
msg="URGENT mail for $A (antbell). Read it now, before continuing your current task, and answer with antbell send: $(printf '%s ' $new)"
printf '{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"%s"}}\n' "$(printf '%s' "$msg" | sed 's/\\/\\\\/g; s/"/\\"/g')"
