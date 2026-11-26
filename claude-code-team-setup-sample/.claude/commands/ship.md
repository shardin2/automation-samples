---
description: Run tests, summarize the diff, and prepare a PR description (does not push)
allowed-tools: Bash(python3 -m pytest:*), Bash(git status), Bash(git diff:*), Bash(git log:*)
---
1. Run `python3 -m pytest -q`. If anything fails, stop and report; do not continue.
2. Run `git status` and `git diff --stat main...HEAD`.
3. Using the release-notes skill, draft a PR title and description.
4. Print the draft. Do NOT commit, push, or open the PR; the human does that after reading it.
