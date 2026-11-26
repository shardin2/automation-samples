---
name: add-feature-with-tests
description: Use when adding or changing behavior in this repo. Drives a tests-first loop and requires the test result in the completion message.
---
# Add a feature with tests

1. Restate the requested behavior in one or two sentences. If a requirement is ambiguous, pick the safest reading and say which you picked.
2. Write the failing test first in `tests/`. Run `python3 -m pytest -q` and confirm it fails for the right reason.
3. Implement the smallest change in `src/invoice_tools/` that makes it pass. Money stays in integer cents.
4. Add one failure-path test (bad input raises `InvoiceError`).
5. Run the full suite: `python3 -m pytest -q`. Fix anything you broke.
6. Report in one sentence with evidence: "Added X. `pytest -q`: N passed, 0 failed."

Do not edit existing tests to make them pass unless the requirement changed; if it did, say so explicitly.
