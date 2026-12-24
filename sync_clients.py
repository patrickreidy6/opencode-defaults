#!/usr/bin/env python3
"""Sync shared skills and universal guidance to Codex, Claude Code, and Antigravity."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE_START = "<!-- shared-client-guidance -->"
SOURCE_END = "<!-- end-shared-client-guidance -->"
MANAGED_START = "<!-- opencode-defaults shared guidance -->"
MANAGED_END = "<!-- end opencode-defaults shared guidance -->"

SHARED_SKILLS: tuple[dict[str, object], ...] = (
    {
        "name": "add-notes",
        "display_name": "Add Repository Notes",
        "short_description": "Publish session notes in each affected repository",
        "default_prompt": "Use $add-notes to record relevant notes from this session in each affected repository and publish according to its workflow.",
        "command_description": "Record and publish relevant session notes in each affected repository according to its workflow.",
    },
    {
        "name": "lint-memory",
        "display_name": "Lint Memory and Docs",
        "short_description": "Audit memories, links, and indexes; auto-apply safe cleanups",
        "default_prompt": "Use $lint-memory to audit native client memories, broken links, indexes, and inbox drift (auto-applying safe Tier 1 cleanups unless report or dry-run is passed).",
        "command_description": "Audit native client memories, broken links, indexes, and inbox drift (auto-applies safe Tier 1 cleanups; pass report or dry-run for read-only).",
    },
    {
        "name": "repo-gardener",
        "command_description": "Review stale instructions, obsolete workflows and duplication. Read-only by default.",
        "files": ("scripts/scan.py", "agents/openai.yaml", "SKILL.md"),
    },
    {
        "name": "blood",
        "command_description": "Write, test and ship Blood code, or decode Blood diagnostics (v0.0.21).",
        "files": (
            "LICENSE.md",
            "SKILL.md",
            "agents/openai.yaml",
            "references/errors.md",
            "references/language.md",
            "references/traps.md",
        ),
    },
)


class SyncError(Exception):
    """A client-sync operation could not proceed safely."""


def extract_shared_guidance(repo_root: Path) -> str:
    text = (repo_root / "global" / "AGENTS.md").read_text(encoding="utf-8")
    if text.count(SOURCE_START) != 1 or text.count(SOURCE_END) != 1:
        raise SyncError("global/AGENTS.md is missing unique shared-client-guidance markers")
    start_idx = text.index(SOURCE_START)
    end_idx = text.index(SOURCE_END)
    if end_idx < start_idx:
        raise SyncError("global/AGENTS.md has inverted shared-client-guidance markers")
    body = text[start_idx + len(SOURCE_START):end_idx].strip()
    if not body:
        raise SyncError("global/AGENTS.md shared-client-guidance block is empty")
    return body


def with_managed_block(previous: bytes | None, body: str) -> bytes:
    text = (previous or b"").decode("utf-8")
    newline = "\r\n" if "\r\n" in text else "\n"
    normalized_body = body.replace("\r\n", "\n").replace("\n", newline)
    block = newline.join((MANAGED_START, normalized_body, MANAGED_END))
    if MANAGED_START in text or MANAGED_END in text:
        if (
            text.count(MANAGED_START) != 1
            or text.count(MANAGED_END) != 1
            or text.index(MANAGED_END) < text.index(MANAGED_START)
        ):
            raise SyncError("invalid managed shared guidance block in existing instructions")
        before, _, rest = text.partition(MANAGED_START)
        _, _, after = rest.partition(MANAGED_END)
        return (before + block + after).encode("utf-8")
    separator = "" if not text else (newline if text.endswith(newline) else newline * 2)
    return (text + separator + block + newline).encode("utf-8")


def render_openai_yaml(spec: dict[str, str]) -> bytes:
    return (
        "interface:\n"
        f'  display_name: "{spec["display_name"]}"\n'
        f'  short_description: "{spec["short_description"]}"\n'
        f'  default_prompt: "{spec["default_prompt"]}"\n'
        "policy:\n"
        "  allow_implicit_invocation: false\n"
    ).encode("utf-8")


def render_manual_entry(spec: dict[str, str]) -> bytes:
    name = spec["name"]
    return (
        "---\n"
        f"name: {name}\n"
        f'description: {spec["command_description"]}\n'
        "disable-model-invocation: true\n"
        f"allowed-tools: Read(~/.agents/skills/{name}/SKILL.md)\n"
        "---\n\n"
        f"Read `~/.agents/skills/{name}/SKILL.md` (resolving `~` to the active user's home directory) "
        "and follow its steps for this conversation. Apply any scope the user supplied. "
        "If required guidance is inaccessible, identify the file before acting.\n"
    ).encode("utf-8")


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, raw = tempfile.mkstemp(dir=path.parent, prefix=".sync-clients-")
    tmp = Path(raw)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        if path.exists():
            shutil.copymode(path, tmp)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def plan_files(repo_root: Path, home: Path) -> dict[Path, bytes]:
    guidance = extract_shared_guidance(repo_root)
    planned: dict[Path, bytes] = {}

    for spec in SHARED_SKILLS:
        name = str(spec["name"])
        source = repo_root / ".opencode" / "skills" / name
        target = home / ".agents" / "skills" / name
        files = tuple(spec.get("files", ("SKILL.md",)))
        for rel in files:
            if not (source / rel).is_file():
                raise SyncError(f"missing skill source: {source / rel}")
            planned[target / rel] = (source / rel).read_bytes()
        if "agents/openai.yaml" not in files:
            planned[target / "agents/openai.yaml"] = render_openai_yaml(spec)

        entry_bytes = render_manual_entry(spec)
        planned[home / ".claude" / "commands" / f"{name}.md"] = entry_bytes
        planned[home / ".gemini" / "antigravity-cli" / "skills" / name / "SKILL.md"] = entry_bytes

    for rel in (Path(".codex/AGENTS.md"), Path(".claude/CLAUDE.md")):
        target = home / rel
        previous = target.read_bytes() if target.is_file() else None
        planned[target] = with_managed_block(previous, guidance)

    planned[home / ".gemini" / "config" / "rules" / "shared-defaults.md"] = with_managed_block(None, guidance)
    return planned


def ensure_safe_target(home: Path, target: Path) -> None:
    resolved_home = home.resolve()
    rel = target.relative_to(home)
    current = home
    for part in rel.parts:
        current = current / part
        if current.is_symlink() or (hasattr(current, "is_junction") and current.is_junction()):
            raise SyncError(f"refusing to write through link: {current}")
    if target.exists() and not target.is_file():
        raise SyncError(f"expected regular file target: {target}")
    if not target.parent.resolve().is_relative_to(resolved_home) and target.parent.exists():
        raise SyncError(f"target escapes home directory: {target}")


def sync(repo_root: Path, home: Path, *, dry_run: bool = False, check: bool = False) -> list[str]:
    home = home.expanduser().resolve()
    planned = plan_files(repo_root, home)
    changed: list[str] = []
    for target, desired in planned.items():
        ensure_safe_target(home, target)
        current = target.read_bytes() if target.is_file() else None
        if current != desired:
            changed.append(target.relative_to(home).as_posix())
            if not dry_run and not check:
                atomic_write(target, desired)
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=None, help="Target user home directory (defaults to ~).")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Preview changes without modifying files.")
    mode.add_argument("--check", action="store_true", help="Exit 0 if all synced client files match, 1 on drift.")
    args = parser.parse_args(argv)

    repo_root = Path(__file__).resolve().parent
    home = args.home.expanduser().resolve() if args.home else Path.home().resolve()
    try:
        changed = sync(repo_root, home, dry_run=args.dry_run, check=args.check)
    except (SyncError, OSError, UnicodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.check:
        if changed:
            for rel in changed:
                print(f"DRIFT {rel}")
            return 1
        print("OK all synced client files match")
        return 0

    prefix = "[dry-run] Would update " if args.dry_run else "Updated "
    if changed:
        for rel in changed:
            print(f"{prefix}{rel}")
    else:
        print("All synced client files already up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
