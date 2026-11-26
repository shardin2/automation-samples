#!/usr/bin/env python3
"""PreToolUse(Bash): keep git commands as wide as the task, and no wider.

Deny : git add -A / --all / . / -u ; git commit -a/-am ; git reset --hard ;
       git checkout -- <path|.> ; git restore <path> (not --staged) ; git clean -f(d)x ;
       git push --force / -f (use --force-with-lease) ; git branch -D main|master ;
       git commit --no-verify / push --no-verify
Bypass: append `# guard-bypass: <reason>`.
"""
import re
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from _common import read_event, deny, split_commands, has_bypass  # noqa: E402

G = r"git(?:\s+-C\s+\S+|\s+-c\s+\S+)*"


def check(cmd):
    if has_bypass(cmd):
        return None
    for sub in split_commands(cmd):
        if re.match(rf"^{G}\s+add\b", sub) and re.search(r"\s(-A|--all|-u|--update|\.|:/|\*)(\s|$)", sub):
            return ("Blocked: `git add` that stages more than named files. "
                    "Stage explicit paths (`git add path/a path/b`), then run `git diff --cached --name-only`.")
        if re.match(rf"^{G}\s+commit\b", sub):
            if re.search(r"\s-[a-zA-Z]*a[a-zA-Z]*(\s|$)", sub) or re.search(r"\s--all\b", sub):
                return ("Blocked: `git commit -a` sweeps in every tracked change. "
                        "Stage named paths, or commit with a pathspec: `git commit -m msg -- <paths>`.")
            if re.search(r"\s--no-verify\b|\s-n(\s|$)", sub):
                return "Blocked: skipping commit hooks (--no-verify). Fix the failing hook instead."
        if re.match(rf"^{G}\s+reset\b.*--hard", sub):
            return ("Blocked: `git reset --hard` discards uncommitted work irreversibly. "
                    "Use `git stash` or `git reset --soft`, or bypass with a stated reason.")
        if re.match(rf"^{G}\s+checkout\b.*\s--\s", sub + " ") or re.match(rf"^{G}\s+checkout\s+\.(\s|$)", sub):
            return "Blocked: `git checkout -- <path>` throws away local edits. Stash first, or name a reason."
        if re.match(rf"^{G}\s+restore\b", sub) and "--staged" not in sub:
            return "Blocked: `git restore <path>` throws away working-tree edits. Use `git restore --staged` to unstage."
        if re.match(rf"^{G}\s+clean\b.*\s-[a-zA-Z]*f", sub):
            return "Blocked: `git clean -f` permanently deletes untracked files. Dry-run first with `git clean -n`."
        if re.match(rf"^{G}\s+push\b", sub):
            if re.search(r"\s(--force|-f)(\s|$)", sub) and "--force-with-lease" not in sub:
                return "Blocked: plain force-push can overwrite a teammate's work. Use `--force-with-lease`."
            if re.search(r"\s--no-verify\b", sub):
                return "Blocked: skipping pre-push hooks (--no-verify)."
        if re.match(rf"^{G}\s+branch\b.*\s-D\s+(main|master)\b", sub):
            return "Blocked: deleting the main branch."
    return None


def main():
    ev = read_event()
    if not ev or ev.get("tool_name") != "Bash":
        return
    cmd = (ev.get("tool_input") or {}).get("command") or ""
    try:
        reason = check(cmd)
    except Exception:
        return
    if reason:
        deny(reason + " (override: append `# guard-bypass: <reason>` to the command)")


if __name__ == "__main__":
    main()
