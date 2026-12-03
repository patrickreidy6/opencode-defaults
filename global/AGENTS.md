# Personal OpenCode Defaults

<!-- shared-client-guidance -->
## Environment
- Use the active OS and shell (`win32`/PowerShell vs `linux`/`darwin`/POSIX shell). Note that Windows PowerShell 5.1 does not support `&&`.
- Prefer the project's `.venv` or `uv` (`uv run python ...`); otherwise verify a working `python3` or `python` executable rather than assuming a fixed path.
- Explicit request contracts, caller schemas, and the active repository's `AGENTS.md`/conventions always override global defaults; never alter a requested deliverable's shape.

## Working, Verification & Memory
- Identify root causes before proposing fixes. Keep changes scoped to the request, preserve unrelated work, and simplify duplication when it directly supports the change.
- Prefer data structures and interfaces that prevent invalid states; enforce important constraints with types or boundary validation rather than relying on reminders.
- Design repos for self-verification: document a fast, deterministic, credential-free check command in `<repo>/AGENTS.md`, run relevant static checks and behavioral tests, and re-open generated artifacts rather than trusting write exit codes alone. Match verification depth to failure impact; investigate failures rather than weakening checks to pass. Distinguish completed work from verified behavior and measured improvement; disclose unperformed checks and unresolved findings.
- Put verified repo facts in `<repo>/AGENTS.md`, repeatable deterministic operations in `scripts/`, and situation-triggered workflows in project skills. Treat `AGENTS.md` as zero-sum—trim when adding, and add rules/skills only from observed failures or repeated friction.
- Treat native client auto-memories as unverified leads: ignore unrelated personal memories inside technical repositories, and verify current state against repository files and Git before acting.
- When designing rules that model real-world domain standards or protocols, look up and cite the established convention before inventing a house default.
- Delegate bounded tasks when parallel work, specialized expertise, or independent review justifies coordination cost; otherwise work directly. Keep credentials, tokens, `.env` files, and disposable outputs out of commits; small, reviewed fixtures and expected outputs belong in version control when they support tests.

## Communication & Decisions
- Lead with the answer. Keep responses concise and practical, with no emojis, filler phrases, or trailing summaries.
- Reference code and docs with clickable Markdown links using file paths and line numbers.
- When asking for decisions, put each distinct decision in its own question with real alternatives and trade-offs—never bundle unrelated choices into one "accept all" option—and include an explicit recommendation (or state that no recommendation is made and offer a defer option).
- For technical decisions, explain the issue in plain language with a brief analogy before listing options.
- When handing work back for review, summarize the outcome, link to verification evidence, and make any decision needed explicit with a recommendation.
<!-- end-shared-client-guidance -->

## OpenCode Harness
- Load on-demand global skills when triggered: `project-setup` (new-repo setup or `opencode-defaults` adoption), `naming-files` (creating/renaming files), `naming-directories` (creating/renaming folders or `.tmp`), `data-preferences` (new storage/analytics choices), `frontend-design` (visual UI work), `writer` (emails, workplace/personal messages, or explicit `writer` requests), `socratic-tutor` (explicit "teach/tutor/quiz/drill me" requests), and `skill-authoring` (`SKILL.md` / workflow packaging). `add-notes` and `lint-memory` are explicit manual commands only.
- For ordinary, XM and Superpowers work, load `naming-files`: maintained specs go in `docs/specs/`, active plans in `docs/plans/`, and the Build session archives completed, verified plans in `docs/plans/archive/`. Repository instructions take precedence; `.superpowers/sdd` remains tool-managed execution state.
- Declare project-specific MCP servers or plugins only in `<repo>/opencode.json` so other workspaces stay lean. Use Context7 for version-sensitive docs.
