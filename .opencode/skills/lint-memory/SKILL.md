---
name: lint-memory
description: Audit native client memories, workspace docs, indexes, broken Markdown links, and inbox drift against current ground truth; auto-applies safe Tier 1 cleanups by default, or runs read-only when given "report" or "dry-run". Explicit invocation only.
metadata:
  opencode/autoinvoke: "false"
---

# Lint memory and documentation

Audit native client auto-memories and the active repository or Markdown knowledge base against verified ground truth, automatically applying safe mechanical Tier 1 cleanups by default while gating all Tier 2 judgment calls for explicit user approval.

## Mode & Safety Boundaries

- **Default mode (audit + Tier 1 auto-fix):** Inspect everything below, auto-apply only **Tier 1** safe cleanups, and report every applied edit alongside any **Tier 2** items requiring user decisions.
- **Read-only mode (`report` or `dry-run`):** If the user passes `report` or `dry-run`, make zero file edits and list both Tier 1 and Tier 2 findings as recommendations.
- **Ground truth precedence:** Current code, configuration, Git history, and maintained authoritative documents take precedence over native auto-memories, ad-hoc notes, and older summaries.
- **No secrets in output:** Never echo API keys, tokens, credentials, or private raw diagnostics.

### Tier 1 — Safe to auto-apply (default mode)

1. **Superseded native client auto-memories:** Remove or narrowly update entries under `~/.claude/projects/*/memory/` (and keep its `MEMORY.md` index aligned) when contradicted by current code, Git history, or active hooks/config. When a topic file mixes valid rules with one outdated sentence, update only the outdated sentence instead of deleting the whole file.
2. **Redundant ad-hoc notes:** Retire notes under `~/.codex/memories_v2/extensions/ad_hoc/notes/` only when the decision is already confirmed (not merely proposed) and recorded in the owning repository's authoritative documentation.
3. **Unambiguous broken relative Markdown links:** Repair a broken relative link in an active entry point or doc only when exactly one matching renamed or moved target exists in the workspace. Before editing any file inside a Git repository, run `git status --short`: if unrelated uncommitted or untracked changes already exist on the current branch, **do not edit repo files** (defer the link fix to Tier 2 and warn why, so workspace turn-end autocommit hooks on `main` never sweep unrelated edits).
4. **Missing navigation index links:** Where the workspace maintains an explicit notes index (such as `index.md`), add missing relative links for active standalone notes (for example under `notes/current/`). Keep index edits append-only and never alter substantive note text or protected main/task notes.

### Tier 2 — Always report and ask (never auto-apply)

- Promoting trapped single-client rules into `<repo>/AGENTS.md` or shared global defaults.
- Editing or deleting substantive personal or project notes, protected main/task notes, or choosing subject folders for `inbox/` items.
- Resolving ambiguous contradictions between two maintained documents or broken links with zero or multiple candidate targets.
- Editing client-managed synopsis caches directly (such as `~/.codex/memories_v2/memory_summary.md`).

## Audit Steps

Apply any user-supplied scope or mode argument (for example `report`, `dry-run`, `claude`, `codex`, `links`, `index`, `repo`, or `all`).

1. **Establish ground truth:** Inspect the active workspace's `AGENTS.md`, `README.md`, structure or filing guide (if any), recent `git log -n 10 --oneline` (in Git repos), and active hook or client configuration relevant to the workspace.
2. **Audit native client auto-memories:** Check client memory stores present on this host that apply to the active workspace or user profile (`~/.claude/projects/*/memory/`, `~/.codex/memories_v2/memory_summary.md` and `extensions/ad_hoc/notes/`, `~/.local/share/opencode/memory/`). Apply Tier 1 cleanups to clearly superseded Claude memories and confirmed-in-repo ad-hoc notes (skip edits in `report`/`dry-run` mode).
3. **Identify trapped durable rules:** Flag lasting preferences, decision conventions, or architectural facts trapped in a single client's auto-memory or ad-hoc note as Tier 2 promotion candidates.
4. **Check broken Markdown links and navigation drift:** Scan active entry points (`AGENTS.md`, `README.md`, `docs/README.md`, `index.md`, or any structure guide or notes index referenced by `AGENTS.md`) for broken relative file links, skipping explicitly archived or historical migration snapshot folders unless requested. Auto-fix unambiguous Tier 1 link repairs only after passing the dirty-tree preflight.
5. **Check unindexed active notes, duplicates, and inbox buildup:** Compare maintained index files against active Markdown notes (`docs/`, `runbooks/`, `notes/current/`, and similar active folders). Auto-add missing Tier 1 index links where unambiguous; report duplicates and `inbox/` items under Tier 2.

## Output Format

Group results concisely with clickable Markdown links to exact file paths and line numbers:

1. **Applied Cleanups (Tier 1)** — exact files edited or deleted and why (or "Planned Tier 1 Cleanups" in `report`/`dry-run` mode). Note if a workspace turn-end checkpoint hook is active on `main` when repo files were edited.
2. **Needs Your Decision (Tier 2)** — trapped rules to promote, ambiguous contradictions/links, `inbox/` items, or deferred repo fixes (dirty working tree).
3. **Clean Checks** — one-line confirmation of areas checked with zero issues.
