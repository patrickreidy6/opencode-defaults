# One working session per project

**Draft for review** · [Implementation plan](../plans/2026-12-30-project-session.md)

Keep one conversation where the user can give a project new work, change direction and ask what needs review. Delegate repository work to short-lived child sessions. The parent should still be useful after weeks of work, even when older messages have been summarized.

The requested structure comes from Dax's [one session per project](https://x.com/thdxr/status/2110898321976164393) and [pinned session example](https://x.com/thdxr/status/2112196633463046289). The proposed OpenCode settings below are our design choices. No model, provider or reasoning setting changes.

## Daily use

1. Open the project's usual checkout on its usual OpenCode server. In a top-level session select `project-lead` with `/agents`. Give it a recognizable title such as `Project · website`. Pin it if the UI offers that action.
2. Return to that same session through [`/sessions`](https://opencode.ai/docs/cli/tui/). Check the directory, server and selected agent. If two sessions look alike, verify the session ID before continuing. A second client on the same server should open the same conversation. Separate servers have separate histories.
3. Give it ordinary requests. Ask “What needs me?” to see decisions, blockers and work ready for review. Ask “What's running?” for active assignments and their last confirmed state. Status questions should use existing evidence when sufficient and never start new implementation.

One session is the user's chosen home for the project. OpenCode can still open other sessions for scratch work, Build, Plan or explicit cross-model commands. A title or pin helps find the session. It does not enforce uniqueness or route new conversations. No launcher, session registry, plugin or automatic session creation is required.

## Who does what

| Role | Responsibility |
|---|---|
| `project-lead` | Understand requests, retain decisions, divide the work, resolve dependencies, challenge results and report to the user. Delegate even a single implementation task. Answer conversation-only questions directly. |
| `explore` | Investigate a narrow question or inspect a change without modifying the checkout. Return relevant paths, line references and uncertainties. |
| `general` | Carry out a scoped change, run checks, or integrate completed work when authorized. Report the actual result and evidence. |

Each new child starts with fresh context. Give it the objective, relevant decisions and constraints, checkout, ownership, exclusions, acceptance checks and what to return. Pass along applicable user and repository instructions. Reuse the same child by ID for a correction to its task. Start a fresh child for unrelated work. Workers should finish their own task without further delegation.

Run independent work concurrently. Separate conversations still share files. Serialize changes to overlapping files, shared generated output and Git operations. Assign one owner to verify the combined result and handle any authorized commit or publication. Preserve unrelated edits. If scope changes mid-task, redirect the affected child and confirm its state before reassigning work.

Require a short report with the outcome, changed paths or revision, checks actually run and results, remaining risks and any decision needed. Keep full logs and broad searches in the children. For consequential work, have a fresh child inspect the combined diff against the request. Reconcile findings before declaring success. A child going idle, failing or returning a summary alone does not prove completion.

## Continuity and recovery

Keep the latest decisions, active tasks and child IDs, verified results and open questions in concise progress updates. Use existing plans, issue references and commits for durable facts. Avoid a second project journal or a file containing local session IDs.

Keep [automatic compaction](https://opencode.ai/docs/compaction/) at its existing setting. The goal is continuity of the session, not unlimited verbatim context. Disabling it globally would also affect workers and can leave a full conversation unable to proceed. Delegation reduces what enters the parent but cannot guarantee zero compactions.

After compaction, interruption or an unexpected checkout change, reconcile open assignments with current child status and repository evidence before sending another writer. [Checkpointed child information](https://github.com/anomalyco/opencode/blob/v2.6.4/packages/core/src/session/compaction-subagents.ts#L13-L34) is bounded and can be stale. If ownership is unclear, pause overlapping writes and report what needs resolving. If the parent is lost, explicitly choose a replacement and rebuild from verified work. Never silently pick the newest session.

## Scope of the change

Offer the lead as a selectable OpenCode primary agent. Keep the ordinary default agent, built-in workers, shared client guidance, existing approvals and [opt-in XM workflow](cross-model-workflow-design.md) intact. Use a separate session for commands that switch primary agents or require a fresh Build handoff. Agent selection and permission rules guide the workflow. They provide no filesystem isolation between workers.
