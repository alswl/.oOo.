#!/usr/bin/env python3
"""Preview or clean the caches selected by the clean-* shell commands."""

from datetime import date, timedelta
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys


CACHE_CONTENTS = {
    "clean-homebrew": ("Homebrew",),
    "clean-coursier": ("Coursier/v1/http", "Coursier/v1/https"),
    "clean-pip": ("pip/http", "pip/http-v2"),
    "clean-yarn": ("Yarn",),
}
WHOLE_CACHES = {
    "clean-npm-cacache": ".npm/_cacache",
    "clean-sbt-boot": ".sbt/boot",
    "clean-npm-tarball": ".npminstall_tarball",
    "clean-dev-go-pkg-mod": "dev/go/pkg/mod",
    "clean-ws-go-pkg-mod": "ws/go/pkg/mod",
    "clean-m2": ".m2/repository",
    "clean-lima": "Library/Caches/lima",
}
WORKSPACE_CACHES = {
    "clean-dev-node-modules": ("dev", "node_modules"),
    "clean-dev-venv": ("dev", ".venv"),
    "clean-ws-node-modules": ("ws", "node_modules"),
    "clean-ws-venv": ("ws", ".venv"),
}
JETBRAINS_DIRECTORIES = {
    "clean-jetbrains": "Library/Caches/JetBrains",
    "clean-jetbrains-support": "Library/Application Support/JetBrains",
}
COMMANDS = set(CACHE_CONTENTS) | set(WHOLE_CACHES) | set(WORKSPACE_CACHES) | set(JETBRAINS_DIRECTORIES) | {
    "clean-codex", "clean-go-build", "clean-pnpm",
}
RELEASE_NAME = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+-[a-zA-Z0-9_-]+")
GO_CACHE_ENTRY = re.compile(r"[0-9a-f]{64}-[ad]")
JETBRAINS_VERSION = re.compile(r"([A-Za-z][A-Za-z0-9_-]*?)(20[0-9]{2}(?:\.[0-9]+)+)")


def check_directory(directory, base):
    if (directory != base and base not in directory.parents) or directory.resolve() != directory:
        raise ValueError(f"Skipping directory redirected by a symlink or outside {base}: {directory}")


def entries(directory, base):
    check_directory(directory, base)
    try:
        return sorted(directory.iterdir())
    except FileNotFoundError:
        return []


def real_directory(path):
    return not path.is_symlink() and path.is_dir()


def release_order(path):
    parts = re.split(r"([0-9]+)", path.name)
    return [int(part) if index % 2 else part for index, part in enumerate(parts)]


def codex_targets(base, today):
    daemon = base / "packages/app-server-daemon"
    releases = sorted(
        (path for path in entries(daemon / "releases", base)
         if real_directory(path) and RELEASE_NAME.fullmatch(path.name)),
        key=release_order,
    )
    current = daemon / "current"
    active = current.resolve() if current.is_symlink() else None
    targets = [path for path in releases[:-1] if path != active]

    previous_month = today.replace(day=1) - timedelta(days=1)
    cutoff = (previous_month.year, previous_month.month)
    for year in entries(base / "sessions", base):
        if not re.fullmatch(r"[0-9]{4}", year.name) or not real_directory(year):
            continue
        for month in entries(year, base):
            if re.fullmatch(r"0[1-9]|1[0-2]", month.name) and real_directory(month):
                if (int(year.name), int(month.name)) < cutoff:
                    targets.append(month)
    return targets


def go_build_targets(base):
    targets = []
    for shard in entries(base / "Library/Caches/go-build", base):
        if not re.fullmatch(r"[0-9a-f]{2}", shard.name) or not real_directory(shard):
            continue
        # Move complete cache buckets to Trash so their contents remain recoverable.
        # Leave buckets containing any unrecognized entries in place.
        try:
            with os.scandir(shard) as children:
                artifacts = list(children)
        except FileNotFoundError:
            continue
        if artifacts and all(
            artifact.name.startswith(shard.name)
            and GO_CACHE_ENTRY.fullmatch(artifact.name)
            and artifact.is_file(follow_symlinks=False)
            for artifact in artifacts
        ):
            targets.append(shard)
    return targets


def jetbrains_targets(base, directory):
    products = {}
    for path in entries(base / directory, base):
        match = JETBRAINS_VERSION.fullmatch(path.name)
        if not match or not real_directory(path):
            continue
        product, version = match.groups()
        parts = tuple(map(int, version.split(".")))
        products.setdefault(product, []).append((parts, path))

    return sorted(path for versions in products.values() for _, path in sorted(versions)[:-1])


def run(command):
    try:
        status = subprocess.run(command, check=False).returncode
    except FileNotFoundError:
        print(f"{command[0]}: command not found", file=sys.stderr)
        return 127
    except OSError as error:
        print(error, file=sys.stderr)
        return 1
    return status if status >= 0 else 128 - status


def clean(name, dry_run):
    base = Path(os.environ.get("HOME") or "/").resolve()
    if base == Path("/"):
        print(f"{name}: invalid HOME directory", file=sys.stderr)
        return 1

    size_path = None
    candidates = []
    result = 0
    if name in CACHE_CONTENTS:
        for relative in CACHE_CONTENTS[name]:
            directory = base / "Library/Caches" / relative
            try:
                candidates.extend(entries(directory, base))
            except (OSError, RuntimeError, ValueError) as error:
                print(error, file=sys.stderr)
                result = 1
        if name == "clean-homebrew":
            size_path = base / "Library/Caches/Homebrew"
    elif name in WHOLE_CACHES:
        size_path = base / WHOLE_CACHES[name]
        candidates.append(size_path)
    elif name in WORKSPACE_CACHES:
        workspace, leaf = WORKSPACE_CACHES[name]
        root = base / workspace
        candidates.append(root / leaf)
        candidates.extend(
            child / leaf for child in entries(root, base)
            if child.name != leaf and real_directory(child)
        )
    elif name == "clean-codex":
        base = Path(os.environ.get("CODEX_HOME") or base / ".codex").resolve()
        if base == Path("/"):
            print(f"{name}: invalid CODEX_HOME directory", file=sys.stderr)
            return 1
        candidates = codex_targets(base, date.today())
    elif name == "clean-go-build":
        candidates = go_build_targets(base)
    elif name in JETBRAINS_DIRECTORIES:
        candidates = jetbrains_targets(base, JETBRAINS_DIRECTORIES[name])
    elif name == "clean-pnpm":
        if not shutil.which("pnpm"):
            print(f"{name}: pnpm command not found", file=sys.stderr)
            return 127
        if dry_run:
            print("Would run: pnpm store prune")
            return 0
        return run(("pnpm", "store", "prune"))

    targets = []
    for target in candidates:
        try:
            check_directory(target.parent, base)
            is_directory = stat.S_ISDIR(target.lstat().st_mode)
            if name not in CACHE_CONTENTS and not is_directory:
                raise ValueError(f"Expected a real cache directory: {target}")
            if is_directory:
                # Check that an existing directory can actually be read before trashing it.
                with os.scandir(target) as children:
                    next(children, None)
            targets.append(target)
        except FileNotFoundError:
            continue
        except (OSError, RuntimeError, ValueError) as error:
            print(error, file=sys.stderr)
            result = 1

    if not targets:
        if not result:
            print(f"{name}: no cache entries to clean")
        return result

    if dry_run:
        for target in targets:
            print(f"Would trash: {target}")
        return result

    if not shutil.which("trash"):
        print(f"{name}: trash command not found", file=sys.stderr)
        return 127
    if size_path is not None:
        run(("du", "-sh", size_path))
    for target in targets:
        print(f"Trashing: {target}", flush=True)
        if run(("trash", target)):
            result = 1
    return result


def main(argv):
    name, *options = argv or ("",)
    if name not in COMMANDS:
        print("Usage: clean-cache.py clean-* [--dry-run]", file=sys.stderr)
        return 2
    if options in (["-h"], ["--help"]):
        print(f"Usage: {name} [--dry-run]")
        return 0
    if options and options != ["--dry-run"]:
        print(f"Usage: {name} [--dry-run]", file=sys.stderr)
        return 2
    try:
        return clean(name, dry_run=bool(options))
    except (OSError, RuntimeError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
