# Claude Code Team Setup: sample deliverable

This repo is a **portfolio sample** of what a "Claude Code setup for your team" engagement delivers. The code under `src/` is a tiny fictional library; the value is in the `.claude/` folder, `CLAUDE.md`, and the team guide.

**What's included**
- `CLAUDE.md`: project rules written so they are specific and checkable (commands, layout, working agreements, gotchas).
- `.claude/settings.json`: allow/deny permissions plus 5 safety hooks (destructive commands, git scope, secrets, completion gate, real date).
- `.claude/skills/`: 3 repo-specific skills (tests-first feature work, PR review checklist, release notes).
- `.claude/commands/`: `/review` and `/ship`. `.claude/agents/code-reviewer.md`: fresh-context reviewer.
- `docs/TEAM_GUIDE.md`: the handover doc the team actually reads.
- `scripts/selftest.sh`: one command that proves tests and hooks pass on the client's machine.

**Verify it**
```bash
python3 -m pip install pytest
bash scripts/selftest.sh
```
Expected: 9 pytest tests pass and the hook self-test (67 checks) prints `ALL PASSED`.

No client data, no real credentials, no employer material. Hooks are adapted from my own open practice and are safety nets, not a security boundary.
