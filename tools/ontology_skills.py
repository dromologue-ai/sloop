#!/usr/bin/env python3
"""Keep the ontology builder skills in step with the ones Dromologue publishes.

The six skills that build, extend, test and map an ontology are published at
https://ontology.dromologue.ai/downloads/, with skills.json naming each skill's
version and the SHA-256 of each of its files. This repository carries a copy of
them in ontology-skills/ and pins it in ontology-skills/skills.lock.json, which
is the published manifest at the time of the last sync.

    python3 tools/ontology_skills.py            # sync to the latest published skills
    python3 tools/ontology_skills.py --check    # offline: the copy matches its lock
    python3 tools/ontology_skills.py --latest   # online: the lock is the latest published

A sync downloads the zip of all six, checks every file against the manifest
before writing anything, and replaces the copy whole, so a skill dropped
upstream is dropped here. Nothing in the copy is edited by hand. Standard
library only.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "ontology-skills"
LOCK = TARGET / "skills.lock.json"
SITE = "https://ontology.dromologue.ai"
MANIFEST = f"{SITE}/downloads/skills.json"
KEEP = {"README.md", "skills.lock.json"}  # this repository's own files in TARGET


def fetch(url: str, attempts: int = 4) -> bytes:
    """Read a URL, trying again after a server error or a dropped connection."""
    request = urllib.request.Request(url, headers={"User-Agent": "sloop-ontology-skills", "Accept": "*/*"})
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == attempts:
                raise
        except (urllib.error.URLError, OSError):
            if attempt == attempts:
                raise
        time.sleep(2 ** attempt)
    raise AssertionError("unreachable")


def published() -> dict:
    manifest = json.loads(fetch(MANIFEST))
    return {"source": MANIFEST, "bundle": SITE + manifest["bundle"], "skills": manifest["skills"]}


def read_lock() -> dict | None:
    return json.loads(LOCK.read_text(encoding="utf-8")) if LOCK.exists() else None


def write_lock(lock: dict) -> None:
    LOCK.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def local_files() -> dict[str, dict[str, str]]:
    """Each skill folder in the copy and the SHA-256 of each of its files."""
    found: dict[str, dict[str, str]] = {}
    if not TARGET.exists():
        return found
    for folder in sorted(p for p in TARGET.iterdir() if p.is_dir()):
        found[folder.name] = {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in sorted(folder.rglob("*")) if p.is_file()}
    return found


def drift(lock: dict) -> list[str]:
    """What differs between the copy on disk and its lock."""
    problems = []
    have = local_files()
    want = {name: skill["files"] for name, skill in lock["skills"].items()}
    for name in sorted(set(have) | set(want)):
        if name not in want:
            problems.append(f"ontology-skills/{name}: not in the lock")
            continue
        if name not in have:
            problems.append(f"ontology-skills/{name}: in the lock but missing")
            continue
        for path in sorted(set(have[name]) | set(want[name])):
            if have[name].get(path) != want[name].get(path):
                state = "missing" if path not in have[name] else "not in the lock" if path not in want[name] else "changed"
                problems.append(f"ontology-skills/{name}/{path}: {state}")
    stray = sorted(p.name for p in TARGET.iterdir() if p.is_file() and p.name not in KEEP) if TARGET.exists() else []
    problems += [f"ontology-skills/{name}: not part of the copy" for name in stray]
    return problems


def changes(old: dict | None, new: dict) -> list[str]:
    before = (old or {}).get("skills", {})
    lines = []
    for name in sorted(set(before) | set(new["skills"])):
        if name not in new["skills"]:
            lines.append(f"{name}: removed (was {before[name]['version']})")
        elif name not in before:
            lines.append(f"{name}: added at {new['skills'][name]['version']}")
        elif before[name] != new["skills"][name]:
            lines.append(f"{name}: {before[name]['version']} -> {new['skills'][name]['version']}")
    return lines


def sync(lock: dict) -> None:
    archive = zipfile.ZipFile(io.BytesIO(fetch(lock["bundle"])))
    files: dict[str, bytes] = {}
    for name, skill in lock["skills"].items():
        for path, digest in skill["files"].items():
            data = archive.read(f"{name}/{path}")
            if hashlib.sha256(data).hexdigest() != digest:
                raise SystemExit(f"{name}/{path}: the download does not match the published manifest; nothing written")
            files[f"{name}/{path}"] = data
    TARGET.mkdir(exist_ok=True)
    for child in TARGET.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
    for path, data in sorted(files.items()):
        out = TARGET / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    write_lock(lock)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="offline: fail if the copy differs from its lock")
    mode.add_argument("--latest", action="store_true", help="online: fail if a newer set has been published")
    parser.add_argument("--if-online", action="store_true",
                        help="when the site cannot be reached, say so and succeed (for a start-of-work hook)")
    args = parser.parse_args(argv)

    lock = read_lock()
    if args.check:
        if lock is None:
            print("ontology-skills/skills.lock.json is missing; run tools/ontology_skills.py", file=sys.stderr)
            return 1
        problems = drift(lock)
        for line in problems:
            print(line, file=sys.stderr)
        if problems:
            print("The ontology builder skills differ from their lock; run tools/ontology_skills.py", file=sys.stderr)
            return 1
        print(f"The {len(lock['skills'])} ontology builder skills match their lock.")
        return 0

    try:
        latest = published()
    except (urllib.error.URLError, OSError, ValueError, KeyError) as error:
        message = f"Could not read {MANIFEST}: {error}"
        if args.if_online:
            print(message + "; the ontology builder skills were not checked.", file=sys.stderr)
            return 0
        print(message, file=sys.stderr)
        return 1

    news = changes(lock, latest)
    if args.latest:
        if lock == latest:
            print(f"The ontology builder skills are the latest published ({len(latest['skills'])} skills).")
            return 0
        for line in news or ["the source or bundle address has changed"]:
            print(line, file=sys.stderr)
        print("Newer ontology builder skills are published; run tools/ontology_skills.py and commit the result.",
              file=sys.stderr)
        return 1

    if lock == latest and not drift(latest):
        print(f"The ontology builder skills are already the latest published ({len(latest['skills'])} skills).")
        return 0
    sync(latest)
    for line in news or ["the copy was repaired to match its lock"]:
        print(line)
    print(f"Synced {len(latest['skills'])} ontology builder skills into ontology-skills/. Commit the result.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
