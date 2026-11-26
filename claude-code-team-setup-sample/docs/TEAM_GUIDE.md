# Claude Code team guide (sample deliverable)

A one-page handover given to the client's team at the end of a setup engagement.

## 1. First 15 minutes
1. Install Claude Code, then `git clone` the repo and `cd` into it.
2. Run `bash scripts/selftest.sh`. You should see the tests pass and `ALL PASSED` from the hook self-test.
3. Start Claude Code in the repo. Run `/hooks` to confirm the safety hooks are registered, and `/memory` to confirm `CLAUDE.md` is loaded.
4. Try: "Add a `remove_line_item` helper with tests." Watch it write the failing test first (skill: add-feature-with-tests).

## 2. What is shared vs personal
| Shared (committed in `.claude/`) | Personal (never committed) |
|---|---|
| hooks, skills, slash commands, the code-reviewer subagent, `CLAUDE.md` | `.claude/settings.local.json`, `CLAUDE.local.md`, your API keys |

Change a shared rule through a normal PR so the team reviews it.

## 3. Safety nets (hooks)
| Hook | Protects against |
|---|---|
| guard_destructive | `rm -rf` on broad paths, disk wipes, Docker volume wipes; asks before `curl \| sh` and `DROP TABLE` |
| guard_git_scope | `git add -A`, `commit -a`, `reset --hard`, plain force-push, `--no-verify` |
| guard_secrets | writing API keys / private keys / hardcoded passwords into files |
| completion_gate | "done" claimed without a test/build/lint run after the last edit |
| session_date | wrong dates and day counts (injects the real date at session start) |

Hooks are safety nets, not a security boundary. Keep branch protection and code review on.
A blocked command can be overridden by adding `# guard-bypass: <specific reason>` to it.

## 4. Daily workflow
`/clear` between tasks, then work, then `/review` (fresh-context reviewer), then `/ship` (tests + PR text, no push).

## 5. Cost and context control
- One task per session. `/clear` or start fresh when the topic changes.
- Point Claude at file paths; do not paste long logs.
- Use the subagent for reviews and searches so the main thread stays small.
- Set a spending alert in your Anthropic/Console billing page. Review usage weekly for the first month.

## 6. Troubleshooting
| Symptom | Fix |
|---|---|
| Hooks do not fire | Restart Claude Code; run `/hooks`; confirm `python3` is on PATH |
| Claude ignores a rule | Move it from chat into `CLAUDE.md`; make it specific and checkable |
| A guard blocks a legitimate command | Re-run with a `# guard-bypass: reason` comment, then tell the maintainer so the pattern can be tuned |
