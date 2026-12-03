---
name: add-notes
description: Retain confirmed technical decisions, setup knowledge, or runbook updates from the current conversation in the owning repository. Explicit invocation only.
metadata:
  opencode/autoinvoke: "false"
---

# Add repository notes

Retain confirmed technical decisions, setup knowledge, and runbook updates from the current conversation in the owning repository's maintained documentation.

## Steps

1. Identify the repository that owns the technical work from the current session context or the user's explicit argument. If no owning repository can be established, ask the user for the destination before writing.
2. Run `git status --short` in the owning repository before editing. If unrelated uncommitted or untracked changes are already present on the current branch, warn the user before or alongside the edit because workspace turn-end checkpoint hooks on `main` may commit and push all eligible working-tree changes together.
3. Read the owning repository's `AGENTS.md`, `README.md`, relevant folder documentation, and current implementation before recording implementation facts. Follow the current task's checkout or worktree conventions.
4. Extract only confirmed technical decisions, verified setup details, or runbook information from the current conversation. Omit rejected options and temporary debugging noise. Keep proposals, unresolved questions, and verified implementation results distinct.
5. Check the relevant existing documentation before making changes:
   - Skip information already retained. If there is nothing useful and new, make no changes and say so.
   - Update the existing authoritative document (`README.md`, folder `README.md`, `docs/`, or `AGENTS.md`) in place rather than creating a competing file. `add-notes` does not require a new file on every invocation.
   - Only add lasting operating rules to `AGENTS.md`; keep ordinary project decisions in project documentation. Do not promote a one-off preference into a general instruction.
   - Create a separate document only when it serves a distinct useful purpose, following the owning repository's naming conventions.
6. Finish with a brief summary of what was added and clickable Markdown links to the actual saved files. Do not run `git commit`, `git push`, task completion, cloud publication, or native-memory edits yourself; note when a workspace turn-end checkpoint hook is active on `main`.
