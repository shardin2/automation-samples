---
name: release-notes
description: Use when asked to write release notes, a changelog entry, or a PR description from recent commits.
---
# Release notes

1. Collect changes: `git log --oneline <last-tag>..HEAD` and `git diff --stat <last-tag>..HEAD`.
2. Group into Added / Changed / Fixed / Removed. One line each, user-facing wording, no commit hashes.
3. Call out anything breaking at the top under **Breaking**, with the migration step.
4. Output Markdown ready to paste into `CHANGELOG.md`. Do not invent changes that are not in the log.
