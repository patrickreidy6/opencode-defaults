# OpenCode Defaults (`opencode-defaults`)

This repository maintains personal global OpenCode V2 defaults across Windows workstations, Linux hosts, and Docker workspace containers. It is not an application runtime dependency.

## Opstone work

Opstone is the wider project. Design features for the Opstone app (Opstone Rune app), built on [Anomaly's open-source Rune framework](https://github.com/anomalyco/rune). Break each Opstone idea into engineering tasks for research, planning and implementation.

A vertical is an agent-led actor or a rule-based system. Route all simulation trials (Rune runs), live or offline, through the app. Playback reads evidence. A retry recovers the same submission without duplicating it. A re-run starts a new trial and can incur new charges.

Use the shared infrastructure for AI capacity, available inference and model provider connections. Read stored observations by default. Refresh explicitly for newer readings. Keep checks and scheduling shared. Avoid manual browser lookups and separate polling.

## Source Layout
- `global/opencode.json`: portable V2 defaults; Astra default/general/explore, Sol title, and `/xm-*` agent permissions. Merged into `~/.config/opencode/opencode.json` (or `$XDG_CONFIG_HOME/opencode/opencode.json`).
- `baseline.json`: pinned OpenCode CLI version, also part of the baseline fingerprint.
- `global/commands/*.md`: research, cross-model, drift, update and maintenance commands installed under global `commands/`. Test the swarm script offline with `node tests/swarm-research.mjs`. [Live routing check](README.md#research-swarms).
- `.opencode/commands/publish-opencode-version.md` and `publish_opencode_version.py`: authoring-checkout command that publishes the installed CLI pin to public `main`. `pin_automation.py` sets up the OpenCode automation that runs it on a schedule.
- `global/AGENTS.md`: OS-neutral global rules installed as `AGENTS.md`. Machine-specific instructions belong in `~/.config/opencode/AGENTS.local.md` (loaded via `instructions` when present). This root file holds repository maintenance guidance.
- `.opencode/skills/`: [shared skills](README.md#what-is-included) installed under global `skills/`. For repository cleanup use `repo-gardener`. Keep its scanner with the skill in both installer and client sync.
- `install.py` (`install.ps1` / `install.sh`): stdlib bootstrap, receipts, backups and offline verification; tested under `tests/`. `shared_harness.py` powers receive-only `/shared-harness-drift` and `/shared-harness-update` using a clean public-main cache at `~/.local/share/opencode-defaults`, and invokes `sync_clients.py` to keep Codex, Claude Code, and Antigravity aligned without hard links.
- When receiving published OpenCode defaults from a Codex workspace, use `$shared-harness-update`. Its [Codex skill](codex/skills/shared-harness-update/SKILL.md) calls the same updater.

## Maintenance
- Load the built-in `opencode` skill and consult <https://opencode.ai/v2/docs/config> before changing OpenCode configuration.
- Load `skill-authoring` and check <https://agentskills.io/specification> when adding or editing skills. Keep `global/AGENTS.md` short and OS-neutral; package detailed domain defaults as progressive-disclosure skills instead.
- Preserve upstream skill licenses and attribution. Keep project-specific MCP servers, plugins, and domain skills inside their owning project repo (`<repo>/opencode.json` and `<repo>/.opencode/skills/`).
- Preview and deploy:
  - Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File ./install.ps1 -WhatIf` then `powershell -NoProfile -ExecutionPolicy Bypass -File ./install.ps1` (or `uv run --no-project python ./install.py`)
  - Linux / Docker: `sh ./install.sh --dry-run` then `sh ./install.sh` (or `python3 ./install.py`)
- Run `uv run --no-project python -m unittest discover -s tests -v` (or `python3 -m unittest discover -s tests -v`) and run install, then `--check`, against an isolated `--destination` after installer edits.
- Validate changed skills with `uv run --no-project --with "git+https://github.com/agentskills/agentskills.git#subdirectory=skills-ref" python -m skills_ref.cli validate .opencode/skills/<name>`.
- Never commit credentials, OAuth tokens, `.env` files, or install backups.

Keep business-project briefs, research inventories and commercial planning in their owning private repositories, not this public defaults repository.
