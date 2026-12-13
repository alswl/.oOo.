"""Regression checks for the installer and archive restoration."""

import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]


class DotfilesTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.home = self.root / "home"
        self.home.mkdir()
        template = self.root / "empty-template"
        template.mkdir()
        self.env = {
            **os.environ,
            "HOME": str(self.home),
            "CODEX_HOME": str(self.home / ".codex"),
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_TEMPLATE_DIR": str(template),
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
        }

    def command(self, *args, check=True):
        result = subprocess.run(args, env=self.env, text=True, capture_output=True)
        if check:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    @staticmethod
    def write(path, content="example\n"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def installer_fixture(self):
        checkout = self.root / "checkout"
        self.command("git", "init", "-q", checkout)
        installer = checkout / ".local/bin/oOo-install"
        installer.parent.mkdir(parents=True)
        shutil.copy2(REPO / ".local/bin/oOo-install", installer)
        for name in (
            ".zshrc", ".zshrc.etc.d/example.zshrc", ".config/demo/file.conf",
            ".local/etc/privoxy/config.template", ".codex/AGENTS.md",
            "claude/CLAUDE.md", "mac/.bashrc", "mac/_config/karabiner/karabiner.json",
            "linux/.xprofile", "linux/.config/demo/linux.conf",
            ".specify/memory/constitution.md",
        ):
            self.write(checkout / name)
        self.write(checkout / "_.gitconfig", "[user]\n")
        self.command("git", "-C", checkout, "add", ".")
        self.write(checkout / "mac/.editor-backup")
        self.write(checkout / "mac/phoenix/dist/phoenix.js")
        self.write(checkout / ".zshrc.etc.d/untracked.zshrc")
        return checkout, installer

    def test_install_and_upgrade(self):
        checkout, installer = self.installer_fixture()
        bin_dir = self.home / ".local/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "oOo-install").symlink_to(checkout / "local/bin/oOo-install")
        stale = bin_dir / "old"
        stale.symlink_to(checkout / "local/bin/old")
        (self.home / ".zshrc.etc.d").symlink_to(checkout / ".zshrc.etc.d")
        if platform.system() == "Linux":
            (self.home / ".config").symlink_to(checkout / "linux/.config")

        result = self.command(installer)
        self.assertIn("stale link retained", result.stdout)
        self.assertEqual((bin_dir / "oOo-install").readlink(), installer)
        self.assertTrue(stale.is_symlink())
        self.assertTrue((self.home / ".local/etc/privoxy/config.template").is_file())
        self.assertTrue((self.home / ".codex/AGENTS.md").is_symlink())
        self.assertTrue((self.home / ".claude/CLAUDE.md").is_symlink())
        self.assertFalse((self.home / ".editor-backup").exists())
        self.assertFalse((self.home / ".specify").exists())
        self.assertFalse((self.home / ".zshrc.etc.d/untracked.zshrc").exists())
        self.assertFalse((self.home / ".zshrc.etc.d").is_symlink())
        self.assertTrue((self.home / ".zshrc.etc.d/example.zshrc").is_symlink())
        self.assertFalse((self.home / ".config").is_symlink())
        if platform.system() == "Darwin":
            self.assertTrue((self.home / ".bashrc").is_symlink())
            self.assertTrue((self.home / ".phoenix.js").is_symlink())
            self.assertTrue((self.home / ".config/karabiner/karabiner.json").is_symlink())
            self.assertFalse((self.home / ".xprofile").exists())
        else:
            self.assertTrue((self.home / ".xprofile").is_symlink())
            self.assertTrue((self.home / ".config/demo/linux.conf").is_symlink())
            self.assertFalse((self.home / ".bashrc").exists())
            self.assertFalse((self.home / ".phoenix.js").exists())
        self.assertIn("\n0 linked,", self.command(bin_dir / "oOo-install").stdout)

    def test_fresh_install_preserves_files_and_counts_failures(self):
        _, installer = self.installer_fixture()
        rc = self.home / ".zshrc"
        self.write(rc, "custom\n")
        result = self.command(installer)
        self.assertIn("kept existing file", result.stdout)
        self.assertTrue((self.home / ".config/demo/file.conf").is_symlink())
        self.assertEqual(rc.read_text(), "custom\n")

        external = self.root / "external-snippets"
        external.mkdir()
        self.write(external / "custom.zshrc")
        custom_home = self.root / "custom-home"
        custom_home.mkdir()
        (custom_home / ".zshrc.etc.d").symlink_to(external)
        self.env.update(HOME=str(custom_home), CODEX_HOME=str(custom_home / ".codex"))
        self.assertIn("kept existing directory link", self.command(installer).stdout)
        self.assertEqual(list(external.iterdir()), [external / "custom.zshrc"])

        blocked = self.root / "blocked-home"
        blocked.mkdir()
        self.env.update(HOME=str(blocked), CODEX_HOME=str(blocked / ".codex"))
        self.write(blocked / ".config", "keep me\n")
        result = self.command(installer, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("could not install link", result.stderr)
        self.assertRegex(result.stdout, r"[1-9]\d* failed")
        self.assertEqual((blocked / ".config").read_text(), "keep me\n")

    def archive_fixture(self):
        remote = self.root / "remote"
        self.command("git", "init", "--quiet", "-b", "main", remote)
        self.command("git", "-C", remote, "commit", "--quiet", "--allow-empty", "-m", "Initial")
        commit = self.command("git", "-C", remote, "rev-parse", "HEAD").stdout.strip()
        self.command("git", "-C", remote, "tag", "-a", "v1", "-m", "Tag")
        tag = self.command("git", "-C", remote, "rev-parse", "v1").stdout.strip()
        archive = self.root / "archived"
        config = (
            '[core]\nrepositoryformatversion = 0\nbare = false\n'
            '[remote "origin"]\n'
            f'url = "{remote}"\nfetch = +refs/heads/*:refs/remotes/origin/*\n'
        )
        manifest = {
            "config": config,
            "remotes": [{"name": "origin", "fetch": str(remote)}],
            "branches": {"main": commit},
            "head": {"branch": "main", "commit": commit},
            "tags": {"v1": tag},
            "worktrees": [{"path": "work tree", "commit": commit, "branch": None, "locked": True}],
        }
        self.write(archive / "README.md", "archive placeholder\n")
        return archive, manifest

    def test_restore_archive_and_locked_worktree(self):
        archive, manifest = self.archive_fixture()
        self.write(archive / "archive.json", json.dumps(manifest))
        self.command(REPO / ".local/bin/git-repo-unarchive", archive)
        self.assertFalse((archive / "archive.json").exists())
        self.assertEqual(self.command("git", "-C", archive, "rev-parse", "v1").stdout.strip(), manifest["tags"]["v1"])
        worktree = archive / "work tree"
        self.assertEqual(self.command("git", "-C", worktree, "rev-parse", "HEAD").stdout.strip(), manifest["head"]["commit"])
        self.assertIn("\nlocked\n", self.command("git", "-C", archive, "worktree", "list", "--porcelain").stdout)

    def test_restore_failure_keeps_archive_and_allows_retry(self):
        archive, manifest = self.archive_fixture()
        for failure in ("missing-commit", "worktree-conflict"):
            with self.subTest(failure=failure):
                if failure == "missing-commit":
                    manifest["branches"]["lost"] = "1" * 40
                else:
                    del manifest["branches"]["lost"]
                    manifest["worktrees"][0]["branch"] = "main"
                original = json.dumps(manifest)
                self.write(archive / "archive.json", original)
                result = self.command(REPO / ".local/bin/git-repo-unarchive", archive, check=False)
                self.assertNotEqual(result.returncode, 0)
                expected = "unavailable" if failure == "missing-commit" else "already"
                self.assertIn(expected, result.stderr)
                self.assertEqual((archive / "archive.json").read_text(), original)
                self.assertEqual((archive / "README.md").read_text(), "archive placeholder\n")
                self.assertFalse(Path(f"{archive}.unarchiving").exists())
        manifest["worktrees"][0]["branch"] = None
        self.write(archive / "archive.json", json.dumps(manifest))
        self.command(REPO / ".local/bin/git-repo-unarchive", archive)


if __name__ == "__main__":
    unittest.main()
