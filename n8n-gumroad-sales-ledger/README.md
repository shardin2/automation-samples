# n8n sample: Gumroad sales -> Airtable ledger (reliable version)

A portfolio sample of the "n8n Automation Build" offer. It solves a real, common failure: a sales automation that *looks* like it works but silently drops or duplicates data. Built against Gumroad's published Ping documentation (https://gumroad.com/ping).

## What's inside
| File | Purpose |
|---|---|
| `workflows/1-gumroad-ping-to-airtable.json` | Webhook receiver. Replies 200 at once, verifies Gumroad's HMAC signature on the raw body, rejects stale or tampered pings, upserts one row per event into Airtable, posts a Slack alert. |
| `workflows/2-gumroad-nightly-reconcile.json` | Safety net. Re-reads the last 3 days from Gumroad's API every night and upserts the same keys, so dropped pings self-heal. |
| `workflows/3-error-handler-slack.json` | Error workflow. Any failure in 1 or 2 posts workflow, node, and message to Slack. |
| `airtable-schema.md` | The exact Airtable table to create (19 fields). |
| `src/*.js` | The Code-node scripts as readable files. `build_workflows.py` inlines them into the JSON. |
| `test/run_tests.js` | 11 unit tests that execute the shipped Code-node scripts. |
| `test/e2e_send.py` | Sends signed/unsigned/replayed pings to a live n8n webhook. |

## Design decisions (why it is reliable)
1. **Acknowledge first, work after.** Gumroad gives 5 seconds; the Webhook node uses "respond immediately".
2. **Idempotent by key.** Gumroad delivers at least once and a refund reuses the sale's `sale_id`, so the Airtable upsert key is `resource_name:sale_id`, never `sale_id` alone and never the signature.
3. **Signature verified on raw bytes** (`HMAC-SHA256(secret, t + "." + rawBody)`), constant-time compare, 5-minute replay window.
4. **A ping is a trigger, not the source of truth.** The nightly job reconciles from the API.
5. **Failures are loud.** Rejects and node errors route to an error workflow that alerts Slack. Airtable and API nodes retry 4 times with backoff.
6. **Amounts**: Gumroad sends USD cents; the ledger stores dollars and keeps listing currency separately.

## Verified
- `node test/run_tests.js` -> 11 passed, 0 failed (valid sale, refund key, retry dedupe, tampered body, wrong secret, replay, missing signature, missing sale_id, test ping, API reconcile, alert formatting).
- All 3 workflows import cleanly into n8n 2.49.7.
- Live end-to-end on n8n 2.49.7 with Airtable/Slack replaced by NoOp sinks: 3 valid pings (sale, retry, refund) executed successfully; bad-signature, unsigned and stale pings were each rejected with the right reason and an error execution. Real Airtable/Slack/Gumroad accounts were NOT used (no credentials), so the first run on a client's accounts is part of delivery (see delivery playbook).

## Setup on a client's n8n (about 20 minutes)
1. Create the Airtable table from `airtable-schema.md` and an Airtable personal access token (scopes: `data.records:read`, `data.records:write`, `schema.bases:read`).
2. Import the three workflows. Replace `appREPLACEWITHBAS` with the base ID, set the table to `Sales Ledger`, attach credentials.
3. In workflow 1, paste the Gumroad signing secret into the **Compute HMAC** node (Settings > Advanced in Gumroad). Treat exported JSON as sensitive afterwards.
4. In workflow 2, create a Query Auth credential with name `access_token` and your Gumroad application token.
5. Set workflow 1 and 2 *Settings > Error workflow* to workflow 3.
6. Put the production webhook URL (`/webhook/gumroad-ping`) into Gumroad > Settings > Advanced > Ping, click **Send test ping**, and confirm a row with `Test = true`.

## Security (read before you import)

- Leave signature verification **on**. In `src/verify_and_normalize.js`, `REQUIRE_SIGNATURE` must stay `true` in any environment that is reachable from the internet. The curl-testing comment in that file is for a local lab only.
- Do not put a real Gumroad signing secret, API token, Airtable token, or Slack token into the workflow JSON, this repo, or a screenshot. Use n8n credentials (and an environment variable for the HMAC secret if your plan allows it). After you finish setup, the exported JSON is sensitive; keep it private.
- The webhook path is not a secret. Anyone who can reach the URL can send a POST. Authenticity comes only from verifying `X-Gumroad-Signature` against the raw body, plus the nightly API reconcile.
- Test pings are stored and flagged (`Test = true`). Do not treat them as revenue.

## Honest limits
- Field names on the nightly API response (`id`/`sale_id`, `price`, `refunded`) follow Gumroad's public API docs and are coded defensively, but must be confirmed against the client's live account on first run.
- Signing secret sits in a node parameter because n8n variables/env access in expressions are restricted on some plans; on instances that allow it, move it to an environment variable.
