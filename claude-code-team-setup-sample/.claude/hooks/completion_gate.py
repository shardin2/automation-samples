#!/usr/bin/env python3
"""Stop hook: don't let Claude say "done" after editing files without running a check.

Blocks ONCE per stop (honours stop_hook_active, so it can never loop). Allows when:
  - the final message makes no completion claim, or
  - no files were edited this turn, or
  - a verification command (tests/build/lint/type-check/syntax-check) ran AFTER the last edit, or
  - the message openly says it did not verify ("not verified", "couldn't run", ...).
Best effort: reads the session transcript (JSONL). Any parse problem => allow.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _common import read_event  # noqa: E402

CLAIM = re.compile(
    r"(?i)\b(all done|done[.!]|i(?:'ve| have)? (?:finished|completed|fixed|implemented)|"
    r"(?:is|are|now) (?:complete|completed|fixed|working|ready)|work(?:s|ing) now|"
    r"all (?:the )?tests? (?:pass|are passing)|ready to (?:merge|ship)|shipped)\b")
DISCLAIM = re.compile(r"(?i)\b(not verified|unverified|haven't (?:run|verified|tested)|"
                      r"have not (?:run|verified|tested)|couldn't (?:run|verify|test)|could not (?:run|verify|test)|"
                      r"didn't (?:run|verify|test)|did not (?:run|verify|test))\b")
VERIFY = re.compile(
    r"(?i)\b(pytest|unittest|jest|vitest|mocha|npm (?:run )?(?:test|build|lint|check|typecheck)|pnpm (?:run )?(?:test|build|lint|check)|"
    r"yarn (?:test|build|lint)|tsc\b|eslint|ruff|flake8|mypy|pyright|cargo (?:test|check|build|clippy)|go (?:test|build|vet)|"
    r"make(?: \w+)?|gradle|mvn|dotnet (?:test|build)|bash -n|sh -n|node --check|py_compile|python3? -m (?:pytest|unittest|compileall)|"
    r"git diff --check|shellcheck|rspec|phpunit|swift (?:test|build)|xcodebuild|terraform validate|docker compose config)\b")
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def load_turn(path):
    """Return list of (kind, payload) since the last genuine user message."""
    entries = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                entries.append(json.loads(line))
            except Exception:
                continue
    turn = []
    for e in entries:
        msg = e.get("message") or {}
        content = msg.get("content")
        etype = e.get("type") or msg.get("role")
        if etype == "user":
            is_tool_result = isinstance(content, list) and any(
                isinstance(c, dict) and c.get("type") == "tool_result" for c in content)
            if not is_tool_result:
                turn = []          # a real user prompt starts a new turn
            continue
        if etype == "assistant" and isinstance(content, list):
            for c in content:
                if not isinstance(c, dict):
                    continue
                if c.get("type") == "tool_use":
                    turn.append(("tool", c.get("name"), c.get("input") or {}))
                elif c.get("type") == "text":
                    turn.append(("text", c.get("text") or "", None))
    return turn


def main():
    ev = read_event()
    if not ev or ev.get("stop_hook_active"):
        return
    try:
        turn = load_turn(ev["transcript_path"])
    except Exception:
        return
    last_text = ev.get("last_assistant_message") or next(
        (t[1] for t in reversed(turn) if t[0] == "text"), "")
    if not last_text or not CLAIM.search(last_text) or DISCLAIM.search(last_text):
        return
    last_edit = max((i for i, t in enumerate(turn) if t[0] == "tool" and t[1] in EDIT_TOOLS), default=None)
    if last_edit is None:
        return
    for t in turn[last_edit + 1:]:
        if t[0] == "tool" and t[1] == "Bash" and VERIFY.search(str(t[2].get("command", ""))):
            return
    print(json.dumps({
        "decision": "block",
        "reason": ("You edited files this turn and are claiming completion, but no test/build/lint/type-check "
                   "ran after the last edit. Run the project's verification now and report the result in the "
                   "same sentence as the completion claim. If nothing can be run, say exactly what is unverified."),
    }))


if __name__ == "__main__":
    main()
