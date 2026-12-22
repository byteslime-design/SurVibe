#!/usr/bin/env python3
"""Claude Code hook that reports to the SurVibe bridge.

Add this to ~/.claude/settings.json (use the full path to this file):

{ "hooks": {
    "UserPromptSubmit": [{ "hooks": [{ "type": "command", "command": "python /path/claude_code_hook.py" }] }],
    "PreToolUse": [{ "matcher": "Bash|Write|Edit",
                     "hooks": [{ "type": "command", "command": "python /path/claude_code_hook.py", "timeout": 60 }] }],
    "Stop": [{ "hooks": [{ "type": "command", "command": "python /path/claude_code_hook.py" }] }] } }

If the bridge is off, the command is too long for the small screen, or nobody taps a button in
50 seconds, this says nothing and Claude Code asks you
in the terminal like it normally does.
"""
import json, os, sys, urllib.request, uuid
from pathlib import Path

URL = os.environ.get("SURVIBE_BRIDGE", "http://127.0.0.1:8787")


def post(path, obj, timeout=3):
    token = (Path.home() / ".survibe_token").read_text().strip()
    r = urllib.request.Request(URL + path, json.dumps(obj).encode(),
                               {"Content-Type": "application/json", "X-SurVibe-Token": token})
    return json.loads(urllib.request.urlopen(r, timeout=timeout).read())


def main():
    h = json.load(sys.stdin)
    event = h.get("hook_event_name")
    me = {"id": h.get("session_id", "claude"), "name": Path(h.get("cwd") or ".").name or "Claude"}
    if event == "UserPromptSubmit":
        post("/event", {**me, "state": "working", "task": h.get("prompt", "")})
    elif event == "Stop":
        post("/event", {**me, "state": "done"})
    elif event == "PreToolUse":
        t = h.get("tool_input") or {}
        ask = t.get("command") or f"{h.get('tool_name')}: {t.get('file_path', '')}"
        if len(ask) > 150 or "\n" in ask:           # too long to read on the small screen: ask on the computer
            return
        ask_id = uuid.uuid4().hex
        post("/event", {**me, "state": "waiting", "ask": ask, "ask_id": ask_id})
        answer = post("/wait", {"ask_id": ask_id, "seconds": 50}, timeout=56).get("answer")
        if answer in ("allow", "deny"):
            print(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse", "permissionDecision": answer,
                "permissionDecisionReason": f"{'Approved' if answer == 'allow' else 'Denied'} on SurVibe"}}))
        else:
            post("/event", {**me, "state": "working"})


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                       # never block Claude Code because of this script
        print(f"survibe: {e}", file=sys.stderr)
