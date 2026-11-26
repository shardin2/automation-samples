#!/usr/bin/env python3
"""PreToolUse(Write|Edit|MultiEdit): refuse to write credentials into files.

Scans the text being written for well-known secret shapes. Never prints the secret
back (only the pattern name). Allow-list: files named *.example, *.sample, *.md docs
may contain obviously fake placeholders (strings containing EXAMPLE, XXXX, your_, <...>).
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _common import read_event, deny  # noqa: E402

PATTERNS = [
    ("AWS access key id", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{40,}\b")),
    ("Anthropic/OpenAI-style API key", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_\-]{32,}\b")),
    ("Stripe secret key", re.compile(r"\b(sk|rk)_live_[A-Za-z0-9]{20,}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{20,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY")),
    ("Hardcoded credential assignment", re.compile(
        r"""(?ix)\b(password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token)\b\s*[:=]\s*["'][^"'\s]{12,}["']""")),
]
PLACEHOLDER = re.compile(r"(?i)example|x{4,}|your[_-]|<[^>]+>|\$\{?[A-Z_]+\}?|changeme|placeholder|dummy|fake|test")


def text_from(ev):
    ti = ev.get("tool_input") or {}
    chunks = [ti.get("content"), ti.get("new_string")]
    for e in ti.get("edits") or []:
        chunks.append(e.get("new_string"))
    return "\n".join(c for c in chunks if isinstance(c, str))


def scan(text, path):
    base = os.path.basename(path or "")
    relaxed = base.endswith((".example", ".sample", ".md", ".txt")) or ".example" in base
    for name, rx in PATTERNS:
        for m in rx.finditer(text):
            if PLACEHOLDER.search(m.group(0)) and (relaxed or name.startswith("Hardcoded")):
                continue
            return name
    return None


def main():
    ev = read_event()
    if not ev or ev.get("tool_name") not in ("Write", "Edit", "MultiEdit"):
        return
    try:
        hit = scan(text_from(ev), (ev.get("tool_input") or {}).get("file_path"))
    except Exception:
        return
    if hit:
        deny(f"Blocked: this write looks like it contains a credential ({hit}). "
             "Read secrets from environment variables or a secrets manager, and keep real values out of files. "
             "If this is a harmless fixture, use an obvious placeholder (e.g. EXAMPLE / <your-key>).")


if __name__ == "__main__":
    main()
