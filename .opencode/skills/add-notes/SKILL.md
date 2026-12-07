---
name: add-notes
description: Record durable technical notes from the session in each affected repository and publish according to its workflow. Explicit invocation only.
metadata:
  opencode/autoinvoke: "false"
---

# Add repository notes

1. **Find the notes and their owners.** Honor any scope the user supplied. Review decisions, edits, tests, and agreed handoffs across the full session. For each durable note, identify the repository that owns it and any other repository whose maintainer needs to act on it. An owner can qualify even if the session changed no files there. Skip repositories mentioned only for reference. Keep personal filing and native memory in their own workflows.
2. **Check each destination before writing.** Locate the appropriate checkout or worktree, run `git status --short --branch`, and read its `AGENTS.md`, README, and relevant documentation. Verify implementation and setup claims against the owning source. If ownership or access is unclear for one note, continue with the others and identify what needs clarification.
3. **Record what each maintainer needs.** Update the authoritative document in place. In another affected repository, record the local consequence or agreed next step and link to the owning source when appropriate for that repository's audience. Distinguish agreed work from implemented and verified results. Skip facts already documented. Reserve `AGENTS.md` for lasting operating rules. Create a file only when the note has a distinct purpose and no existing document fits.
4. **Publish each repository's notes through its normal workflow.** Review the diff and run the relevant documentation checks. Where routine publication is authorized, commit and publish just the intended notes to the designated destination. Honor local-only checkpoints. Check for unrelated edits, staged changes, and outgoing commits. If a hook could sweep up unrelated work, flag it before editing. Use an isolated checkout when the workflow allows it, or leave that destination pending if the notes cannot be published separately. Preserve existing drafts and their worktrees.
5. **Verify and report per repository.** Check that the destination revision contains the intended notes before reporting them as published. A local commit, an open review, or an expected turn-end hook can still be pending. Link to the saved files and identify what was published (with revision), saved locally, already documented, or blocked. For pending work, state the destination and the remaining step.
