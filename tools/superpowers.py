#!/usr/bin/env python3
"""Pin S Loop to the latest release of the superpowers skills, without copying them.

S Loop is a wrapper. The working disciplines inside its steps (test first, root
cause before the fix, evidence before claims, review, plans, brainstorming and
the rest) are run by Jesse Vincent's superpowers skills, from
https://github.com/obra/superpowers, MIT licence. Nothing of superpowers is kept
in this repository. superpowers.lock.json at the root records the release S Loop
was last checked against and the skills it holds; an install always takes the
latest release.

    python3 tools/superpowers.py --install DIR   # put the latest superpowers skills in DIR
    python3 tools/superpowers.py --check         # offline: every skill S Loop names is in the lock
    python3 tools/superpowers.py --latest        # online: the lock is the latest release
    python3 tools/superpowers.py --update        # online: move the lock to the latest release
    python3 tools/superpowers.py --if-online     # session start: say so if a newer release exists

Releases are read from the repository's tags with git, so no API token or rate
limit is involved. Standard library and git only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "superpowers.lock.json"
REPOSITORY = os.environ.get("SLOOP_SUPERPOWERS_REPO", "https://github.com/obra/superpowers")
TAG = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
REFERENCE = re.compile(r"superpowers:([a-z0-9][a-z0-9-]*)")
# Where S Loop names a superpowers skill: its own skills and its README.
NAMED_IN = ["skills/*/SKILL.md", "skills/*/references/*.md", "README.md"]


def git(*args: str, cwd: Path | None = None) -> str:
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def latest_release(repository: str | None = None) -> tuple[str, str]:
    """The highest vX.Y.Z tag and the commit it points at."""
    repository = repository or REPOSITORY
    best: tuple[tuple[int, int, int], str, str] | None = None
    peeled: dict[str, str] = {}
    plain: dict[str, str] = {}
    for line in git("ls-remote", "--tags", repository).splitlines():
        commit, ref = line.split("\t")
        name = ref.removeprefix("refs/tags/")
        if name.endswith("^{}"):
            peeled[name[:-3]] = commit
        else:
            plain[name] = commit
    for name, commit in plain.items():
        match = TAG.match(name)
        if match:
            key = tuple(int(part) for part in match.groups())
            if best is None or key > best[0]:
                best = (key, name, peeled.get(name, commit))
    if best is None:
        raise RuntimeError(f"{repository} has no release tag of the form vX.Y.Z")
    return best[1], best[2]


def checkout(tag: str, into: Path, repository: str | None = None) -> Path:
    repository = repository or REPOSITORY
    git("clone", "--quiet", "--depth", "1", "--branch", tag, repository, str(into))
    return into


def skills_in(tree: Path) -> list[str]:
    return sorted(p.parent.name for p in (tree / "skills").glob("*/SKILL.md"))


def read_lock() -> dict:
    return json.loads(LOCK.read_text(encoding="utf-8"))


def write_lock(lock: dict) -> None:
    LOCK.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def named_by_sloop(root: Path | None = None) -> dict[str, list[str]]:
    """Each superpowers skill S Loop names, and the files that name it."""
    root = root or ROOT
    named: dict[str, list[str]] = {}
    for pattern in NAMED_IN:
        for path in sorted(root.glob(pattern)):
            for name in REFERENCE.findall(path.read_text(encoding="utf-8")):
                files = named.setdefault(name, [])
                if path.relative_to(root).as_posix() not in files:
                    files.append(path.relative_to(root).as_posix())
    return named


def check(root: Path | None = None) -> list[str]:
    """Offline: the lock is complete and holds every skill S Loop names."""
    root = root or ROOT
    problems = []
    lock = read_lock()
    for field in ("repository", "version", "commit", "licence", "skills"):
        if not lock.get(field):
            problems.append(f"superpowers.lock.json has no {field}")
    if lock.get("version") and not TAG.match(lock["version"]):
        problems.append(f"superpowers.lock.json version {lock['version']} is not a vX.Y.Z release")
    held = set(lock.get("skills", []))
    for name, files in sorted(named_by_sloop(root).items()):
        if name not in held:
            problems.append(f"superpowers:{name} is named in {', '.join(files)} but is not in "
                            f"superpowers {lock.get('version')}")
    return problems


def update() -> dict:
    tag, commit = latest_release()
    with tempfile.TemporaryDirectory() as work:
        tree = checkout(tag, Path(work) / "superpowers")
        lock = {
            "repository": REPOSITORY,
            "version": tag,
            "commit": commit,
            "licence": "MIT",
            "skills": skills_in(tree),
        }
    write_lock(lock)
    return lock


def install(target: Path, version: str | None = None) -> tuple[str, list[str]]:
    """Copy the skills of the latest release (or the one named) into target, each with the licence."""
    tag = version or latest_release()[0]
    target.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        tree = checkout(tag, Path(work) / "superpowers")
        names = skills_in(tree)
        licence = tree / "LICENSE"
        for name in names:
            destination = target / name
            if destination.exists():
                shutil.rmtree(destination)
            shutil.copytree(tree / "skills" / name, destination)
            if licence.exists() and not (destination / "LICENSE").exists():
                shutil.copy2(licence, destination / "LICENSE")
    return tag, names


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--install", metavar="DIR", type=Path, help="install the latest superpowers skills into DIR")
    mode.add_argument("--check", action="store_true", help="offline: every skill S Loop names is in the lock")
    mode.add_argument("--latest", action="store_true", help="online: the lock is the latest release")
    mode.add_argument("--update", action="store_true", help="online: move the lock to the latest release")
    mode.add_argument("--if-online", action="store_true", help="session start: warn if a newer release exists")
    parser.add_argument("--version", help="with --install: a release tag instead of the latest")
    args = parser.parse_args(argv)

    if args.install:
        tag, names = install(args.install, args.version)
        print(f"Installed superpowers {tag}, {len(names)} skills, in {args.install.resolve()}: {', '.join(names)}")
        return 0
    if args.check:
        problems = check()
        for problem in problems:
            print(problem, file=sys.stderr)
        if not problems:
            lock = read_lock()
            print(f"S Loop names {len(named_by_sloop())} superpowers skills, all in {lock['version']}.")
        return 1 if problems else 0
    if args.update:
        lock = update()
        print(f"superpowers.lock.json now pins {lock['version']} ({lock['commit'][:12]}), {len(lock['skills'])} skills.")
        problems = check()
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1 if problems else 0
    try:
        tag, _ = latest_release()
    except RuntimeError as error:
        if args.if_online:
            return 0
        print(error, file=sys.stderr)
        return 1
    pinned = read_lock()["version"]
    if tag == pinned:
        print(f"superpowers {pinned} is the latest release.")
        return 0
    message = (f"superpowers {tag} is released and S Loop is checked against {pinned}: "
               f"run python3 tools/superpowers.py --update")
    print(message, file=sys.stderr)
    return 0 if args.if_online else 1


if __name__ == "__main__":
    sys.exit(main())
