# Automation samples

Portfolio samples of two kinds of work I take on: **reliable n8n automations** and **Claude Code setups for a team repo**. Nothing here is a past client project. Both were built as demonstrations, with tests you can run yourself.

| Sample | What it shows | How to verify |
|---|---|---|
| [`n8n-gumroad-sales-ledger/`](./n8n-gumroad-sales-ledger) | Importable n8n workflows: Gumroad Ping → verified, idempotent Airtable ledger, plus a nightly reconcile and a Slack error alert | `node test/run_tests.js` (11 tests) |
| [`claude-code-team-setup-sample/`](./claude-code-team-setup-sample) | A fictional invoice library wrapped in a shared Claude Code setup: `CLAUDE.md`, safety hooks, skills, `/review` and `/ship`, a reviewer subagent, and a team guide | `bash scripts/selftest.sh` (9 pytest tests + 67 hook checks) |

## n8n: Gumroad sales → Airtable ledger

A common failure: a sales automation that *looks* like it works but silently drops or duplicates data. This sample is built against [Gumroad's Ping docs](https://gumroad.com/ping).

- Webhook replies 200 immediately, verifies the HMAC signature on the **raw** body, and upserts one row per event. The dedupe key is `resource_name:sale_id` (refunds reuse `sale_id`).
- A nightly job re-reads the last 3 days from Gumroad's API so dropped pings self-heal.
- Failures are loud: rejects and node errors go to an error workflow that alerts Slack.

Credentials in the workflow JSON are **placeholders** (`REPLACE_WITH_GUMROAD_SIGNING_SECRET`, `appREPLACEWITHBAS`, credential id `REPLACE`). Do not commit real tokens. See the sample README for a 20-minute setup on your own n8n and Airtable.

## Claude Code: team setup

A small fictional Python library, plus the `.claude/` folder and handover doc I would actually deliver: project rules that are specific and checkable, hooks that block broad `git add -A` / secret writes / unsafe `rm -rf`, skills for tests-first work and PR review, and slash commands that do not push for you.

## License

MIT. Not affiliated with n8n, Gumroad, Airtable, or Anthropic.
