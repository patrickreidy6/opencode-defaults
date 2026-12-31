# Project session implementation plan

**Status** — Draft (awaiting review)

**Governing spec** — [One working session per project](../specs/project-session-design.md)

Ship one selectable primary agent through the existing installer. The user selects it once per project session. No new command is needed on subsequent turns. This plan leaves live installations untouched.

## 1. Verify the pinned behavior

Check [baseline.json](../../baseline.json) against `opencode --version` before implementation. Load the built-in OpenCode skill and check the [V2 config](https://opencode.ai/docs/config/), [agents](https://opencode.ai/docs/agents/) and [permissions](https://opencode.ai/docs/permissions/) references. Recheck the following if the pin moves from 2.6.4.

- The [TUI session list](https://github.com/anomalyco/opencode/blob/v2.6.4/packages/tui/src/component/dialog-session-list.tsx#L166-L185) can show pins from other directories. [Pinning is hidden with session tabs](https://github.com/anomalyco/opencode/blob/v2.6.4/packages/tui/src/component/dialog-session-list.tsx#L290-L296). Use the named session in either layout.
- [`--continue`](https://github.com/anomalyco/opencode/blob/v2.6.4/packages/tui/src/app.tsx#L738-L749) follows recency. The pinned CLI's `opencode --help` says `--session` can create an absent ID. Document `/sessions` as the normal path. Use `opencode --session <id>` only for a verified existing parent on the intended server.
- [The subagent tool](https://github.com/anomalyco/opencode/blob/v2.6.4/packages/core/src/tool/plugin/subagent.ts#L21-L68) returns a child ID immediately and supports follow-ups. Use background reports and native waiting when offered. Avoid polling and duplicate dispatch.

## 2. Add the lead and protect existing workflows

Edit [global/opencode.json](../../global/opencode.json) under `agents.project-lead`. Set `mode` to `primary`, add a short description and put the standing instructions in `system`. A nonempty system prompt replaces the provider's base prompt for this agent. Keep it self-contained and scoped to this role. A one-time slash command would leave the role dependent on conversation history.

Use this as the starting prompt, covering the [delegation contract](../specs/project-session-design.md#who-does-what).

> Coordinate this project across requests. Respect user scope, approvals and repository rules. Answer from known context when possible. Delegate investigation to explore and all implementation, testing and integration to general. Never perform the work directly through other tools. Give each child a self-contained brief with ownership, exclusions and checks. Run independent tasks together and serialize overlapping changes. Follow up by child ID. Keep decisions, active assignments and unresolved questions concise. Require paths, results and evidence. For consequential changes ask a fresh child to inspect the combined diff. Resolve gaps before reporting completion. On resume, confirm outstanding work before dispatching again. Surface blockers and choices that need the user.

- Add agent-local V2 deny rules for `edit`, `shell` and Code Mode `execute` on `*`. Leave delegation subject to inherited restrictions. No broad allow rules. Keep direct MCP actions out of the lead's instructions. Test effective access, since plugins, project rules and child permissions are independent. If delegation is blocked, report it without falling back to direct execution.
- Omit `model`, `default_agent` and compaction overrides. Leave `general`, `explore`, `xm-*`, global instructions, commands and client sync unchanged. No automatic XM reviews or worktree creation.
- Add focused coverage to [tests/test_install.py](../../tests/test_install.py) for the new profile, ordered denies, unchanged existing agents and preservation of unrelated local settings on reinstall. [The installer](../../install.py#L103-L137) already merges nested config and [fingerprints the JSON](../../install.py#L256-L265). Reuse the [baseline workflow](../specs/baseline-verification-design.md). Before rollout, check for a local agent with the same name. Dry-run lists the merged file, so inspect conflicting keys separately before installing.

## 3. Verify installation and behavior

Run from the checkout with a fresh temporary destination. On Linux use an equivalent temporary directory and `python3`.

```powershell
$dest = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
uv run --no-project python -m unittest discover -s tests -v
uv run --no-project python install.py --destination $dest --dry-run
uv run --no-project python install.py --destination $dest
uv run --no-project python install.py --destination $dest --check
git diff --check
```

Expect a clean preview, installed profile and matching receipt. Repeat install and check for idempotence. A temporary install alone does not change which config a running server loads. For the following checks, use a disposable OpenCode environment that actually loads that installation, with a committed scratch Git project. Check `/api/agent` at the project's explicit location and inspect the resolved profile before sending prompts. Live turns use provider capacity. Record them separately from offline tests.

| Exercise | Pass condition |
|---|---|
| Select the lead and request two independent investigations, then one change | Separate child IDs, no lead shell or edits, concise findings and a verified change. Review tool history and the resulting diff. |
| Ask for a second change to the same file during the first, then introduce a failing check | One writer at a time. Failure stays visible. The responsible child receives the correction and supplies fresh test evidence. |
| Open a newer scratch session and return to the named parent | Same parent ID, project, selected lead and outstanding decisions. “What needs me?” reports only real blockers or choices. Ordinary Build still works separately. |
| Compact the scratch parent manually with a known open task, then resume | Same ID and role. Reconcile outstanding work before continuing. No duplicated writer, lost constraint or fabricated success. |
| Deny delegation in the scratch project | Lead explains the block and leaves files untouched. |
| Invoke [`/swarm-research --check`](../../README.md#research-swarms) explicitly from the proposed lead | The lead stays selected. The command starts its own `general` coordinator, which runs the six probes one level below it. Keep `execute` denied on the lead. |

The [swarm command](../../global/commands/swarm-research.md) shipped independently. Its [routing checks](../../README.md#swarm-verification-on-2026-12-30) ran from Build. Compatibility with the proposed lead remains untested.

## 4. Document, release and reverse

Add the daily steps and recovery example to [README.md](../../README.md), update the source layout in [AGENTS.md](../../AGENTS.md) and record actual verification in the spec. After verification, archive the plan and repair links in the [index](../README.md) and spec. Publish through the normal defaults workflow. Each workspace receives the update separately.

To leave the workflow, use Build in an ordinary session. For a baseline rollback, revert the implementation commit and reinstall through the receipt-aware updater. Check removal of unchanged managed settings and review retained local changes. Preserve project sessions and their histories.
