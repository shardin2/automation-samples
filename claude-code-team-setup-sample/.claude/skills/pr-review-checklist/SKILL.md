---
name: pr-review-checklist
description: Use when reviewing a diff or PR in this repo, or when asked "is this ready to merge".
---
# PR review checklist

Read the diff (`git diff main...HEAD`) and answer each item with a file:line reference or "n/a".

- **Correctness:** edge cases (empty input, zero, negative, very large) handled?
- **Money:** any float used for stored amounts? any rounding that differs from `CLAUDE.md` gotchas?
- **Tests:** new behavior covered, including a failure path? Do the tests assert behavior, not implementation?
- **Secrets / data:** any credential, token, or customer data in code, tests, or fixtures?
- **Blast radius:** public function signatures changed? callers updated?
- **Docs:** README / CLAUDE.md updated if a rule changed?

Output: a verdict (approve / changes requested), then a short list of must-fix items, then nice-to-haves. Keep it under 25 lines.
