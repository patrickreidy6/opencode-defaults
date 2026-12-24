import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import sync_clients

REPO_ROOT = Path(__file__).resolve().parent.parent


class SyncClientsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.home = Path(self._tmp.name) / "home"
        self.home.mkdir()

    def test_dry_run_makes_no_writes_and_apply_is_idempotent(self) -> None:
        planned = sync_clients.sync(REPO_ROOT, self.home, dry_run=True)
        self.assertGreaterEqual(len(planned), 11)
        self.assertEqual(list(self.home.iterdir()), [])

        applied = sync_clients.sync(REPO_ROOT, self.home)
        self.assertEqual(applied, planned)
        self.assertEqual(sync_clients.sync(REPO_ROOT, self.home, check=True), [])

        for name in ("add-notes", "lint-memory"):
            self.assertTrue((self.home / ".agents/skills" / name / "SKILL.md").is_file())
            self.assertIn(
                "allow_implicit_invocation: false",
                (self.home / ".agents/skills" / name / "agents/openai.yaml").read_text(encoding="utf-8"),
            )
            claude_entry = (self.home / ".claude/commands" / f"{name}.md").read_text(encoding="utf-8")
            agy_entry = (self.home / ".gemini/antigravity-cli/skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("disable-model-invocation: true", claude_entry)
            self.assertEqual(claude_entry, agy_entry)
            self.assertNotIn("C:/Users/", claude_entry)

    def test_gardener_uses_committed_files_and_keeps_all_findings(self) -> None:
        sync_clients.sync(REPO_ROOT, self.home)
        skill = self.home / ".agents/skills/repo-gardener"
        source = REPO_ROOT / ".opencode/skills/repo-gardener"
        for rel in ("SKILL.md", "agents/openai.yaml", "scripts/scan.py"):
            self.assertEqual((skill / rel).read_bytes(), (source / rel).read_bytes())
        for entry in (".claude/commands/repo-gardener.md", ".gemini/antigravity-cli/skills/repo-gardener/SKILL.md"):
            self.assertIn("~/.agents/skills/repo-gardener/SKILL.md", (self.home / entry).read_text(encoding="utf-8"))

        repo = self.home / "example"
        repo.mkdir()
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

        def git(*args):
            subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True)

        git("init", "--quiet", "--template=")
        for group in range(5):
            for copy in range(6):
                (repo / f"{group}-{copy}.md").write_text(f"Group {group}\n" * 12, encoding="utf-8")
        git("add", ".")
        git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "--no-gpg-sign", "-m", "Fixture")
        (repo / "0-0.md").write_text("Local edit", encoding="utf-8")
        scan = [sys.executable, "-I", "-B", str(skill / "scripts/scan.py"), "."]
        summary = json.loads(subprocess.check_output([*scan, "--summary"], cwd=repo))
        self.assertEqual(summary["counts"], {"file": 5})
        self.assertNotIn("sample", summary)
        result = json.loads(subprocess.check_output([*scan, "--category", "file"], cwd=repo))
        self.assertEqual([len(group[1:]) for group in result["sample"]["file"]], [6] * 5)
        self.assertEqual((repo / "0-0.md").read_text(encoding="utf-8"), "Local edit")

    def test_blood_skill_syncs_references_and_license(self) -> None:
        sync_clients.sync(REPO_ROOT, self.home)
        skill = self.home / ".agents/skills/blood"
        source = REPO_ROOT / ".opencode/skills/blood"
        for rel in (
            "SKILL.md",
            "LICENSE.md",
            "agents/openai.yaml",
            "references/language.md",
            "references/traps.md",
            "references/errors.md",
        ):
            self.assertEqual((skill / rel).read_bytes(), (source / rel).read_bytes())
        for entry in (".claude/commands/blood.md", ".gemini/antigravity-cli/skills/blood/SKILL.md"):
            self.assertIn("~/.agents/skills/blood/SKILL.md", (self.home / entry).read_text(encoding="utf-8"))

    def test_preserves_existing_git_workflow_block_and_shared_harness_skill(self) -> None:
        git_block = "<!-- ops-infra git workflow -->\n## Git workflow\nKeep me.\n<!-- end ops-infra git workflow -->\n"
        (self.home / ".codex").mkdir()
        (self.home / ".claude").mkdir()
        (self.home / ".codex/AGENTS.md").write_text(git_block, encoding="utf-8")
        (self.home / ".claude/CLAUDE.md").write_text(git_block, encoding="utf-8")

        shared_dir = self.home / ".agents/skills/shared-harness-update"
        shared_dir.mkdir(parents=True)
        sentinel = shared_dir / "SKILL.md"
        sentinel.write_text("existing shared-harness-update\n", encoding="utf-8")

        sync_clients.sync(REPO_ROOT, self.home)

        for rel in (".codex/AGENTS.md", ".claude/CLAUDE.md"):
            content = (self.home / rel).read_text(encoding="utf-8")
            self.assertIn("<!-- ops-infra git workflow -->", content)
            self.assertIn("Keep me.", content)
            self.assertIn(sync_clients.MANAGED_START, content)
            self.assertIn("Treat native client auto-memories as unverified leads", content)
            self.assertNotIn("## OpenCode Harness", content)

        agy_rule = (self.home / ".gemini/config/rules/shared-defaults.md").read_text(encoding="utf-8")
        self.assertIn(sync_clients.MANAGED_START, agy_rule)
        self.assertNotIn("## OpenCode Harness", agy_rule)
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "existing shared-harness-update\n")

    def test_replaces_hard_link_with_independent_regular_file(self) -> None:
        claude_path = self.home / ".claude/commands/add-notes.md"
        agy_path = self.home / ".gemini/antigravity-cli/skills/add-notes/SKILL.md"
        claude_path.parent.mkdir(parents=True)
        agy_path.parent.mkdir(parents=True)
        claude_path.write_text("old linked content\n", encoding="utf-8")
        try:
            os.link(claude_path, agy_path)
        except OSError:
            self.skipTest("Hard links unavailable on this filesystem")
        self.assertTrue(os.path.samefile(claude_path, agy_path))

        sync_clients.sync(REPO_ROOT, self.home)
        self.assertFalse(os.path.samefile(claude_path, agy_path))
        self.assertEqual(claude_path.read_bytes(), agy_path.read_bytes())

    def test_refuses_symlink_target(self) -> None:
        outside = self.home.parent / "outside.md"
        outside.write_text("do not overwrite\n", encoding="utf-8")
        target = self.home / ".codex/AGENTS.md"
        target.parent.mkdir(parents=True)
        try:
            target.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable")

        with self.assertRaises(sync_clients.SyncError):
            sync_clients.sync(REPO_ROOT, self.home)
        self.assertEqual(outside.read_text(encoding="utf-8"), "do not overwrite\n")

    def test_shared_harness_apply_update_syncs_clients_when_requested(self) -> None:
        import contextlib
        import io
        from unittest import mock
        import install
        import shared_harness

        dest = self.home / ".config/opencode"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(install.run_install(REPO_ROOT, dest, dry_run=False), 0)
        pinned = install.load_baseline(REPO_ROOT)
        output = io.StringIO()
        with (
            contextlib.redirect_stdout(output),
            mock.patch.object(install, "probe_opencode_version", return_value=("ok", pinned)),
            mock.patch.object(shared_harness, "run_opencode", return_value=None),
        ):
            self.assertEqual(shared_harness.apply_update(REPO_ROOT, dest, sync_clients_home=self.home), 0)
        self.assertIn("Synced", output.getvalue())
        self.assertEqual(sync_clients.sync(REPO_ROOT, self.home, check=True), [])


if __name__ == "__main__":
    unittest.main()
