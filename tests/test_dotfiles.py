"""Regression checks for installation, archive restoration, and cache cleanup."""

from datetime import date
import json
import os
from pathlib import Path
import platform
import runpy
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

    def clean_fixture(self):
        self.home = self.root / "home with spaces"
        self.home.mkdir()
        self.clean_log = self.root / "clean.log"
        self.clean_snippet = self.home / ".zshrc.etc.d/clean-cache.zshrc"
        self.clean_snippet.parent.mkdir()
        self.clean_snippet.symlink_to(REPO / ".zshrc.etc.d/clean-cache.zshrc")
        fake_bin = self.root / "bin"
        for name, command in {
            "trash": 'printf "trash %s\\n" "$1" >> "$CLEAN_LOG"\n'
                     '[ "$1" != "${TRASH_FAIL:-}" ]',
            "pnpm": 'printf "pnpm %s\\n" "$*" >> "$CLEAN_LOG"\nexit "${PNPM_EXIT:-0}"',
        }.items():
            stub = fake_bin / name
            self.write(stub, f"#!/bin/sh\n{command}\n")
            stub.chmod(0o755)
        self.env.update(
            HOME=str(self.home), PATH=f"{fake_bin}{os.pathsep}{self.env['PATH']}",
            CLEAN_LOG=str(self.clean_log), TRASH_FAIL="",
        )

    def clean_command(self, *args, check=True):
        return self.command(
            "zsh", "-fc", 'OSTYPE=darwin-test; source "$1"; shift; "$@"',
            "test-clean", self.clean_snippet, *args, check=check,
        )

    @unittest.skipUnless(shutil.which("zsh"), "zsh not installed")
    def test_clean_codex_keeps_active_release_and_recent_sessions(self):
        self.clean_fixture()
        codex = self.root / "custom Codex home"
        self.env["CODEX_HOME"] = str(codex)
        daemon = codex / "packages/app-server-daemon"
        releases = daemon / "releases"
        stale, active, latest = (releases / f"{version}-darwin" for version in ("0.8.0", "0.9.0", "0.10.0"))
        today = date.today()
        sessions = codex / "sessions"
        month_index = today.year * 12 + today.month - 1
        last_year, last_month = divmod(month_index - 1, 12)
        past_year, past_month = divmod(month_index - 2, 12)
        past = sessions / str(past_year) / f"{past_month + 1:02}"
        recent = sessions / str(last_year) / f"{last_month + 1:02}"
        current = sessions / today.strftime("%Y/%m")
        for path in (stale, active, latest, past, recent, current, past.parent / "13"):
            path.mkdir(parents=True)
        (daemon / "current").symlink_to(Path("releases") / active.name)

        result = self.clean_command("clean-codex", "--dry-run")
        self.assertEqual(result.stdout.splitlines(), [f"Would trash: {stale}", f"Would trash: {past}"])
        self.assertFalse(self.clean_log.exists())

        self.env["TRASH_FAIL"] = str(stale)
        result = self.clean_command("clean-codex", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.clean_log.read_text().splitlines(), [f"trash {stale}", f"trash {past}"])

    def test_clean_codex_keeps_december_when_run_in_january(self):
        codex = self.root / "codex"
        for relative in ("2025/11", "2025/12", "2026/01"):
            (codex / "sessions" / relative).mkdir(parents=True)
        script = runpy.run_path(str(REPO / ".local/bin/clean-cache.py"))
        targets = script["codex_targets"](codex, date(2026, 1, 1))
        self.assertEqual(targets, [codex / "sessions/2025/11"])

    @unittest.skipUnless(shutil.which("zsh"), "zsh not installed")
    def test_clean_caches_handle_depth_symlinks_and_tool_failures(self):
        self.clean_fixture()
        pip = self.home / "Library/Caches/pip"
        self.write(pip / "http/.old")
        self.write(pip / "http-v2/new cache")
        self.write(pip / "wheels/keep")
        result = self.clean_command("clean-pip", "--dry-run")
        self.assertEqual(result.stdout.splitlines(), [
            f"Would trash: {pip}/http/.old", f"Would trash: {pip}/http-v2/new cache",
        ])

        yarn = self.home / "Library/Caches/Yarn"
        documents = self.home / "Documents"
        self.write(documents / "keep")
        yarn.symlink_to(documents)
        result = self.clean_command("clean-yarn", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("redirected by a symlink", result.stderr)
        self.assertFalse(self.clean_log.exists())

        dev = self.home / "dev"
        for relative in ("node_modules/node_modules", "one project/node_modules", ".hidden/node_modules", "org/repo/node_modules"):
            (dev / relative).mkdir(parents=True)
        (dev / "elsewhere").symlink_to(dev / "org/repo")
        result = self.clean_command("clean-dev-node-modules", "--dry-run")
        self.assertEqual(set(result.stdout.splitlines()), {
            f"Would trash: {dev}/node_modules", f"Would trash: {dev}/one project/node_modules",
            f"Would trash: {dev}/.hidden/node_modules",
        })
        self.assertIn("no cache entries", self.clean_command("clean-ws-venv").stdout)
        self.assertFalse(self.clean_log.exists())

        self.write(self.home / "Library/pnpm/global/keep")
        self.clean_command("clean-pnpm", "--dry-run")
        self.assertFalse(self.clean_log.exists())
        self.env["PNPM_EXIT"] = "7"
        self.assertEqual(self.clean_command("clean-pnpm", check=False).returncode, 7)
        self.assertEqual(self.clean_command("clean-minikube", check=False).returncode, 127)
        self.assertEqual(self.clean_command("clean-pip", "--typo", check=False).returncode, 2)
        self.assertEqual(self.clean_log.read_text().splitlines(), ["pnpm store prune"])

    @unittest.skipUnless(shutil.which("zsh"), "zsh not installed")
    def test_clean_reports_invalid_or_unreadable_cache_paths(self):
        self.clean_fixture()
        self.write(self.home / ".npm", "this is a file\n")
        result = self.clean_command("clean-npm-cacache", "--dry-run", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(self.home / ".npm/_cacache"), result.stderr)
        self.assertEqual(result.stdout, "")

        self.write(self.home / ".sbt/boot", "keep this file\n")
        result = self.clean_command("clean-sbt-boot", "--dry-run", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Expected a real cache directory", result.stderr)
        self.assertEqual(result.stdout, "")

        restricted = self.home / ".npminstall_tarball"
        restricted.mkdir(mode=0)
        try:
            if os.geteuid() != 0:
                result = self.clean_command("clean-npm-tarball", "--dry-run", check=False)
                self.assertEqual(result.returncode, 1)
                self.assertIn(str(restricted), result.stderr)
                self.assertEqual(result.stdout, "")
        finally:
            restricted.chmod(0o700)
        self.assertFalse(self.clean_log.exists())

    @unittest.skipUnless(shutil.which("zsh"), "zsh not installed")
    def test_clean_go_build_only_selects_recognized_artifact_buckets(self):
        self.clean_fixture()
        cache = self.home / "Library/Caches/go-build"
        self.write(cache / "01" / ("01" + "a" * 62 + "-a"))
        self.write(cache / "02" / ("02" + "b" * 62 + "-d"))
        self.write(cache / "02/keep")
        self.write(cache / "README")
        self.write(cache / "fuzz/example")
        (cache / "03").symlink_to(cache / "01")
        (cache / "04").mkdir()
        (cache / "04" / ("04" + "c" * 62 + "-d")).symlink_to(cache / "README")

        result = self.clean_command("clean-go-build", "--dry-run")
        self.assertEqual(result.stdout.splitlines(), [f"Would trash: {cache}/01"])
        self.assertFalse(self.clean_log.exists())
        self.clean_command("clean-go-build")
        self.assertEqual(self.clean_log.read_text().splitlines(), [f"trash {cache}/01"])

    @unittest.skipUnless(shutil.which("zsh"), "zsh not installed")
    def test_clean_jetbrains_keeps_latest_version_per_product(self):
        self.clean_fixture()
        cache = self.home / "Library/Caches/JetBrains"
        for name in (
            "DataGrip2025.3", "DataGrip2026.2", "DataGrip2026.10",
            "IntelliJIdea2026.2", "IntelliJIdea2026.2.1", "IdeaIC2024.2",
            "Daemon", "acp-agents",
        ):
            (cache / name).mkdir(parents=True)
        (cache / "DataGrip2026.1").symlink_to(cache / "DataGrip2025.3")
        self.write(cache / "DataGrip2026.11")
        expected = [cache / name for name in ("DataGrip2025.3", "DataGrip2026.2", "IntelliJIdea2026.2")]

        result = self.clean_command("clean-jetbrains", "--dry-run")
        self.assertEqual(result.stdout.splitlines(), [f"Would trash: {path}" for path in expected])
        self.assertFalse(self.clean_log.exists())
        self.clean_command("clean-jetbrains")
        self.assertEqual(self.clean_log.read_text().splitlines(), [f"trash {path}" for path in expected])

    @unittest.skipUnless(shutil.which("zsh"), "zsh not installed")
    def test_clean_jetbrains_support_selects_only_old_versioned_settings(self):
        self.clean_fixture()
        support = self.home / "Library/Application Support/JetBrains"
        old = support / "DataGrip2026.2"
        for directory in (old, support / "DataGrip2026.3", support / "IntelliJIdea2026.2", support / "consentOptions"):
            self.write(directory / "options/settings.xml")
        self.write(self.home / "Library/Caches/JetBrains/DataGrip2026.1/cache")
        self.write(self.home / "Library/Caches/JetBrains/DataGrip2026.3/cache")

        result = self.clean_command("clean-jetbrains-support", "--dry-run")
        self.assertEqual(result.stdout.splitlines(), [f"Would trash: {old}"])
        self.assertFalse(self.clean_log.exists())
        self.clean_command("clean-jetbrains-support")
        self.assertEqual(self.clean_log.read_text().splitlines(), [f"trash {old}"])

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

    def test_force_archive_preserves_metadata_and_rolls_back_on_trash_failure(self):
        checkout = self.root / "checkout"
        self.command("git", "init", "--quiet", "-b", "main", checkout)
        self.write(checkout / "file")
        self.command("git", "-C", checkout, "add", "file")
        self.command("git", "-C", checkout, "commit", "--quiet", "-m", "Local commit")
        commit = self.command("git", "-C", checkout, "rev-parse", "HEAD").stdout.strip()
        self.command("git", "-C", checkout, "update-ref", "refs/original/main", commit)
        self.write(checkout / "file", "Uncommitted edit\n")
        self.write(checkout / "untracked")
        trash = self.root / "bin/trash"
        self.write(trash, "#!/bin/sh\nexit 1\n")
        trash.chmod(0o755)
        self.env["PATH"] = f"{trash.parent}:{self.env['PATH']}"
        archive = REPO / ".local/bin/git-repo-archive"

        regular = self.command(archive, checkout, check=False)
        self.assertIn("Git has no remote", regular.stderr)
        missing_remote = str(self.root / "missing-remote")
        self.command("git", "-C", checkout, "remote", "add", "origin", missing_remote)
        failed = self.command(archive, "--force", checkout, check=False)
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual((checkout / "file").read_text(), "Uncommitted edit\n")
        self.assertTrue((checkout / "untracked").exists())
        self.assertFalse(list(self.root.glob(".git-repo-archive.*")))

        trashed = self.root / "trashed"
        self.env["TEST_TRASH_DESTINATION"] = str(trashed)
        self.write(trash, '#!/bin/sh\nmv "$1" "$TEST_TRASH_DESTINATION"\n')
        self.command(archive, "--force", checkout)
        self.assertEqual([path.name for path in checkout.iterdir()], ["archive.json"])
        manifest = json.loads((checkout / "archive.json").read_text())
        self.assertEqual(manifest["format"], "metadata-only")
        self.assertEqual(manifest["head"], {"branch": "main", "commit": commit})
        self.assertEqual(manifest["remotes"], [{"name": "origin", "fetch": missing_remote, "push": [missing_remote]}])
        self.assertEqual(manifest["refs"]["refs/original/main"], commit)
        self.assertEqual((trashed / "file").read_text(), "Uncommitted edit\n")
        result = self.command(REPO / ".local/bin/git-repo-unarchive", checkout, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("contains metadata only", result.stderr)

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
