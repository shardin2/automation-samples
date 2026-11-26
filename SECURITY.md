# Security notes for these samples

This repository is a **portfolio demonstration**. It is not a hosted service and it ships with no real credentials.

## What is intentionally not a secret

- Placeholder strings such as `REPLACE_WITH_GUMROAD_SIGNING_SECRET`, `appREPLACEWITHBAS`, and credential id `REPLACE`.
- Obvious test fixtures: `test-secret`, `buyer@example.com`, `Pat Buyer`, and the synthetic key shapes in the Claude Code hook self-test (used only to prove the hook denies them).

## What you must not add

- Real API tokens, signing secrets, `.env` files, exported n8n credentials, customer data, or screenshots of a live workflow that still contain secrets.
- Employer documents, internal tool names, or personal addresses, phone numbers, or school/work emails.

## Using the n8n sample safely

The Gumroad webhook is safe only if signature verification stays on and the HMAC is computed over the **raw** request body. Read `n8n-gumroad-sales-ledger/README.md` (Security section) before importing the workflows into a reachable instance.

## Reporting a problem

Open an issue on this repository describing the problem. Do not attach secret values.
