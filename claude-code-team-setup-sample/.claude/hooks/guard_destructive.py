#!/usr/bin/env python3
"""PreToolUse(Bash): block or confirm commands that destroy data you cannot get back.

Deny  : rm -rf on root/home/cwd/glob roots, dd/mkfs to devices, chmod -R 777 on roots,
        fork bombs, docker volume wipes (down -v, volume rm/prune, system prune --volumes).
Ask   : curl|sh / wget|sh pipes, DROP/TRUNCATE SQL, find -delete, shred.
Bypass: append `# guard-bypass: <reason>` to the command (Claude must state a reason).
"""
import re
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from _common import read_event, deny, ask, split_commands, has_bypass  # noqa: E402

DANGEROUS_RM_TARGETS = re.compile(
    r"""(?x)
    (?:^|\s)
    (?: /  | /\* | ~ | ~/ | ~/\* | \$HOME | \$HOME/ | \$\{HOME\} | \. | \./ | \.\. | \* | \.\* | \./\* )
    (?=\s|$)
    """
)


def rm_is_recursive_force(sub):
    if not re.match(r"^(?:sudo\s+)?rm\b", sub):
        return False
    flags = " ".join(re.findall(r"\s(-{1,2}[A-Za-z-]+)", sub))
    recursive = re.search(r"-[a-zA-Z]*[rR]|--recursive", flags)
    return bool(recursive)


def check(cmd):
    if has_bypass(cmd):
        return None
    for sub in split_commands(cmd):
        if rm_is_recursive_force(sub) and DANGEROUS_RM_TARGETS.search(sub):
            return ("deny", "Blocked: recursive rm aimed at a root, home, cwd or bare glob. "
                    "Name the exact directory you mean to delete, or append "
                    "`# guard-bypass: <reason>` if this is truly intended.")
        if re.search(r"\bdd\b.*\bof=/dev/", sub) or re.match(r"^(?:sudo\s+)?mkfs", sub):
            return ("deny", "Blocked: writing to a block device / formatting a filesystem.")
        if re.search(r"\bchmod\s+(-R|--recursive)\s+0?777\s+(/|~|\$HOME|\.)(\s|$)", sub):
            return ("deny", "Blocked: recursive chmod 777 on a root, home or cwd.")
        if re.search(r":\(\)\s*\{\s*:\|:&\s*\}\s*;?\s*:", cmd):
            return ("deny", "Blocked: fork bomb.")
        if re.search(r"\bdocker\s+(?:compose|-compose)\s+down\b.*\s(-v|--volumes)\b", sub) \
                or re.search(r"\bdocker-compose\s+down\b.*\s(-v|--volumes)\b", sub) \
                or re.search(r"\bdocker\s+volume\s+(rm|prune)\b", sub) \
                or re.search(r"\bdocker\s+system\s+prune\b.*--volumes", sub):
            return ("deny", "Blocked: this deletes Docker volumes (database/data loss). "
                    "Inspect the volume first (`docker volume inspect`, `du -sh`) and back it up; "
                    "see the safe-docker-volumes skill. Bypass with `# guard-bypass: <reason>`.")
        if re.search(r"\bshred\b", sub) or re.search(r"\bfind\b.*\s-delete\b", sub):
            return ("ask", "This permanently deletes files (shred / find -delete). Confirm the path set.")
    if re.search(r"\b(curl|wget)\b[^|]*\|\s*(sudo\s+)?(ba|z|da)?sh\b", cmd):
        return ("ask", "Pipes a remote script straight into a shell. Download, read, then run.")
    if re.search(r"(?i)\b(drop\s+(table|database|schema)|truncate\s+table)\b", cmd):
        return ("ask", "SQL that destroys tables/databases. Confirm the target and that a backup exists.")
    return None


def main():
    ev = read_event()
    if not ev or ev.get("tool_name") != "Bash":
        return
    cmd = (ev.get("tool_input") or {}).get("command") or ""
    try:
        res = check(cmd)
    except Exception:
        return
    if res:
        (deny if res[0] == "deny" else ask)(res[1])


if __name__ == "__main__":
    main()
