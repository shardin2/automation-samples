# invoice-tools (SAMPLE project: demo of a Claude Code team setup)

Small Python library for invoice math. Fictional example repo; nothing here is a real client's code.

## Commands
- Test: `python3 -m pytest -q`
- Self-test the Claude Code safety hooks: `python3 scripts/hooks_selftest.py`
- Both at once: `bash scripts/selftest.sh`

## Layout
- `src/invoice_tools/`: library code. Money is always integer cents. Never use floats for stored amounts.
- `tests/`: pytest. Every public function needs a happy-path test and at least one failure-path test.
- `.claude/`: shared Claude Code config (hooks, skills, commands, subagent). Committed so the whole team gets it.

## Working agreements
- Run `python3 -m pytest -q` after your last edit, before saying anything is done. Quote the result. (skill: add-feature-with-tests)
- Stage named files only. Never `git add -A`, `commit -a`, or `reset --hard`. Hooks enforce this.
- Never write real credentials into files. Use env vars; keep `.env.example` current. Hooks block obvious key patterns.
- Review your own diff before a PR: run `/review`. Open PRs with `/ship`.
- Keep functions small and typed. If a rule here is wrong or missing, propose the CLAUDE.md edit in your PR instead of working around it.

## Gotchas (things that look wrong but are intentional)
- Tax rounds half-up on the subtotal, not per line. Finance asked for this; see `test_tax_rounds_half_up`.
- `apply_discount` clamps at zero rather than raising on over-discount, but raises on percent outside 0-100.

## Cost and context hygiene
- Prefer `/clear` between unrelated tasks. Use the `code-reviewer` subagent for reviews so the main context stays small.
- Do not paste whole logs into the chat; point Claude at the file path instead.
