---
name: lint-memory
description: Run an explicit, read-only audit of native client memories, workspace docs, indexes, broken Markdown links, and inbox drift against current repository or collection ground truth. Explicit invocation only.
metadata:
  opencode/autoinvoke: "false"
---

# Lint memory and documentation

Perform a strictly read-only health check across native client auto-memories and the active repository or Markdown knowledge base, reporting stale claims, contradictions, trapped rules, broken links, and unindexed active notes without modifying any files.

## Rules

- **Strictly read-only:** Never edit, delete, move, commit, push, or modify native memories, notes, or repository files during this audit. Present concrete findings and recommendations for explicit user follow-up.
- **Ground truth precedence:** Current code, configuration, Git history, and maintained authoritative documents take precedence over native auto-memories, ad-hoc notes, and older summaries.
- **No secrets in output:** Never echo API keys, tokens, credentials, or private raw diagnostics in the audit report.

## Audit Steps

Apply any user-supplied scope argument (for example `claude`, `codex`, `links`, `index`, `repo`, or `all`). When no scope is given, run all applicable checks for the active workspace and host.

1. **Establish ground truth:** Inspect the active workspace's `AGENTS.md`, `README.md`, structure or filing guide (if any), recent `git log -n 10 --oneline` (when inside a Git repository), and active hook or client configuration relevant to the workspace.
2. **Audit native client auto-memories for staleness and contradictions:** Check client memory stores present on this host that apply to the active workspace or user profile, including:
   - Claude Code project memories under `~/.claude/projects/*/memory/` (matching the active workspace, or all projects when auditing broadly)
   - Codex global memory synopsis and ad-hoc notes under `~/.codex/memories_v2/memory_summary.md` and `~/.codex/memories_v2/extensions/ad_hoc/notes/`
   - OpenCode memory directories under `~/.local/share/opencode/memory/`
   Flag any memory claim superseded by newer commits, changed tooling or hooks, completed migrations, or contradicting authoritative workspace docs.
3. **Identify trapped durable rules and cross-client gaps:** Flag lasting user preferences, decision styles, or architectural facts trapped in a single client's auto-memory or ad-hoc note that belong in the owning repository's `AGENTS.md`/docs or global shared instructions, and flag ad-hoc notes already recorded in authoritative docs as candidates to retire.
4. **Check broken Markdown links and navigation drift:** Scan active entry points (`AGENTS.md`, `README.md`, `docs/README.md`, `index.md`, or any structure guide or notes index referenced by `AGENTS.md`) for broken relative file links, missing local targets, or stale paths. Exclude explicitly archived or historical migration snapshot folders unless the user asks to include them.
5. **Check unindexed active notes, duplicates, and inbox buildup:** Where the workspace maintains an explicit index (such as `docs/README.md`, `README.md`, or a notes `index.md`), check active Markdown notes (`docs/`, `runbooks/`, `notes/current/`, and similar active folders) for unindexed active pages, competing duplicate docs covering the same topic, or unfiled items sitting in `inbox/`.

## Output Format

Group findings concisely with clickable Markdown links to exact file paths and line numbers:

1. **Stale or Contradictory Memories** — file, stale claim, verified current truth, and recommended delete or edit.
2. **Promote to Durable Docs** — trapped single-client rule and recommended owning destination.
3. **Broken Links, Unindexed Notes, and Inbox Drift** — exact path and recommended fix.
4. **Clean Checks** — one-line confirmation of areas checked with zero issues.

Close by reminding the user that no files were changed and asking which fixes they want applied.
