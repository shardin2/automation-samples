"""Shared helpers for Guardrails Pack hooks. Python 3.8+, stdlib only.

Design rule: every hook FAILS OPEN. A bug in a guard must never brick your session,
so any unexpected error means "allow" (exit 0, no output).
"""
import json
import re
import sys

BYPASS_RE = re.compile(r"#\s*guard-bypass:\s*\S+")


def read_event():
    try:
        return json.load(sys.stdin)
    except Exception:
        return None


def deny(reason):
    """PreToolUse deny: Claude sees the reason and can adjust."""
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }))
    sys.exit(0)


def ask(reason):
    """PreToolUse ask: hand the decision to the human."""
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
    }))
    sys.exit(0)


def split_commands(cmd):
    """Split a shell line into rough sub-commands on ; && || | and newlines.

    Deliberately simple (no full shell parser). Quoted strings containing these
    separators may split wrongly; guards are written so that a wrong split can only
    cause an extra check, never skip one.
    """
    parts = re.split(r"\s*(?:&&|\|\||;|\||\n)\s*", cmd)
    return [p.strip() for p in parts if p.strip()]


def has_bypass(cmd):
    return bool(BYPASS_RE.search(cmd))
