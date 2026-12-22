#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright 2026 dromologue.ai
"""Collect the S Loop measures from a repository's own records.

The collector reads git, the deployment record, the work tracker and the
incident record through adapters, turns what it finds into dated events, and
computes each measure from those events alone. It writes
measures/measures.json and one event file a month under measures/events/.

Python 3.10 or later, standard library only. Run `measures.py --help`.

There is one set of measures for a repository, and it lives in that
repository, on its remote, on a branch of its own (`measures`, or the branch
named in `store.branch`; the default branch only where a team asked for it).
Every command fetches that branch, works on its copy in a temporary worktree,
and pushes any update straight back, so nobody keeps a private copy, and no
other repository or service keeps one, that disagrees with the repository's
own. `--local` works on the current checkout instead.

The step record is the one source written by hand, so `record-step` guards it:
a scope step claims the run's identifiers and a claim held by another open run
is refused; every step keeps when it was recorded and a late one is marked as
backfilled with its reason; and a wrong event is withdrawn, never edited.

A measurement never blocks: `collect`, `status` and the record commands exit 0
whatever the readings are. `validate` fails only on an invalid or clashing
store, and a record command exits 1 only when it refuses its input: a claim
another run holds, or an event that cannot be withdrawn.
"""

from __future__ import annotations

import argparse
import base64
import collections
import fnmatch
import glob
import html
import json
import math
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

GENERATOR_VERSION = "0.15.0"
SCHEMA_VERSION = "1.11.0"
CONFIG_VERSION = "1.0.0"
SCHEMA_URL = (
    "https://raw.githubusercontent.com/dromologue-ai/sloop/main/"
    "skills/sloop-measures/references/measures.schema.json"
)
SCHEMA_PATH = Path(__file__).resolve().parent.parent / "references" / "measures.schema.json"

MEASURES_DIR = "measures"
CONFIG_FILE = "config.json"
OUTPUT_FILE = "measures.json"
DASHBOARD_FILE = "dashboard.html"
TEAM_PAGES = "teams"
EVENTS_DIR = "events"
MONTHS_REPORTED = 12
SPRINTS_REPORTED = 13

# The standard definitions. A change to any of these raises its version and
# records the date in references/definitions.md (S-measures-04).
DEFINITIONS: list[dict[str, Any]] = [
    {
        "id": "cycle-time",
        "version": "1.0.0",
        "label": "Cycle time",
        "description": (
            "Days from a work item first entering an in-progress state to the "
            "first production deployment that carries it."
        ),
        "measure_kind": "time",
        "unit": "days",
        "frequency": "monthly",
        "start": "work_item.started",
        "stop": "deployment.succeeded",
        "aggregates": ["median", "p85"],
        "requires": ["deployments", "work_items"],
        "quality": {"min_evidence": 5, "max_age_seconds": 604800},
        "proves": ["S-specify-05", "S-method-05"],
    },
    {
        "id": "change-failure-rate",
        "version": "1.1.0",
        "label": "Change failure rate",
        "description": (
            "The percentage of production deployments in the period that led to "
            "a failure needing remediation: a rollback, an unplanned fix, an "
            "incident attributed to the deployment, or a release shipped with a "
            "failed check."
        ),
        "measure_kind": "rate",
        "unit": "percent",
        "frequency": "monthly",
        "numerator": "deployment.succeeded with failure.attributed",
        "denominator": "deployment.succeeded",
        "requires": ["deployments"],
        "quality": {"min_evidence": 5, "max_age_seconds": 604800},
        "proves": ["S-ship-02", "S-ship-07", "S-ship-09"],
    },
    {
        "id": "change-lead-time",
        "version": "1.1.0",
        "label": "Change lead time",
        "description": (
            "Hours from a change being committed to the first production "
            "deployment that ships it with no failed check: the change is in "
            "production and its full CI has passed."
        ),
        "measure_kind": "time",
        "unit": "hours",
        "frequency": "monthly",
        "start": "change.committed",
        "stop": "deployment.succeeded",
        "aggregates": ["median", "p85"],
        "requires": ["deployments"],
        "quality": {"min_evidence": 5, "max_age_seconds": 604800},
        "proves": ["S-method-05", "S-specify-05"],
    },
    {
        "id": "time-to-version",
        "version": "1.0.0",
        "label": "Time to version",
        "description": (
            "Hours from a change being committed to the first released version "
            "that contains it."
        ),
        "measure_kind": "time",
        "unit": "hours",
        "frequency": "monthly",
        "start": "change.committed",
        "stop": "version.released",
        "aggregates": ["median", "p85"],
        "requires": ["version_releases"],
        "quality": {"min_evidence": 5, "max_age_seconds": 604800},
        "proves": ["S-ship-06", "S-method-05"],
    },
    {
        "id": "time-to-customer",
        "version": "1.0.0",
        "label": "Time to customer",
        "description": (
            "Hours from a change being committed to the first release to "
            "customers that contains it."
        ),
        "measure_kind": "time",
        "unit": "hours",
        "frequency": "monthly",
        "start": "change.committed",
        "stop": "customer.released",
        "aggregates": ["median", "p85"],
        "requires": ["customer_releases"],
        "quality": {"min_evidence": 5, "max_age_seconds": 604800},
        "proves": ["S-ship-04", "S-method-06"],
    },
    {
        "id": "deployment-frequency",
        "version": "3.0.0",
        "label": "Deployment frequency",
        "description": (
            "Production deployments per sprint (fourteen days unless the "
            "sprints are set otherwise) over the part of the period the "
            "deployment record covers, read from its first day and marked to "
            "date until the record covers the whole period."
        ),
        "measure_kind": "count",
        "unit": "deployments per sprint",
        "frequency": "monthly",
        "numerator": "deployment.succeeded",
        "requires": ["deployments"],
        "quality": {"min_evidence": 1, "max_age_seconds": 604800},
        "proves": ["S-method-05", "S-method-06"],
    },
    {
        "id": "rework-rate",
        "version": "2.0.0",
        "label": "Rework rate",
        "description": (
            "The percentage of production deployments in the period that were "
            "unplanned: made to fix or undo something already in production, "
            "such as a revert, a fix, or the deployment that recovered a failure."
        ),
        "measure_kind": "rate",
        "unit": "percent",
        "frequency": "monthly",
        "numerator": "deployment.unplanned",
        "denominator": "deployment.succeeded",
        "requires": ["deployments"],
        "quality": {"min_evidence": 5, "max_age_seconds": 604800},
        "proves": ["S-ship-08", "S-specify-06", "S-ship-02"],
    },
    {
        "id": "failed-deployment-recovery-time",
        "version": "1.1.0",
        "label": "Failed deployment recovery time",
        "description": (
            "Hours from a production deployment that failed to the first "
            "recovery recorded against it."
        ),
        "measure_kind": "time",
        "unit": "hours",
        "frequency": "monthly",
        "start": "deployment.succeeded with failure.attributed",
        "stop": "failure.recovered",
        "aggregates": ["median", "p85"],
        "requires": ["deployments"],
        "quality": {"min_evidence": 3, "max_age_seconds": 604800},
        "proves": ["S-ship-04", "S-ship-08"],
    },
    {
        "id": "releases-past-failed-check",
        "version": "1.0.0",
        "label": "Releases shipped past a failed check",
        "description": (
            "The percentage of production deployments with a known check result "
            "whose deployed commit had a failed check."
        ),
        "measure_kind": "rate",
        "unit": "percent",
        "frequency": "monthly",
        "numerator": "deployment.checked of kind failed",
        "denominator": "deployment.checked",
        "requires": ["deployments", "checks"],
        "quality": {"min_evidence": 5, "max_age_seconds": 604800},
        "proves": ["S-ship-02", "S-ship-10"],
    },
    {
        "id": "obligations-discharged",
        "version": "1.0.0",
        "label": "Obligations discharged",
        "description": (
            "The percentage of selected obligations whose check passed at the "
            "release that carried them."
        ),
        "measure_kind": "rate",
        "unit": "percent",
        "frequency": "monthly",
        "numerator": "obligation.discharged",
        "denominator": "obligation.discharged and obligation.outstanding",
        "requires": ["obligations"],
        "quality": {"min_evidence": 5, "max_age_seconds": 604800},
        "proves": ["S-scaffold-01", "S-scaffold-05", "S-scaffold-06"],
    },
]

DEFAULT_CONFIG: dict[str, Any] = {
    "config_version": CONFIG_VERSION,
    "deployments": {
        "source": "tags",
        "tag_pattern": "v*",
        "handover_glob": "docs/handovers/*.md",
        "environment": "production",
        "require_passed_checks": True,
    },
    # The two stop points either side of production. Each is off ("none")
    # until the team says how it is signalled: release tags, pipeline
    # recordings or the release handovers.
    "stages": {
        "version": {"source": "none", "tag_pattern": "", "handover_glob": ""},
        "customer": {"source": "none", "tag_pattern": "", "handover_glob": ""},
    },
    "work_items": {
        "source": "none",
        "project_keys": [],
        "repository": "",
        "started_labels": ["in progress"],
        "exclude_issue_types": ["Epic"],
        "lookback_days": 365,
        # Where a person opens a ticket: an address with {key} (the whole key,
        # PAY-12) or {number} (the digits after its last hyphen, 12) in it.
        # Empty means no address is known, except for GitHub sources, whose
        # address is derived from the repository.
        "browse_url": "",
    },
    "failures": {
        "sources": ["reverts", "hotfixes", "failed_checks", "recorded"],
        "hotfix_pattern": r"(?i)^hotfix\b",
        "attribution_window_days": 7,
        "incident_jql": "",
        "incident_label": "incident",
    },
    # Rework: a deployment is unplanned when a commit it shipped has a subject
    # matching fix_pattern (a fix, a bug fix or a hotfix, conventional "fix:"
    # included). Narrower than this, failures.hotfix_pattern decides which
    # commits mark the deployment before them as failed.
    "rework": {"fix_pattern": r"(?i)^(hot|bug)?fix(es|ed)?\b"},
    # Where obligations are read: the release handovers' obligations lines,
    # or "checks", where each selected obligation is a named check in CI and
    # is discharged at a release when that check passed on its commit.
    "obligations": {"source": "handovers", "names": []},
    "windows_days": [30, 90],
    # Readings are also made for each sprint: consecutive spans of
    # length_days, counted from start, which is the first day of any sprint.
    "sprints": {"start": "2024-01-01", "length_days": 14},
    # The first day the measures count, as YYYY-MM-DD; empty counts the whole
    # record. Events before it stay in the store but no reading uses them,
    # except the start of a clock (a commit written, an item started) whose
    # end falls on or after it.
    "measured_from": "",
    "checks": {
        "source": "none",
        "names": [],
        "repository": "",
    },
    "confluence": {"page_id": ""},
    "store": {"branch": ""},
    # Where each change's record is kept, as a path with {change} where the
    # change's identifier goes, such as changes/{change}-*.md. With it set,
    # `verdicts` and `status` also read the default branch, so a change that
    # landed and recorded no step is found. Empty means the check is off.
    # from is the first day a landed record is looked at, as YYYY-MM-DD; empty
    # uses measured_from.
    "runs": {"records": "", "from": ""},
    # The ledger: every merged pull request, read from the code host, with the
    # team it came from, the stories it names and the feature it belongs to,
    # reconciled with the release that carried it. Several teams share one
    # repository, so a pull request says which team it is from by a label
    # (label_prefix), the CODEOWNERS owner of most of its files, a branch
    # prefix or a title prefix. names, when given, are the only teams counted.
    # authors keeps each pull request's author, for a personal view.
    "ledger": {
        "source": "none",
        "repository": "",
        "team": {"marked_by": "label", "label_prefix": "team:", "names": []},
        "feature_label_prefix": "feature:",
        "authors": False,
    },
}

# The commits the measures script writes itself. They are data, not changes,
# so no measure counts them.
DATA_COMMIT = re.compile(r"^measures:")

KEY_PATTERN = re.compile(r"\b([A-Z][A-Z0-9]{1,9}-[0-9]+)\b")
REVERT_PATTERN = re.compile(r"This reverts commit ([0-9a-f]{7,40})")
HANDOVER_PATTERN = re.compile(r"<!--\s*sloop-release:\s*(\{.*?\})\s*-->", re.S)
OBLIGATIONS_PATTERN = re.compile(r"<!--\s*sloop-obligations:\s*(\{.*?\})\s*-->", re.S)
REF_PATTERN = re.compile(r"^[A-Za-z0-9._/:@+-]+$")
STAGES = ("version", "customer")
BROWSE_PLACEHOLDER = re.compile(r"\{(key|number)\}")
BROWSE_URL_PATTERN = re.compile(r"^https://[^\s]*\{(key|number)\}[^\s]*$")
STAGE_EVENTS = {"version": "version.released", "customer": "customer.released"}

# The steps of one S Loop run, recorded as the run goes so the whole run, its
# fixes included, can be read back from the repository it changed.
LOOP_STEPS = ("scope", "scaffold", "specify", "build", "review", "fix", "release", "verdict")
# A run's verdict is due a day after its release, unless the release names the day its signal can be read.
VERDICT_GRACE = timedelta(days=1)
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
# A step recorded this long after it ended is a backfill, and says why.
BACKFILL_GRACE = timedelta(minutes=5)
# Readings older than this are flagged: the scheduled collection has not run.
STALE_AFTER = timedelta(days=2)
# Where the store is kept unless a team asks for the default branch.
DEFAULT_STORE_BRANCH = "measures"
# A reason is a short reference, never a sentence: the record holds no free text.
REASON_PATTERN = re.compile(r"^[A-Za-z0-9._/:@+-]{1,80}$")


class Refused(Exception):
    """A record command refused its input after reading the store; exits 1."""


class SourceError(Exception):
    """A source could not be read. `status` is what the measures file records."""

    def __init__(self, status: str, detail: str):
        super().__init__(detail)
        self.status = status
        self.detail = detail


# --------------------------------------------------------------------------
# Time


def parse_time(value: str) -> datetime:
    """Parse ISO 8601 as git and Jira write it, and return it in UTC."""
    text = value.strip().replace("Z", "+00:00")
    text = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", text)
    moment = datetime.fromisoformat(text)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def fmt_time(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def now_utc() -> datetime:
    override = os.environ.get("SLOOP_MEASURES_NOW")
    return parse_time(override) if override else datetime.now(timezone.utc)


# --------------------------------------------------------------------------
# Configuration and files


def merge(base: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
    out = json.loads(json.dumps(base))
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = merge(out[key], value)
        else:
            out[key] = value
    return out


def load_config(root: Path) -> dict[str, Any]:
    path = root / MEASURES_DIR / CONFIG_FILE
    if not path.exists():
        return json.loads(json.dumps(DEFAULT_CONFIG))
    return merge(DEFAULT_CONFIG, json.loads(path.read_text(encoding="utf-8")))


def load_events(root: Path) -> dict[str, dict[str, Any]]:
    events: dict[str, dict[str, Any]] = {}
    for path in sorted((root / MEASURES_DIR / EVENTS_DIR).glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                event = json.loads(line)
                events[event["id"]] = event
    return events


def render_events(events: dict[str, dict[str, Any]]) -> dict[str, str]:
    """Group events into one JSON Lines file a month, in a stable order."""
    months: dict[str, list[dict[str, Any]]] = {}
    for event in events.values():
        months.setdefault(event["at"][:7], []).append(event)
    files = {}
    for month, items in months.items():
        items.sort(key=lambda e: (e["at"], e["id"]))
        files[f"{month}.jsonl"] = "".join(
            json.dumps(e, sort_keys=True, separators=(",", ":")) + "\n" for e in items
        )
    return files


def write_events(root: Path, events: dict[str, dict[str, Any]]) -> list[str]:
    directory = root / MEASURES_DIR / EVENTS_DIR
    directory.mkdir(parents=True, exist_ok=True)
    wanted = render_events(events)
    changed = []
    for name, text in wanted.items():
        path = directory / name
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")
            changed.append(str(path.relative_to(root)))
    for path in directory.glob("*.jsonl"):
        if path.name not in wanted:
            path.unlink()
            changed.append(str(path.relative_to(root)))
    return changed


# --------------------------------------------------------------------------
# Git


REMOTE_COMMANDS = {"fetch", "push", "ls-remote"}


# Names a child process is never handed: git needs none of them, and a hook or a
# helper it starts must not find a tracker's credentials in its environment.
SECRET_NAMES = ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN",
                "CONFLUENCE_BASE_URL", "CONFLUENCE_EMAIL", "CONFLUENCE_API_TOKEN",
                "GITHUB_TOKEN", "GH_TOKEN")


def git_credentials() -> dict[str, str]:
    """In a pipeline whose checkout left no token on disk, as a hardened
    workflow asks (persist-credentials: false), the job's own token is passed
    to git for this one command, as configuration held in the command's
    environment. It is never written to the repository's configuration and
    never put on a command line, where any process on the runner could read
    it, and nothing is passed outside a pipeline."""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token or os.environ.get("GITHUB_ACTIONS") != "true":
        return {}
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    if not server.lower().startswith("https://"):
        return {}  # a token is never sent over a connection that is not encrypted
    basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    key = f"http.{server}/.extraheader"
    try:
        first = int(os.environ.get("GIT_CONFIG_COUNT", "0") or 0)
    except ValueError:
        first = 0
    # The empty value first clears a header an earlier checkout may have left, since
    # the code host refuses a request that carries two.
    return {
        "GIT_CONFIG_COUNT": str(first + 2),
        f"GIT_CONFIG_KEY_{first}": key, f"GIT_CONFIG_VALUE_{first}": "",
        f"GIT_CONFIG_KEY_{first + 1}": key, f"GIT_CONFIG_VALUE_{first + 1}": f"AUTHORIZATION: basic {basic}",
    }


def git_environment(remote: bool = False) -> dict[str, str]:
    """What git is started with: no stored secret, no prompt for a password,
    and the job's token only for a command that speaks to the remote."""
    # Outside a pipeline a person's own git may sign in with GH_TOKEN, so the code
    # host's token is taken away only where this script hands it over itself.
    piped = os.environ.get("GITHUB_ACTIONS") == "true"
    env = {k: v for k, v in os.environ.items()
           if k not in SECRET_NAMES or (not piped and k in ("GITHUB_TOKEN", "GH_TOKEN"))}
    if piped:
        env["GIT_TERMINAL_PROMPT"] = "0"
    if remote:
        env.update(git_credentials())
    return env


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        check=False,
        capture_output=True,
        text=True,
        env=git_environment(bool(args) and args[0] in REMOTE_COMMANDS),
    )
    if result.returncode != 0:
        raise SourceError("failed", f"git {args[0]}: {result.stderr.strip()[:200]}")
    return result.stdout


def git_commits(root: Path, *rev: str) -> list[dict[str, Any]]:
    out = git(root, "log", "--format=%H%x1f%cI%x1f%aI%x1f%P%x1f%s%x1f%b%x1e", *rev)
    commits = []
    for record in out.split("\x1e"):
        record = record.strip("\n")
        if not record:
            continue
        sha, at, authored, parents, subject, body = (record.split("\x1f") + [""] * 6)[:6]
        commits.append({
            "sha": sha,
            "at": parse_time(at),
            "authored": parse_time(authored) if authored else parse_time(at),
            "merge": len(parents.split()) > 1,
            "subject": subject,
            "body": body,
        })
    return commits


GITHUB_REF = re.compile(r"(?<![\w/#])(?:([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+))?#([0-9]+)\b")


def github_keys_in(text: str, repository: str) -> set[str]:
    """GitHub issue and pull request numbers, as `GH-<n>`. A reference to
    another repository is left out; one with no repository is this one."""
    return {
        f"GH-{number}"
        for owner, number in GITHUB_REF.findall(text)
        if not owner or not repository or owner.lower() == repository.lower()
    }


def key_reader(config: dict[str, Any], root: Path | None = None) -> Callable[[str], set[str]]:
    """How work item keys are read from a commit message, for the work tracker
    the team chose: Jira keys such as PAY-12, or GitHub numbers such as #12."""
    settings = config["work_items"]
    if settings.get("source") in ("github", "pull_requests"):
        repository = settings.get("repository", "")
        if not repository and root is not None:
            try:
                repository = github_repository(root, "")
            except SourceError:
                repository = ""
        return lambda text: github_keys_in(text, repository)
    projects = settings.get("project_keys") or []
    return lambda text: keys_in(text, projects)


def keys_in(text: str, projects: list[str]) -> set[str]:
    keys = set(KEY_PATTERN.findall(text))
    if projects:
        keys = {k for k in keys if k.split("-")[0] in projects}
    return keys


# --------------------------------------------------------------------------
# Deployment sources


def deployments_from_tags(root: Path, pattern: str) -> list[dict[str, Any]]:
    out = git(
        root,
        "for-each-ref",
        "refs/tags",
        "--format=%(refname:short)%1f%(creatordate:iso-strict)%1f%(*objectname)%1f%(objectname)",
    )
    found = []
    for line in out.splitlines():
        name, at, peeled, obj = (line.split("\x1f") + ["", "", "", ""])[:4]
        if fnmatch.fnmatch(name, pattern):
            found.append({"ref": name, "at": parse_time(at), "sha": peeled or obj})
    return found


def handover_blocks(root: Path, pattern: str, marker: re.Pattern[str]) -> list[tuple[str, dict[str, Any]]]:
    """Every filled block of one kind in the release handovers, with its file's stem."""
    found = []
    for name in sorted(glob.glob(str(root / pattern))):
        text = Path(name).read_text(encoding="utf-8")
        for block in marker.findall(text):
            try:
                data = json.loads(block)
            except ValueError:
                continue
            if isinstance(data, dict):
                found.append((Path(name).stem, data))
    return found


def deployments_from_handovers(root: Path, pattern: str, stage: str = "production") -> list[dict[str, Any]]:
    """The releases one kind of handover line records. A line with no
    `stage` is a production deployment; `"stage": "version"` or
    `"stage": "customer"` marks the other two stop points."""
    found = []
    for stem, data in handover_blocks(root, pattern, HANDOVER_PATTERN):
        try:
            at = parse_time(data["at"])
        except (ValueError, KeyError, TypeError, AttributeError):
            continue  # an unfilled template line, or a malformed one, is not a deployment
        if data.get("stage", "production") != stage:
            continue
        if stage == "production" and data.get("environment", "production") != "production":
            continue
        deployment = {"ref": str(data.get("release") or stem), "at": at, "sha": str(data.get("sha", ""))}
        if data.get("checks") in ("passed", "failed"):
            deployment["checks"] = data["checks"]
        if data.get("unplanned") is True:
            deployment["unplanned"] = True
        found.append(deployment)
    return found


def obligations_from_handovers(
    root: Path, pattern: str, released: dict[str, datetime]
) -> list[dict[str, Any]]:
    """One event per selected obligation per release, from each handover's
    obligations line. A line for a release the record does not know, or one
    left as the template's placeholder, is skipped."""
    events = []
    for _, data in handover_blocks(root, pattern, OBLIGATIONS_PATTERN):
        release = str(data.get("release", ""))
        at = released.get(release)
        if at is None:
            try:
                at = parse_time(data["at"])
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
        if not REF_PATTERN.match(release):
            continue
        for state in ("discharged", "outstanding"):
            for ident in data.get(state) or []:
                if isinstance(ident, str) and REF_PATTERN.match(ident):
                    events.append(obligation_event(release, ident, state, at, "handovers"))
    return events


def obligation_event(release: str, ident: str, state: str, at: datetime, source: str) -> dict[str, Any]:
    return {
        "id": f"obligation:{release}:{ident}",
        "type": f"obligation.{state}",
        "at": fmt_time(at),
        "source": source,
        "ref": ident,
        "links": [release],
    }


def link_deployments(
    root: Path,
    deployments: list[dict[str, Any]],
    projects: list[str] | Callable[[str], set[str]],
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Join each deployment to the commits it shipped and the work item keys
    in them.

    Returns the deployments with their links and commits, and a map from
    commit to the first deployment that shipped it.
    """
    read_keys = projects if callable(projects) else (lambda text: keys_in(text, projects))
    deployments = sorted(deployments, key=lambda d: (d["at"], d["ref"]))
    shipped: dict[str, str] = {}
    previous = ""
    for deployment in deployments:
        deployment["links"] = []
        deployment["commits"] = []
        deployment["bounded"] = bool(previous)
        if not deployment.get("sha"):
            continue
        rev = [f"{previous}..{deployment['sha']}"] if previous else [deployment["sha"]]
        try:
            commits = git_commits(root, *rev)
        except SourceError:
            continue
        keys: set[str] = set()
        for commit in commits:
            if DATA_COMMIT.match(commit["subject"]):
                continue
            if commit["sha"] not in shipped:
                shipped[commit["sha"]] = deployment["ref"]
                deployment["commits"].append(commit)
            keys |= read_keys(commit["subject"] + "\n" + commit["body"])
        deployment["links"] = sorted(keys)
        previous = deployment["sha"]
    return deployments, shipped


def deployment_event(deployment: dict[str, Any], source: str) -> dict[str, Any]:
    return {
        "id": f"deploy:{deployment['ref']}",
        "type": "deployment.succeeded",
        "at": fmt_time(deployment["at"]),
        "source": source,
        "ref": deployment["ref"],
        "links": deployment.get("links", []),
    }


def change_events(deployments: list[dict[str, Any]], stage: str = "") -> list[dict[str, Any]]:
    """One `change.committed` per commit a deployment first shipped, timed when
    it was written. The first deployment in the record has no earlier one to
    bound its range, so its commits are left out rather than counted from the
    start of the history. With a stage, the releases are versions or customer
    releases, and each commit's event names the stage it reached."""
    events = []
    for deployment in deployments:
        if not deployment.get("bounded"):
            continue
        for commit in deployment.get("commits", []):
            if commit["merge"] or commit["authored"] > deployment["at"]:
                continue
            event = {
                "id": f"commit:{commit['sha'][:12]}" + (f"@{stage}" if stage else ""),
                "type": "change.committed",
                "at": fmt_time(commit["authored"]),
                "source": "derived",
                "ref": commit["sha"][:12],
                "links": [deployment["ref"]],
            }
            if stage:
                event["kind"] = stage
            events.append(event)
    return events


def stage_event(stage: str, release: dict[str, Any], source: str) -> dict[str, Any]:
    event = {
        "id": f"{stage}:{release['ref']}",
        "type": STAGE_EVENTS[stage],
        "at": fmt_time(release["at"]),
        "source": source,
        "ref": release["ref"],
        "links": release.get("links", []),
    }
    if release.get("sha"):
        event["sha"] = release["sha"]
    return event


def stage_releases(
    root: Path,
    stage: str,
    settings: dict[str, Any],
    events: dict[str, dict[str, Any]],
    known: dict[str, str],
    host: Http | None = None,
) -> list[dict[str, Any]]:
    """The versions or customer releases, from the source the team chose.

    A recorded customer release may name the version it released instead of a
    commit; `known` maps version and deployment refs to their commits."""
    source = settings.get("source", "none")
    if source == "tags":
        return deployments_from_tags(root, settings.get("tag_pattern") or "*")
    if source == "handovers":
        return deployments_from_handovers(root, settings.get("handover_glob") or "docs/handovers/*.md", stage)
    if source == "recorded":
        found = []
        for event in events.values():
            if event["type"] != STAGE_EVENTS[stage] or event["source"] != "recorded":
                continue
            sha = event.get("sha") or next((known[r] for r in event.get("links", []) if r in known), "")
            found.append({"ref": event["ref"], "at": parse_time(event["at"]), "sha": sha})
        return found
    if source == "releases":
        repository = github_repository(root, settings.get("repository", ""), f"stages.{stage}.repository")
        return published_releases(root, host or github_http(), repository, settings.get("tag_pattern") or "*")
    raise SourceError("not_configured", f"unknown {stage} source {source!r}")


def published_releases(root: Path, http: Http, repository: str, pattern: str) -> list[dict[str, Any]]:
    """The releases published on the code host, each timed when it was
    published. A draft or a pre-release has reached nobody and is left out."""
    found = []
    page = 1
    while True:
        items = http("GET", f"/repos/{repository}/releases?per_page=100&page={page}", None)
        if not isinstance(items, list):
            break
        for release in items:
            tag = str(release.get("tag_name", ""))
            if release.get("draft") or release.get("prerelease") or not release.get("published_at"):
                continue
            if not REF_PATTERN.match(tag) or not fnmatch.fnmatch(tag, pattern):
                continue
            try:
                sha = git(root, "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}").strip()
            except SourceError:
                sha = ""
            found.append({"ref": tag, "at": parse_time(release["published_at"]), "sha": sha})
        if len(items) < 100:
            break
        page += 1
    return found


def unplanned_events(deployments: list[dict[str, Any]], config: dict[str, Any]) -> list[dict[str, Any]]:
    """A deployment is unplanned when it ships a revert or a hotfix, or when
    its handover or its recording says so."""
    hotfix = re.compile(config["failures"]["hotfix_pattern"])
    fix = re.compile(config.get("rework", DEFAULT_CONFIG["rework"])["fix_pattern"])
    events = []
    for deployment in deployments:
        why = deployment.get("unplanned") and "handovers"
        if not why and any(
            REVERT_PATTERN.search(c["body"]) or hotfix.search(c["subject"]) or fix.search(c["subject"])
            for c in deployment.get("commits", [])
        ):
            why = "derived"
        if why:
            events.append(unplanned_event(deployment["ref"], deployment["at"], why))
    return events


def unplanned_event(ref: str, at: datetime, source: str) -> dict[str, Any]:
    return {
        "id": f"unplanned:{ref}",
        "type": "deployment.unplanned",
        "at": fmt_time(at),
        "source": source,
        "ref": ref,
        "links": [ref],
    }


def check_event(ref: str, at: datetime, kind: str, source: str) -> dict[str, Any]:
    return {
        "id": f"checks:{ref}",
        "type": "deployment.checked",
        "at": fmt_time(at),
        "source": source,
        "ref": ref,
        "kind": kind,
        "links": [ref],
    }


# --------------------------------------------------------------------------
# Failure attribution and recovery from git


def failures_from_git(
    root: Path,
    deployments: list[dict[str, Any]],
    shipped: dict[str, str],
    config: dict[str, Any],
    history: str = "HEAD",
) -> list[dict[str, Any]]:
    """Revert and hotfix failures, each with the recovery that shipped its fix.

    `history` is the branch whose commits are read: the default branch, even
    when the measures are stored on a branch of their own."""
    sources = config["failures"]["sources"]
    window = timedelta(days=config["failures"]["attribution_window_days"])
    by_ref = {d["ref"]: d for d in deployments}
    hotfix = re.compile(config["failures"]["hotfix_pattern"])
    events = []
    try:
        commits = git_commits(root, history)
    except SourceError:
        return events

    def attribute(kind: str, commit: dict[str, Any], failed: str) -> None:
        events.append(failure_event(kind, commit["sha"][:12], commit["at"], failed))
        fixed_by = shipped.get(commit["sha"])
        if fixed_by and by_ref[fixed_by]["at"] >= by_ref[failed]["at"]:
            events.append(recovery_event(f"{kind}:{commit['sha'][:12]}", by_ref[fixed_by]["at"], failed, "derived"))

    for commit in commits:
        if "reverts" in sources:
            for reverted in REVERT_PATTERN.findall(commit["body"]):
                ref = next(
                    (v for k, v in shipped.items() if k.startswith(reverted)), None
                )
                if ref and timedelta(0) <= commit["at"] - by_ref[ref]["at"] <= window:
                    attribute("revert", commit, ref)
        if "hotfixes" in sources and hotfix.search(commit["subject"]):
            before = [d for d in deployments if d["at"] < commit["at"]]
            if before and commit["at"] - before[-1]["at"] <= window:
                attribute("hotfix", commit, before[-1]["ref"])
    return events


def failure_event(kind: str, ref: str, at: datetime, deployment: str) -> dict[str, Any]:
    return {
        "id": f"failure:{kind}:{ref}",
        "type": "failure.attributed",
        "at": fmt_time(at),
        "source": "derived",
        "ref": ref,
        "kind": kind,
        "links": [deployment],
    }


def recovery_event(ref: str, at: datetime, deployment: str, source: str) -> dict[str, Any]:
    return {
        "id": f"recovered:{ref}",
        "type": "failure.recovered",
        "at": fmt_time(at),
        "source": source,
        "ref": ref.split(":")[-1],
        "links": [deployment],
    }


def failures_from_checks(
    events: dict[str, dict[str, Any]], deployments: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """A deployment shipped with a failed check is a failure needing
    remediation, recovered by the first later deployment whose check passed."""
    result = {e["ref"]: e.get("kind", "") for e in events.values() if e["type"] == "deployment.checked"}
    ordered = sorted(deployments, key=lambda d: (d["at"], d["ref"]))
    found = []
    for i, deployment in enumerate(ordered):
        if result.get(deployment["ref"]) != "failed":
            continue
        found.append(failure_event("check", deployment["ref"], deployment["at"], deployment["ref"]))
        fixed = next((d for d in ordered[i + 1:] if result.get(d["ref"]) == "passed"), None)
        if fixed:
            found.append(recovery_event(f"check:{deployment['ref']}", fixed["at"], deployment["ref"], "derived"))
    return found


def failures_from_incidents(
    incidents: list[dict[str, Any]],
    deployments: list[dict[str, Any]],
    window_days: int,
    resolved: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Attribute each incident to the latest deployment, within the window,
    that shipped a work item the incident is linked to, and recover it when
    the incident was resolved."""
    window = timedelta(days=window_days)
    resolved = resolved or {}
    events = []
    for incident in incidents:
        opened = parse_time(incident["at"])
        candidates = [
            d
            for d in deployments
            if set(d.get("links", [])) & set(incident.get("links", []))
            and timedelta(0) <= opened - d["at"] <= window
        ]
        if candidates:
            target = max(candidates, key=lambda d: d["at"])
            events.append(failure_event("incident", incident["ref"], opened, target["ref"]))
            if incident["ref"] in resolved:
                events.append(recovery_event(
                    f"incident:{incident['ref']}", parse_time(resolved[incident["ref"]]), target["ref"], "derived"
                ))
    return events


# --------------------------------------------------------------------------
# HTTP, for the adapters


Http = Callable[[str, str, dict[str, Any] | None], dict[str, Any]]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A request that carries a credential is never sent on to another
    address: a redirect is refused, so no site can ask for the credential to
    be repeated to a host the team did not name."""

    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> None:
        raise urllib.error.HTTPError(req.full_url, code, "redirect refused", headers, fp)


def secure_base(base_url: str) -> str:
    """The address a credential may be sent to: https, a host, and nothing
    that hides another host. http is taken only for this machine, for tests."""
    parts = urllib.parse.urlsplit(base_url.strip())
    local = parts.hostname in ("localhost", "127.0.0.1", "::1")
    if parts.scheme != "https" and not (parts.scheme == "http" and local):
        raise SourceError("not_configured", "the site's address must start with https://; "
                                            "a credential is never sent unencrypted")
    if not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:
        raise SourceError("not_configured", "the site's address must be https://host and a path, nothing more")
    return base_url.strip().rstrip("/")


def http_client(base_url: str, authorization: str, accept: str = "application/json") -> Http:
    base = secure_base(base_url)
    opener = urllib.request.build_opener(NoRedirect)

    def call(method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(
            base + path,
            data=data,
            method=method,
            headers={
                "Authorization": authorization,
                "Accept": accept,
                "Content-Type": "application/json",
                "User-Agent": "sloop-measures",
            },
        )
        try:
            with opener.open(request, timeout=60) as response:
                return json.loads(response.read().decode() or "{}")
        except urllib.error.HTTPError as error:
            if 300 <= error.code < 400:
                raise SourceError("failed", f"the site redirected {path.split('?')[0]}; the credential was "
                                            "not sent on. Give the site's own address") from None
            status = "auth_failed" if error.code in (401, 403) else "failed"
            raise SourceError(status, f"HTTP {error.code} from {path.split('?')[0]}") from None
        except urllib.error.URLError as error:
            raise SourceError("failed", f"cannot reach the site: {error.reason}") from None
        except ValueError:
            raise SourceError("failed", f"the site's answer from {path.split('?')[0]} was not JSON") from None

    return call


def jira_http(base_url: str, email: str, token: str) -> Http:
    credential = base64.b64encode(f"{email}:{token}".encode()).decode()
    return http_client(base_url, f"Basic {credential}")


# --------------------------------------------------------------------------
# Jira Cloud


class JiraAdapter:
    """Reads work item clocks and incidents from Jira Cloud.

    Stores keys and timestamps only: never summaries, names or descriptions.
    """

    def __init__(self, http: Http, config: dict[str, Any]):
        self.http = http
        self.config = config
        self._categories: dict[str, str] | None = None

    def categories(self) -> dict[str, str]:
        if self._categories is None:
            statuses = self.http("GET", "/rest/api/3/status", None)
            self._categories = {
                str(s["id"]): s.get("statusCategory", {}).get("key", "") for s in statuses
            }
        return self._categories

    def search(self, jql: str, fields: str, expand: str = "") -> list[dict[str, Any]]:
        issues: list[dict[str, Any]] = []
        token = ""
        while True:
            params = {"jql": jql, "fields": fields, "maxResults": "100"}
            if expand:
                params["expand"] = expand
            if token:
                params["nextPageToken"] = token
            page = self.http("GET", "/rest/api/3/search/jql?" + urllib.parse.urlencode(params), None)
            issues.extend(page.get("issues", []))
            token = page.get("nextPageToken") or ""
            if page.get("isLast", True) or not token:
                return issues

    def histories(self, issue: dict[str, Any]) -> list[dict[str, Any]]:
        changelog = issue.get("changelog") or {}
        histories = list(changelog.get("histories", []))
        total = changelog.get("total", len(histories))
        start = len(histories)
        while start < total:
            page = self.http(
                "GET", f"/rest/api/3/issue/{issue['key']}/changelog?startAt={start}&maxResults=100", None
            )
            values = page.get("values", [])
            if not values:
                break
            histories.extend(values)
            start += len(values)
        return histories

    def work_item_events(self, since: str | None) -> list[dict[str, Any]]:
        settings = self.config["work_items"]
        projects = ", ".join(settings["project_keys"])
        clauses = [f"project in ({projects})"]
        excluded = settings.get("exclude_issue_types") or []
        if excluded:
            clauses.append("issuetype not in (" + ", ".join(f'"{t}"' for t in excluded) + ")")
        if since:
            moment = parse_time(since) - timedelta(days=1)
            clauses.append(f'updated >= "{moment.strftime("%Y-%m-%d %H:%M")}"')
        else:
            clauses.append(f"updated >= -{int(settings['lookback_days'])}d")
        jql = " AND ".join(clauses) + " ORDER BY updated ASC"
        categories = self.categories()
        events = []
        for issue in self.search(jql, "status,updated", expand="changelog"):
            transitions = []
            for history in self.histories(issue):
                for item in history.get("items", []):
                    if item.get("field") == "status":
                        category = categories.get(str(item.get("to")), "")
                        transitions.append((parse_time(history["created"]), category))
            transitions.sort()
            started = next((t for t, c in transitions if c == "indeterminate"), None)
            done = [t for t, c in transitions if c == "done"]
            current = (issue.get("fields", {}).get("status") or {}).get("statusCategory", {}).get("key")
            key = issue["key"]
            if started:
                events.append(self.event(key, "work_item.started", started))
            if done and current == "done":
                events.append(self.event(key, "work_item.done", done[-1]))
        return events

    def incident_events(self) -> list[dict[str, Any]]:
        jql = self.config["failures"].get("incident_jql") or ""
        if not jql:
            return []
        lookback = int(self.config["work_items"]["lookback_days"])
        events = []
        for issue in self.search(f"({jql}) AND created >= -{lookback}d", "created,issuelinks,resolutiondate"):
            links = set()
            fields = issue.get("fields", {})
            for link in fields.get("issuelinks", []) or []:
                for side in ("inwardIssue", "outwardIssue"):
                    if link.get(side, {}).get("key"):
                        links.add(link[side]["key"])
            events.append(
                {
                    "id": f"jira:{issue['key']}:incident",
                    "type": "incident.opened",
                    "at": fmt_time(parse_time(fields["created"])),
                    "source": "jira",
                    "ref": issue["key"],
                    "links": sorted(links),
                }
            )
            if fields.get("resolutiondate"):
                events.append(
                    {
                        "id": f"jira:{issue['key']}:resolved",
                        "type": "incident.resolved",
                        "at": fmt_time(parse_time(fields["resolutiondate"])),
                        "source": "jira",
                        "ref": issue["key"],
                        "links": [],
                    }
                )
        return events

    @staticmethod
    def event(key: str, kind: str, at: datetime) -> dict[str, Any]:
        suffix = kind.split(".")[1]
        return {
            "id": f"jira:{key}:{suffix}",
            "type": kind,
            "at": fmt_time(at),
            "source": "jira",
            "ref": key,
            "links": [],
        }


def jira_from_env(config: dict[str, Any]) -> JiraAdapter:
    missing = [n for n in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN") if not os.environ.get(n)]
    if missing:
        raise SourceError("not_configured", "missing environment: " + ", ".join(missing))
    http = jira_http(os.environ["JIRA_BASE_URL"], os.environ["JIRA_EMAIL"], os.environ["JIRA_API_TOKEN"])
    return JiraAdapter(http, config)


# --------------------------------------------------------------------------
# Check results: GitHub

CHECK_LOOKUPS_PER_RUN = 200
FAILED_CONCLUSIONS = {"failure", "timed_out", "cancelled", "action_required", "startup_failure"}


OWN_CHECKS = {"sloop-measures", "sloop-measures-branch"}


class GitHubChecks:
    """Reads whether the commit each deployment shipped had a failed check.

    Reads check runs and commit statuses, by name only. A commit whose checks
    have not all finished has no result yet and is asked again next run.
    """

    def __init__(self, http: Http, repository: str, names: list[str]):
        self.http = http
        self.repository = repository
        self.names = set(names)

    def wanted(self, name: str) -> bool:
        # The measures job is a check on the commit too, and it fails on purpose while a
        # verdict is overdue. It measures the release and is no part of it, so it is
        # left out unless the team names it.
        if not self.names:
            return name not in OWN_CHECKS
        return name in self.names

    def outcomes(self, sha: str) -> dict[str, str]:
        """Each check's outcome on the commit, by name: passed, failed or
        pending. A check that was skipped or neutral has none."""
        found: dict[str, set[str]] = {}
        page = 1
        while True:
            runs = self.http(
                "GET", f"/repos/{self.repository}/commits/{sha}/check-runs?per_page=100&page={page}", None
            )
            items = runs.get("check_runs", [])
            for run in items:
                name = str(run.get("name", ""))
                if run.get("status") != "completed":
                    found.setdefault(name, set()).add("pending")
                elif run.get("conclusion") in FAILED_CONCLUSIONS:
                    found.setdefault(name, set()).add("failed")
                elif run.get("conclusion") == "success":
                    found.setdefault(name, set()).add("passed")
            if len(items) < 100:
                break
            page += 1
        combined = self.http("GET", f"/repos/{self.repository}/commits/{sha}/status", None)
        for status in combined.get("statuses", []):
            state = {"failure": "failed", "error": "failed", "success": "passed"}.get(status.get("state"), "pending")
            found.setdefault(str(status.get("context", "")), set()).add(state)
        return {name: next(s for s in ("failed", "pending", "passed") if s in states)
                for name, states in found.items()}

    def result(self, sha: str, outcomes: dict[str, str] | None = None) -> str | None:
        """Whether the commit had a failed check among those wanted; None
        while any is still running or none has passed."""
        seen = [v for k, v in (self.outcomes(sha) if outcomes is None else outcomes).items() if self.wanted(k)]
        if "failed" in seen:
            return "failed"
        if "pending" in seen or "passed" not in seen:
            return None
        return "passed"


def obligation_id(name: str) -> str:
    """A check's name as an obligation identifier: `analyse (python)` becomes `analyse-python`."""
    return re.sub(r"[^A-Za-z0-9._/:@+-]+", "-", name).strip("-") or "check"


def obligations_from_outcomes(
    deployment: dict[str, Any], names: list[str], outcomes: dict[str, str]
) -> list[dict[str, Any]]:
    """One event per named obligation check at a deployment: discharged where
    it passed, outstanding where it failed or did not run. Nothing while any
    is still running, or while the commit has no check result at all, so the
    deployment is asked again on the next run."""
    if not outcomes or any(outcomes.get(name) == "pending" for name in names):
        return []
    return [
        obligation_event(deployment["ref"], obligation_id(name),
                         "discharged" if outcomes.get(name) == "passed" else "outstanding",
                         deployment["at"], "github")
        for name in names
    ]


def github_repository(root: Path, configured: str, setting: str = "checks.repository") -> str:
    if configured:
        return configured
    if os.environ.get("GITHUB_REPOSITORY"):
        return os.environ["GITHUB_REPOSITORY"]
    try:
        url = git(root, "remote", "get-url", "origin").strip()
    except SourceError:
        url = ""
    match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$", url)
    if not match:
        raise SourceError("not_configured", f"{setting} is not set and origin is not a GitHub remote")
    return match.group(1)


def browse_url_problem(value: Any) -> str:
    """Why a ticket address pattern cannot be used, or "" when it can."""
    if not isinstance(value, str):
        return "work_items.browse_url must be a string"
    if not value:
        return ""
    if not BROWSE_URL_PATTERN.match(value) or len(BROWSE_PLACEHOLDER.findall(value)) != 1:
        return (f"work_items.browse_url {value!r} must start with https://, hold no spaces and"
                " carry exactly one placeholder, {key} or {number}")
    return ""


def run_records_problem(value: Any) -> str:
    """What is wrong with the path that says where change records are kept, or nothing."""
    if value == "":
        return ""
    if not isinstance(value, str) or value.count("{change}") != 1 or value.startswith("/") \
            or ".." in value.split("/") or not re.fullmatch(r"[A-Za-z0-9._/*-]+", value.replace("{change}", "")):
        return (f"runs.records {value!r} must be a path in the repository with {{change}} once, where the change's"
                " identifier goes, such as changes/{change}-*.md")
    return ""


def config_errors(config: dict[str, Any]) -> list[str]:
    """What in the team's configuration cannot be used, each naming its setting."""
    errors = []
    problem = browse_url_problem(config.get("work_items", {}).get("browse_url", ""))
    if problem:
        errors.append(problem)
    for setting, value in (("rework.fix_pattern", config.get("rework", {}).get("fix_pattern", "")),
                           ("failures.hotfix_pattern", config.get("failures", {}).get("hotfix_pattern", ""))):
        try:
            re.compile(value)
        except (re.error, TypeError):
            errors.append(f"{setting} {value!r} is not a regular expression")
    problem = run_records_problem(config.get("runs", {}).get("records", ""))
    if problem:
        errors.append(problem)
    try:
        day_start(config.get("runs", {}).get("from", ""))
    except ValueError:
        errors.append(f"runs.from {config['runs']['from']!r} must be a day written YYYY-MM-DD, or empty")
    try:
        measured_from(config)
    except ValueError:
        errors.append(f"measured_from {config.get('measured_from')!r} must be a day written YYYY-MM-DD, or empty")
    return errors


# The events that start a clock. One written before measured_from still counts
# when the clock stops on or after it.
CLOCK_STARTS = ("change.committed", "work_item.started")


def measured_from(config: dict[str, Any]) -> datetime | None:
    """The first moment the measures count, or None to count the whole record."""
    return day_start(config.get("measured_from"))


def day_start(value: Any) -> datetime | None:
    """The first moment of a configured day, or None where none is set."""
    if not value:
        return None
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError(value)
    return datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=timezone.utc)


def counted(events: dict[str, dict[str, Any]], config: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """The events the readings use: from measured_from on, and the clock starts
    before it, whose clocks only count if they stop on or after it."""
    since = measured_from(config)
    if since is None:
        return events
    return {k: e for k, e in events.items() if e["type"] in CLOCK_STARTS or parse_time(e["at"]) >= since}


def tracker_block(root: Path, config: dict[str, Any]) -> dict[str, str] | None:
    """Where the work tracker's tickets are opened, for any reader of the
    measures file to turn a key into a link. Only an address the team set, or
    one derived from a GitHub repository, is written: a tracker's address is
    never taken from the collector's environment, so it reaches a committed
    file only when the team chose to put it there."""
    settings = config["work_items"]
    source = settings.get("source", "none")
    if source == "none":
        return None
    block = {"source": source}
    configured = settings.get("browse_url", "")
    if configured and not browse_url_problem(configured):
        block["browse_url"] = configured
    elif not configured and source in ("github", "pull_requests"):
        try:
            repository = github_repository(root, settings.get("repository", ""), "work_items.repository")
        except SourceError:
            repository = ""
        if repository:
            server = (os.environ.get("GITHUB_SERVER_URL") or "https://github.com").rstrip("/")
            if server.startswith("https://"):
                kind = "issues" if source == "github" else "pull"
                block["browse_url"] = f"{server}/{repository}/{kind}/{{number}}"
    return block


def github_http() -> Http:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SourceError("not_configured", "missing environment: GITHUB_TOKEN")
    api = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    return http_client(api, f"Bearer {token}", accept="application/vnd.github+json")


def github_from_env(root: Path, config: dict[str, Any]) -> GitHubChecks:
    return GitHubChecks(github_http(), github_repository(root, config["checks"].get("repository", "")),
                        config["checks"]["names"])


# --------------------------------------------------------------------------
# Work items: GitHub Issues

ISSUE_LOOKUPS_PER_RUN = 500
BRANCH_FOR_ISSUE = re.compile(r"(?:^|/)(?:issue-|gh-)?([0-9]+)(?:[-_]|$)", re.I)


def branch_starts(root: Path) -> dict[str, datetime]:
    """The first commit on each branch named for an issue, such as
    `12-fix-export` or `feature/issue-12`, that is not on the default branch.
    Branches deleted after merging leave nothing here, which is why the
    adapter also reads labels and linked pull requests."""
    try:
        default = git(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD").strip()
    except SourceError:
        default = "HEAD"
    try:
        names = git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes").split()
    except SourceError:
        return {}
    starts: dict[str, datetime] = {}
    for name in names:
        match = BRANCH_FOR_ISSUE.search(name.split("/", 1)[1] if name.startswith("origin/") else name)
        if not match:
            continue
        try:
            first = git(root, "log", "--reverse", "--format=%aI", f"{default}..{name}").split()
        except SourceError:
            continue
        if first:
            key = f"GH-{match.group(1)}"
            at = parse_time(first[0])
            starts[key] = min(at, starts.get(key, at))
    return starts


class GitHubIssuesAdapter:
    """Reads work item clocks and incidents from GitHub Issues.

    A Project board's Status field keeps no history the API can read, so the
    clock is read from the issue's own timeline. Started is the earliest of an
    in-progress label being added, a pull request being linked, and the first
    commit on a branch named for the issue. Done is the last close as
    completed, and only while the issue is still closed that way; a close as
    not planned never counts, and reopening does not restart the clock.
    Incidents are issues carrying the incident label. Stores numbers and
    timestamps only, never titles or bodies.
    """

    def __init__(self, http: Http, config: dict[str, Any], repository: str,
                 branches: dict[str, datetime] | None = None):
        self.http = http
        self.config = config
        self.repository = repository
        self.branches = branches or {}

    def pages(self, path: str) -> list[dict[str, Any]]:
        found: list[dict[str, Any]] = []
        page = 1
        joiner = "&" if "?" in path else "?"
        while True:
            items = self.http("GET", f"{path}{joiner}per_page=100&page={page}", None)
            if not isinstance(items, list):
                break
            found.extend(items)
            if len(items) < 100:
                break
            page += 1
        return found

    def issues(self, since: str | None) -> list[dict[str, Any]]:
        settings = self.config["work_items"]
        moment = (parse_time(since) - timedelta(days=1)) if since else (
            now_utc() - timedelta(days=int(settings["lookback_days"])))
        return self.pages(f"/repos/{self.repository}/issues?state=all&sort=updated&direction=asc"
                          f"&since={fmt_time(moment)}")

    def work_item_events(self, since: str | None) -> list[dict[str, Any]]:
        labels = {name.lower() for name in self.config["work_items"].get("started_labels") or []}
        incident_label = (self.config["failures"].get("incident_label") or "").lower()
        events = []
        asked = 0
        for issue in self.issues(since):
            if "pull_request" in issue:
                continue
            key = f"GH-{issue['number']}"
            names = {str(label.get("name", "")).lower() for label in issue.get("labels", [])}
            if incident_label and incident_label in names:
                events += self.incident(issue, key)
                continue
            if asked >= ISSUE_LOOKUPS_PER_RUN:
                break
            asked += 1
            starts = [self.branches[key]] if key in self.branches else []
            pulls: set[str] = set()
            closes = []
            for item in self.pages(f"/repos/{self.repository}/issues/{issue['number']}/timeline"):
                kind = item.get("event")
                at = item.get("created_at")
                if kind == "labeled" and str(item.get("label", {}).get("name", "")).lower() in labels and at:
                    starts.append(parse_time(at))
                elif kind == "cross-referenced":
                    source = (item.get("source") or {}).get("issue") or {}
                    if "pull_request" in source and at:
                        starts.append(parse_time(at))
                        same = (source.get("repository") or {}).get("full_name", self.repository)
                        if str(same).lower() == self.repository.lower():
                            pulls.add(f"GH-{source['number']}")
                elif kind == "connected" and at:
                    starts.append(parse_time(at))
                elif kind == "closed" and at and item.get("state_reason", "completed") == "completed":
                    closes.append(parse_time(at))
            if starts:
                # The linked pull requests travel with the start, so a squash
                # merge titled with the pull request's number carries the issue.
                started = self.event(key, "work_item.started", min(starts))
                started["links"] = sorted(pulls)
                events.append(started)
            if closes and issue.get("state") == "closed" and issue.get("state_reason", "completed") == "completed":
                events.append(self.event(key, "work_item.done", max(closes)))
        return events

    def incident(self, issue: dict[str, Any], key: str) -> list[dict[str, Any]]:
        links = sorted(github_keys_in(issue.get("body") or "", self.repository) - {key})
        events = [{
            "id": f"github:{key}:incident", "type": "incident.opened",
            "at": fmt_time(parse_time(issue["created_at"])), "source": "github", "ref": key, "links": links,
        }]
        if issue.get("state") == "closed" and issue.get("closed_at"):
            events.append({
                "id": f"github:{key}:resolved", "type": "incident.resolved",
                "at": fmt_time(parse_time(issue["closed_at"])), "source": "github", "ref": key, "links": [],
            })
        return events

    def incident_events(self) -> list[dict[str, Any]]:
        return []  # read with the work items, from the same list of issues

    @staticmethod
    def event(key: str, kind: str, at: datetime) -> dict[str, Any]:
        return {"id": f"github:{key}:{kind.split('.')[1]}", "type": kind, "at": fmt_time(at),
                "source": "github", "ref": key, "links": []}


class GitHubPullsAdapter(GitHubIssuesAdapter):
    """Reads work item clocks from pull requests, for a team that keeps no
    separate work tracker: each pull request is the work item. Started is the
    earlier of the pull request being opened and its first commit being
    written; done is its merge. A pull request closed without merging is never
    done. Stores numbers and timestamps only, never titles or bodies."""

    def pulls(self, since: str | None) -> list[dict[str, Any]]:
        settings = self.config["work_items"]
        moment = (parse_time(since) - timedelta(days=1)) if since else (
            now_utc() - timedelta(days=int(settings["lookback_days"])))
        found: list[dict[str, Any]] = []
        page = 1
        while True:
            items = self.http("GET", f"/repos/{self.repository}/pulls?state=all&sort=updated"
                                     f"&direction=desc&per_page=100&page={page}", None)
            if not isinstance(items, list):
                break
            fresh = [p for p in items if p.get("updated_at") and parse_time(p["updated_at"]) >= moment]
            found.extend(fresh)
            if len(items) < 100 or len(fresh) < len(items):
                break
            page += 1
        return found

    def work_item_events(self, since: str | None) -> list[dict[str, Any]]:
        events = []
        for asked, pull in enumerate(self.pulls(since)):
            if asked >= ISSUE_LOOKUPS_PER_RUN:
                break
            key = f"GH-{pull['number']}"
            starts = [parse_time(pull["created_at"])]
            if key in self.branches:
                starts.append(self.branches[key])
            commits = self.http("GET", f"/repos/{self.repository}/pulls/{pull['number']}/commits?per_page=1", None)
            if isinstance(commits, list) and commits:
                written = ((commits[0].get("commit") or {}).get("author") or {}).get("date")
                if written:
                    starts.append(parse_time(written))
            events.append(self.event(key, "work_item.started", min(starts)))
            if pull.get("merged_at"):
                events.append(self.event(key, "work_item.done", parse_time(pull["merged_at"])))
        return events


# --------------------------------------------------------------------------
# The ledger: every merged pull request, by team, story and feature, and the
# release that carried it

SLUG = re.compile(r"[^A-Za-z0-9._-]+")
TEAM_PREFIX = re.compile(r"^\[?([A-Za-z0-9._-]+)\]?[:/]")


def slug(text: str) -> str:
    """A name as a key: lower case, with anything but letters, digits, dots,
    underscores and hyphens turned into a hyphen."""
    return SLUG.sub("-", str(text).strip().lower()).strip("-")


def codeowners_rules(root: Path) -> list[tuple[re.Pattern[str], str]]:
    """The CODEOWNERS file as (pattern, first owner) pairs, in file order."""
    for name in ("CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS"):
        path = root / name
        if path.is_file():
            break
    else:
        return []
    rules = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.split("#", 1)[0].split()
        if len(parts) < 2:
            continue
        pattern, owner = parts[0], parts[1].lstrip("@").split("/")[-1]
        anchored = pattern.startswith("/") or "/" in pattern.rstrip("/")
        body = re.escape(pattern.strip("/")).replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
        if pattern == "*":
            body = ".*"
        expression = ("^" if anchored else "(^|.*/)") + body + ("(/.*)?$")
        rules.append((re.compile(expression), slug(owner)))
    return rules


def codeowner(rules: list[tuple[re.Pattern[str], str]], path: str) -> str:
    """The owner of a path: the last rule that matches it, as CODEOWNERS reads."""
    owner = ""
    for pattern, name in rules:
        if pattern.match(path):
            owner = name
    return owner


QUOTED = re.compile(r"<details\b.*?</details>|```.*?```|<!--.*?-->", re.S | re.I)
QUOTED_LINE = re.compile(r"^\s*>.*$", re.M)
ADDRESS = re.compile(r"https?://\S+")
REF_NAME = re.compile(r"[A-Za-z0-9._/:@+-]+")


def own_words(body: str) -> str:
    """A pull request's body with what it quotes taken out: folded sections,
    code, comments, quoted lines and addresses. Release notes pasted into a
    dependency update name other repositories' issues, which are not this
    repository's stories."""
    return ADDRESS.sub(" ", QUOTED_LINE.sub(" ", QUOTED.sub(" ", body or "")))


class GitHubLedger:
    """Reads merged pull requests for the ledger. Each becomes one
    `pull_request.merged` event holding its number, when it was opened and
    merged, its merge commit, the team it came from, the stories it names and
    the feature it belongs to. The team is read from the marker the team
    chose: a label (`team:payments`), the CODEOWNERS owner of most of the
    files it changed, a branch prefix (`payments/…`) or a title prefix
    (`payments: …`). Titles and bodies are read for keys and never stored."""

    def __init__(self, http: Http, config: dict[str, Any], repository: str, root: Path,
                 read_keys: Callable[[str], set[str]]):
        self.http = http
        self.settings = config["ledger"]
        self.lookback = int(config["work_items"]["lookback_days"])
        self.pulls_are_items = config["work_items"].get("source") == "pull_requests"
        self.repository = repository
        self.read_keys = read_keys
        self.rules = codeowners_rules(root) if self.settings["team"]["marked_by"] == "codeowners" else []

    def merged(self, since: str | None) -> list[dict[str, Any]]:
        moment = (parse_time(since) - timedelta(days=1)) if since else (now_utc() - timedelta(days=self.lookback))
        found: list[dict[str, Any]] = []
        page = 1
        while True:
            items = self.http("GET", f"/repos/{self.repository}/pulls?state=closed&sort=updated"
                                     f"&direction=desc&per_page=100&page={page}", None)
            if not isinstance(items, list):
                break
            fresh = [p for p in items if p.get("updated_at") and parse_time(p["updated_at"]) >= moment]
            found.extend(p for p in fresh if p.get("merged_at"))
            if len(items) < 100 or len(fresh) < len(items):
                break
            page += 1
        return found

    def labelled(self, pull: dict[str, Any], prefix: str) -> str:
        for label in pull.get("labels") or []:
            name = str(label.get("name", ""))
            if prefix and name.lower().startswith(prefix.lower()):
                return slug(name[len(prefix):])
        return ""

    def all_labelled(self, pull: dict[str, Any], prefix: str) -> list[str]:
        found = []
        for label in pull.get("labels") or []:
            name = str(label.get("name", ""))
            if prefix and name.lower().startswith(prefix.lower()) and slug(name[len(prefix):]):
                found.append(slug(name[len(prefix):]))
        return sorted(set(found))

    def teams(self, pull: dict[str, Any]) -> tuple[list[str], list[str]]:
        """The teams a pull request names, and the names it gives that are not
        among the teams the configuration lists. A label can name several
        teams, and so can CODEOWNERS, where the first is the owner of most of
        the files changed."""
        how = self.settings["team"]
        names = {slug(n) for n in how.get("names") or []}
        marker = how["marked_by"]
        found: list[str] = []
        if marker == "label":
            found = self.all_labelled(pull, how.get("label_prefix", "team:"))
        elif marker in ("branch", "title"):
            text = str((pull.get("head") or {}).get("ref", "")) if marker == "branch" else str(pull.get("title", ""))
            match = TEAM_PREFIX.match(text)
            found = [slug(match.group(1))] if match and slug(match.group(1)) else []
        elif marker == "codeowners" and self.rules:
            files = self.http("GET", f"/repos/{self.repository}/pulls/{pull['number']}/files?per_page=100", None)
            counts = collections.Counter(
                owner for owner in (codeowner(self.rules, str(f.get("filename", "")))
                                    for f in (files if isinstance(files, list) else [])) if owner)
            found = [name for name, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]
        if not names:
            return found, []
        return [t for t in found if t in names], [t for t in found if t not in names]

    def team(self, pull: dict[str, Any]) -> str:
        found, _ = self.teams(pull)
        return found[0] if found else ""

    def events(self, since: str | None) -> list[dict[str, Any]]:
        events = []
        for asked, pull in enumerate(self.merged(since)):
            if asked >= ISSUE_LOOKUPS_PER_RUN:
                break
            number = pull["number"]
            head = str((pull.get("head") or {}).get("ref") or "")
            base = pull.get("base") or {}
            automated = str((pull.get("user") or {}).get("type", "")).lower() == "bot"
            # A bot's body is release notes and changelogs, so only its title and branch are read.
            text = "\n".join(str(v or "") for v in (pull.get("title"),
                                                    "" if automated else own_words(str(pull.get("body") or "")), head))
            stories = sorted(self.read_keys(text) - {f"GH-{number}"})
            if self.pulls_are_items:
                stories = [f"GH-{number}"]
            event = {
                "id": f"pull:{number}",
                "type": "pull_request.merged",
                "at": fmt_time(parse_time(pull["merged_at"])),
                "source": "github",
                "ref": f"PR-{number}",
                "links": stories,
                "started": fmt_time(parse_time(pull["created_at"])),
            }
            sha = str(pull.get("merge_commit_sha") or "")
            if re.fullmatch(r"[0-9a-f]{7,40}", sha):
                event["sha"] = sha
            teams, unlisted = self.teams(pull)
            if teams:
                event["team"] = teams[0]
            if len(teams) > 1:
                event["teams"] = teams
            if unlisted:
                event["unlisted_teams"] = unlisted
            if automated:
                event["automated"] = True
            # Where it merged, when that is not the default branch: a release branch, or
            # another pull request's branch in a stack. The head is kept so that a pull
            # request merged into this one's branch can be traced through it.
            if REF_NAME.fullmatch(head):
                event["head"] = head
            default = str((base.get("repo") or {}).get("default_branch") or "")
            into = str(base.get("ref") or "")
            if default and into and into != default and REF_NAME.fullmatch(into):
                event["base"] = into
            feature = self.labelled(pull, self.settings.get("feature_label_prefix", "feature:"))
            if feature:
                event["feature"] = feature
            login = slug((pull.get("user") or {}).get("login", ""))
            if self.settings.get("authors") and login:
                event["author"] = login
            events.append(event)
        return events


def median_hours(values: list[float]) -> float | None:
    return round(percentile(sorted(values), 0.5), 1) if values else None


def build_ledger(
    events: dict[str, dict[str, Any]],
    carried: dict[str, dict[str, str]],
    released_at: dict[str, dict[str, datetime]],
    horizon: datetime,
) -> dict[str, Any]:
    """Reconcile every merged pull request with the releases that carried it.

    `carried` maps, for each stop point (production, version, customer), a
    commit to the first release that shipped it; `released_at` gives each
    release's time. A pull request is carried by the release that shipped its
    merge commit. One that no release has shipped yet is awaiting release.
    """
    pulls: list[dict[str, Any]] = []
    heads: dict[str, list[dict[str, Any]]] = {}
    for event in sorted((e for e in events.values() if e["type"] == "pull_request.merged"),
                        key=lambda e: (e["at"], e["id"])):
        merged = parse_time(event["at"])
        if merged < horizon:
            continue
        row: dict[str, Any] = {
            "number": int(event["ref"].split("-")[-1]),
            "merged_at": event["at"],
            "started_at": event.get("started", event["at"]),
            "team": event.get("team", ""),
            "stories": event.get("links", []),
            "feature": event.get("feature", ""),
        }
        if event.get("author"):
            row["author"] = event["author"]
        if len(event.get("teams") or []) > 1:
            row["teams"] = list(event["teams"])
        if event.get("unlisted_teams"):
            row["unlisted_teams"] = list(event["unlisted_teams"])
        if event.get("automated"):
            row["automated"] = True
        if event.get("base"):
            row["into"] = event["base"]
        for stage in ("production", "version", "customer"):
            ref = carried.get(stage, {}).get(event.get("sha", ""))
            at = released_at.get(stage, {}).get(ref or "")
            if ref and at:
                row[stage] = {"ref": ref, "at": fmt_time(at)}
        heads.setdefault(event.get("head", ""), []).append(row)
        pulls.append(row)

    # A pull request merged into another's branch ships when that one does. Where
    # the outer one was squashed, the inner merge commit never reaches the default
    # branch, so the inner one is carried by whatever carried the outer.
    for _ in range(5):
        changed = False
        for row in pulls:
            if "into" not in row:
                continue
            outer = [o for o in heads.get(row["into"], []) if o is not row and o["merged_at"] >= row["merged_at"]]
            if not outer:
                continue
            row["via"] = outer[0]["number"]
            for stage in ("production", "version", "customer"):
                if stage not in row and stage in outer[0]:
                    row[stage] = dict(outer[0][stage])
                    changed = True
        if not changed:
            break
    for row in pulls:
        if "production" in row:
            merged = parse_time(row["merged_at"])
            shipped = parse_time(row["production"]["at"])
            row["hours_merge_to_production"] = round(max((shipped - merged).total_seconds(), 0) / 3600, 1)
            row["hours_start_to_production"] = round(
                max((shipped - parse_time(row["started_at"])).total_seconds(), 0) / 3600, 1)

    def teams_of(row: dict[str, Any]) -> list[str]:
        """Every team a pull request names; one that names several counts for each."""
        return row.get("teams") or [row["team"]]

    releases = []
    for stage in ("production", "version", "customer"):
        bundles: dict[str, list[dict[str, Any]]] = {}
        for row in pulls:
            if stage in row:
                bundles.setdefault(row[stage]["ref"], []).append(row)
        for ref, rows in bundles.items():
            releases.append({
                "ref": ref,
                "stage": stage,
                "at": rows[0][stage]["at"],
                "pull_requests": sorted(r["number"] for r in rows),
                "teams": sorted({t for r in rows for t in teams_of(r) if t}),
                "stories": sorted({k for r in rows for k in r["stories"]}),
                "features": sorted({r["feature"] for r in rows if r["feature"]}),
            })
    releases.sort(key=lambda r: (r["at"], r["stage"], r["ref"]))

    def summary(key: str, rows: list[dict[str, Any]], name: str = "") -> dict[str, Any]:
        done = [r for r in rows if "production" in r]
        return {
            key: name,
            "merged": len(rows),
            "released": len(done),
            "awaiting_release": len(rows) - len(done),
            "median_hours_merge_to_production": median_hours([r["hours_merge_to_production"] for r in done]),
            "median_hours_start_to_production": median_hours([r["hours_start_to_production"] for r in done]),
        }

    def grouped(key: str) -> list[dict[str, Any]]:
        groups: dict[str, list[dict[str, Any]]] = {}
        for row in pulls:
            for name in (teams_of(row) if key == "team" else [row[key]]):
                groups.setdefault(name, []).append(row)
        return [summary(key, rows, name) for name, rows in sorted(groups.items())]

    stories: dict[str, list[dict[str, Any]]] = {}
    for row in pulls:
        for key in row["stories"]:
            stories.setdefault(key, []).append(row)
    story_rows = []
    for key, rows in sorted(stories.items()):
        entry = summary("story", rows)
        entry["story"] = key
        entry["pull_requests"] = sorted(r["number"] for r in rows)
        entry["teams"] = sorted({t for r in rows for t in teams_of(r) if t})
        entry["features"] = sorted({r["feature"] for r in rows if r["feature"]})
        story_rows.append(entry)

    return {
        "pull_requests": pulls,
        "releases": releases,
        "teams": grouped("team"),
        "features": [f for f in grouped("feature") if f["feature"]],
        "stories": story_rows,
        # A bot's pull request has no team, story or feature to give, so it is counted
        # apart and not as a hole in the ledger. One that names a team the
        # configuration does not list is a hole with a known cause.
        "unassigned": {
            "without_team": sum(1 for r in pulls if not r["team"] and not r.get("automated")),
            "without_story": sum(1 for r in pulls if not r["stories"] and not r.get("automated")),
            "without_feature": sum(1 for r in pulls if not r["feature"] and not r.get("automated")),
            "automated": sum(1 for r in pulls if r.get("automated")),
            "team_not_listed": sum(1 for r in pulls if r.get("unlisted_teams") and not r["team"]),
            "unlisted_teams": sorted({t for r in pulls for t in r.get("unlisted_teams", [])}),
        },
    }


# --------------------------------------------------------------------------
# Calculation


def percentile(values: list[float], fraction: float) -> float:
    """Linear interpolation between closest ranks."""
    ordered = sorted(values)
    if not ordered:
        raise ValueError("no values")
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def month_bounds(month: str) -> tuple[datetime, datetime]:
    start = datetime.strptime(month + "-01", "%Y-%m-%d").replace(tzinfo=timezone.utc)
    following = (start + timedelta(days=32)).replace(day=1)
    return start, following


def periods(as_of: datetime, windows: list[int], first: datetime | None,
            sprints: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    found = []
    for days in windows:
        found.append(
            {"period": f"rolling-{days}d", "start": as_of - timedelta(days=days), "end": as_of, "ends": as_of}
        )
    if first is None:
        return found
    month = as_of.strftime("%Y-%m")
    months = []
    while len(months) < MONTHS_REPORTED:
        start, end = month_bounds(month)
        if end <= first:
            break
        months.append({"period": month, "start": start, "end": min(end, as_of), "ends": end})
        month = (start - timedelta(days=1)).strftime("%Y-%m")
    found += months
    settings = sprints or DEFAULT_CONFIG["sprints"]
    length = timedelta(days=int(settings["length_days"]))
    anchor = datetime.strptime(settings["start"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    start = anchor + length * ((as_of - anchor) // length)
    for _ in range(SPRINTS_REPORTED):
        end = start + length
        if end <= first:
            break
        found.append({"period": sprint_label(start), "start": start, "end": min(end, as_of), "ends": end})
        start -= length
    return found


def sprint_label(start: datetime) -> str:
    """The sprint that begins on a day, such as sprint-2026-12-14."""
    return "sprint-" + start.strftime("%Y-%m-%d")


def coverage(window: dict[str, Any], origin: datetime | None, as_of: datetime) -> tuple[dict[str, Any], bool]:
    """What part of a period a reading covers, in whole days, and whether it
    covers all of it. The record starts at `origin`: measured_from, or the
    first event when that is unset. Days are counted by date, and the as-of
    date counts as a whole day, so a reading does not move with the hour it is
    taken."""
    today = as_of.date()
    if window["period"].startswith("rolling-"):
        first_day, last_day = today - timedelta(days=int(window["period"][8:-1]) - 1), today
    else:
        first_day = window["start"].date()
        last_day = min((window["ends"] - timedelta(microseconds=1)).date(), today)
    begin = max(first_day, origin.date()) if origin is not None else first_day
    days = max((last_day - begin).days + 1, 0)
    covered = {"from": begin.isoformat(), "to": max(last_day, begin).isoformat(), "days": days}
    return covered, window["ends"] <= as_of and begin <= first_day


def plural(count: int, noun: str) -> str:
    return f"{count} {noun}{'' if count == 1 else 's'}"


def time_values(pairs: list[tuple[datetime, float]], start: datetime, end: datetime) -> list[float]:
    return [v for at, v in pairs if start <= at < end]


def compute(
    events: dict[str, dict[str, Any]],
    config: dict[str, Any],
    sources: list[dict[str, Any]],
    as_of: datetime,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Every reading, from the events alone."""
    events = counted(events, config)
    of_type: dict[str, list[dict[str, Any]]] = {}
    for event in events.values():
        of_type.setdefault(event["type"], []).append(event)
    deployments = sorted(of_type.get("deployment.succeeded", []), key=lambda e: (e["at"], e["id"]))
    deployed_at = {d["ref"]: parse_time(d["at"]) for d in deployments}
    times = [(deployed_at[d["ref"]], d) for d in deployments]

    def linked(kind: str) -> set[str]:
        return {link for e in of_type.get(kind, []) for link in e.get("links", [])}

    failed_refs = linked("failure.attributed")
    unplanned_refs = linked("deployment.unplanned")
    checks: dict[str, str] = {}
    for event in of_type.get("deployment.checked", []):
        for link in event.get("links", []):
            if checks.get(link) != "failed":
                checks[link] = event.get("kind", "")

    # Each work item's cycle time, placed at the deployment that carried it.
    # Every clock is also kept as (started, stopped or None, unit in seconds),
    # so a to-date reading can give the age of those still open.
    cycles: list[tuple[datetime, float]] = []
    clocks: dict[str, list[tuple[datetime, datetime | None]]] = {
        "cycle-time": [], "change-lead-time": [], "time-to-version": [],
        "time-to-customer": [], "failed-deployment-recovery-time": [],
    }
    for event in of_type.get("work_item.started", []):
        began = parse_time(event["at"])
        names = {event["ref"], *event.get("links", [])}  # the item, and the pull requests linked to it
        carrying = [at for at, d in times if names & set(d.get("links", [])) and at >= began]
        if carrying:
            cycles.append((carrying[0], (carrying[0] - began).total_seconds() / 86400))
        clocks["cycle-time"].append((began, carrying[0] if carrying else None))

    # Each commit's lead time to production, placed at the first deployment
    # from the one that shipped it onwards with no failed check: a deployment
    # whose check failed does not count as the change being in production
    # with its full CI passed.
    stop_for: dict[str, datetime] = {}
    passing: datetime | None = None
    require = config["deployments"].get("require_passed_checks", True)
    for at, d in reversed(times):
        if not (require and checks.get(d["ref"]) == "failed"):
            passing = at
        if passing is not None:
            stop_for[d["ref"]] = passing
    reached = {stage: {e["ref"]: parse_time(e["at"]) for e in of_type.get(kind, [])}
               for stage, kind in STAGE_EVENTS.items()}
    leads: list[tuple[datetime, float]] = []
    stage_leads: dict[str, list[tuple[datetime, float]]] = {stage: [] for stage in STAGES}
    for event in of_type.get("change.committed", []):
        if not event.get("links"):
            continue
        stage = event.get("kind", "")
        if stage in STAGES:
            stop = reached[stage].get(event["links"][0])
            into = stage_leads[stage]
        else:
            stop = stop_for.get(event["links"][0])
            into = leads
        written = parse_time(event["at"])
        if stop and stop >= written:
            into.append((stop, (stop - written).total_seconds() / 3600))
        clocks["time-to-" + stage if stage in STAGES else "change-lead-time"].append(
            (written, stop if stop and stop >= written else None))

    # Each failed deployment's recovery time, placed at the recovery.
    recovered: dict[str, datetime] = {}
    for event in of_type.get("failure.recovered", []):
        at = parse_time(event["at"])
        for ref in event.get("links", []):
            if ref in failed_refs and ref in deployed_at and at >= deployed_at[ref]:
                recovered[ref] = min(at, recovered.get(ref, at))
    recoveries = [(at, (at - deployed_at[ref]).total_seconds() / 3600) for ref, at in recovered.items()]
    # The deployment that recovered a failure was made to put it right, so it
    # is rework: the last deployment at or before the recovery and after the
    # failed one (for a revert, a fix or a passing check, the deployment that
    # shipped it; for a resolved incident, the last one before it was resolved).
    for ref, at in recovered.items():
        carrying = [d["ref"] for when, d in times if deployed_at[ref] < when <= at]
        if carrying:
            unplanned_refs.add(carrying[-1])
    attributed_at: dict[str, datetime] = {}
    for event in of_type.get("failure.attributed", []):
        for ref in event.get("links", []):
            if ref in deployed_at:
                at = parse_time(event["at"])
                attributed_at[ref] = min(at, attributed_at.get(ref, at))
    clocks["failed-deployment-recovery-time"] = [
        (deployed_at[ref], recovered.get(ref)) for ref in attributed_at]

    obligations = [
        (parse_time(e["at"]), e["type"] == "obligation.discharged")
        for kind in ("obligation.discharged", "obligation.outstanding")
        for e in of_type.get(kind, [])
    ]

    present = set(of_type)
    status_of = {s["id"]: s["status"] for s in sources}
    first = times[0][0] if times else None
    # Where the record starts, for what each reading covers: measured_from,
    # or the first event that is not the start of a clock (a commit or an item
    # started long before the record is history, not coverage).
    origin = measured_from(config)
    if origin is None:
        dated = [parse_time(e["at"]) for e in events.values() if e["type"] not in CLOCK_STARTS] or \
                [parse_time(e["at"]) for e in events.values()]
        origin = min(dated) if dated else None
    # Open clocks are aged to the start of the as-of day, so a to-date age
    # does not move with the hour it is taken.
    day_start = as_of.replace(hour=0, minute=0, second=0, microsecond=0)
    readings = []
    sprint_days = int(config.get("sprints", DEFAULT_CONFIG["sprints"])["length_days"])
    for definition in DEFINITIONS:
        blocked = source_block(definition, config, status_of, present)
        for window in periods(as_of, config["windows_days"], first, config.get("sprints")):
            start, end = window["start"], window["end"]
            span, complete = coverage(window, origin, as_of)
            reading: dict[str, Any] = {
                "measure": definition["id"],
                "definition_version": definition["version"],
                "period": window["period"],
                "value": None,
                "n": 0,
                "status": "ok",
                "covered": span,
                "complete": complete,
            }
            in_window = [d for at, d in times if start <= at < end]
            enough = None  # None: judged by the definition's minimum evidence
            measure = definition["id"]
            if definition["measure_kind"] == "time":
                pairs = {"cycle-time": cycles, "change-lead-time": leads,
                         "time-to-version": stage_leads["version"],
                         "time-to-customer": stage_leads["customer"],
                         "failed-deployment-recovery-time": recoveries}[measure]
                values = time_values(pairs, start, end)
                reading["n"] = len(values)
                reading["aggregates"] = {"median": None, "p85": None}
                if values:
                    reading["aggregates"] = {
                        "median": round(percentile(values, 0.5), 2),
                        "p85": round(percentile(values, 0.85), 2),
                    }
                    reading["value"] = reading["aggregates"]["median"]
            elif measure == "deployment-frequency":
                # Read over the part of the period the deployment record
                # covers, once it covers the whole period or at least a week.
                reading["n"] = len(in_window)
                covered_from = max(start, first) if first is not None else end
                # Whole days, so a reading does not move with the hour it is taken.
                covered = math.ceil((end - covered_from).total_seconds() / 86400 - 1e-9)
                # Read from the first day the record covers; a period the record
                # does not cover in full is marked as to date (complete false).
                enough = first is not None and covered > 0
                if enough:
                    reading["value"] = round(len(in_window) / (covered / sprint_days), 2)
            else:
                if measure == "change-failure-rate":
                    population = in_window
                    hits = [d for d in population if d["ref"] in failed_refs]
                elif measure == "rework-rate":
                    population = in_window
                    hits = [d for d in population if d["ref"] in unplanned_refs]
                elif measure == "releases-past-failed-check":
                    population = [d for d in in_window if d["ref"] in checks]
                    hits = [d for d in population if checks[d["ref"]] == "failed"]
                else:  # obligations-discharged
                    population = [ok for at, ok in obligations if start <= at < end]
                    hits = [ok for ok in population if ok]
                reading["n"] = len(population)
                reading["numerator"] = len(hits)
                reading["denominator"] = len(population)
                if population:
                    reading["value"] = round(100 * len(hits) / len(population), 1)
            if blocked:
                reading["status"] = blocked
            elif enough is False or (enough is None and reading["n"] < definition["quality"]["min_evidence"]):
                reading["status"] = "insufficient_evidence"
            if reading["status"] == "insufficient_evidence":
                to_date = to_date_value(definition, reading, values if definition["measure_kind"] == "time" else [],
                                        clocks.get(measure, []), min(end, day_start),
                                        # no deployment at all is a missing record, not a quiet one
                                        span["days"] if first is not None else 0)
                if to_date:
                    reading["to_date"] = to_date
            if reading["status"] != "ok":
                reading["value"] = None
                if "aggregates" in reading:
                    reading["aggregates"] = {"median": None, "p85": None}
            if re.fullmatch(r"[0-9]{4}-[0-9]{2}", window["period"]):
                reading["evidence"] = f"{EVENTS_DIR}/{window['period']}.jsonl"
            readings.append(reading)

    linked_keys = {k for d in deployments for k in d.get("links", [])}
    started = {k for e in of_type.get("work_item.started", []) for k in (e["ref"], *e.get("links", []))}
    issues = {e["ref"] for kind in ("work_item.started", "work_item.done") for e in of_type.get(kind, [])}
    with_items = [d for d in deployments if d.get("links")]
    checked = config["checks"]["source"] != "none" or "deployment.checked" in present
    quality: dict[str, Any] = {
        "deployments": len(deployments),
        "deployments_without_work_items": (
            round(1 - len(with_items) / len(deployments), 3) if deployments else None
        ),
        # On GitHub a commit's `#12` may be an issue or a pull request, and a squash merge
        # ends every subject with its pull request's number. Only a number the tracker
        # has shown to be an issue is a work item, so only those can lack a start.
        "work_items_without_start": (
            len({k for k in linked_keys if k not in started and (config["work_items"]["source"] != "github" or k in issues)})
            if config["work_items"]["source"] != "none" else None
        ),
        "versions": len(of_type.get("version.released", [])),
        "customer_releases": len(of_type.get("customer.released", [])),
        "deployments_held_by_failed_check": (
            len([d for d in deployments if checks.get(d["ref"]) == "failed"])
            if config["deployments"].get("require_passed_checks", True) else 0
        ),
        "failures_attributed": len(of_type.get("failure.attributed", [])),
        "failures_unrecovered": len({r for r in failed_refs if r in deployed_at} - set(recovered)),
        "deployments_without_check_result": (
            round(1 - len([d for d in deployments if d["ref"] in checks]) / len(deployments), 3)
            if deployments and checked else None
        ),
    }
    return readings, quality


def to_date_value(definition: dict[str, Any], reading: dict[str, Any], values: list[float],
                  clocks: list[tuple[datetime, datetime | None]], end: datetime,
                  covered_days: int) -> dict[str, Any] | None:
    """What is known so far of a reading with too little evidence to be read,
    marked as such. It is never compared, trended or gated on: the reading's
    own value stays empty."""
    kind = definition["measure_kind"]
    if kind == "time":
        if values:
            return {"value": round(percentile(values, 0.5), 2), "n": len(values),
                    "basis": f"median of {len(values)} so far"}
        per = 86400 if definition["unit"] == "days" else 3600
        ages = [(end - began).total_seconds() / per for began, stopped in clocks
                if began < end and (stopped is None or stopped >= end)]
        if not ages:
            return None
        return {"value": round(percentile(ages, 0.5), 2), "n": len(ages), "open": len(ages),
                "basis": f"median age of {len(ages)} still open"}
    if kind == "count":
        return None  # deployment frequency is read from the first day the record covers
    if not reading.get("denominator"):
        return None
    return {"value": round(100 * reading["numerator"] / reading["denominator"], 1), "n": reading["n"],
            "numerator": reading["numerator"], "denominator": reading["denominator"],
            "basis": f"{reading['numerator']} of {reading['denominator']} so far"}


def source_block(
    definition: dict[str, Any],
    config: dict[str, Any],
    status_of: dict[str, str],
    present: set[str] | None = None,
) -> str | None:
    """Why a measure cannot be read at all, or None when its sources answered."""
    present = present or set()
    for need in definition["requires"]:
        if need == "work_items" and config["work_items"]["source"] == "none":
            return "no_source"
        if need == "checks" and config["checks"]["source"] == "none" and "deployment.checked" not in present:
            return "no_source"
        if need == "obligations" and not present & {"obligation.discharged", "obligation.outstanding"}:
            return "no_source"
        for stage in STAGES:
            if (need == f"{stage}_releases" and config["stages"][stage]["source"] == "none"
                    and STAGE_EVENTS[stage] not in present):
                return "no_source"
        status = status_of.get(need)
        if status and status != "ok":
            return "source_failed"
    return None


# --------------------------------------------------------------------------
# Collection

REBUILT = ("tags", "handovers", "derived")


def carried_releases(stage: str, events: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """The releases a full collection read from the code host, as kept in the
    store, for a collection that asks no outside service."""
    return [{"ref": e["ref"], "at": parse_time(e["at"]), "sha": e.get("sha", "")}
            for e in events.values() if e["type"] == STAGE_EVENTS[stage] and e["source"] == "github"]


def carried_state(previous: dict[str, dict[str, Any]], state: dict[str, Any]) -> dict[str, Any]:
    """A source's state as the last full collection left it, or this one's
    when there is none."""
    return previous.get(state["id"], state)


def collect(
    root: Path,
    http: Http | None = None,
    store: Path | None = None,
    checks_http: Http | None = None,
    history: str = "HEAD",
    on_commit: bool = False,
    ledger_http: Http | None = None,
    no_secrets: bool = False,
) -> dict[str, Any]:
    """Read every source, rebuild the events and return the measures document.

    `on_commit` is the light collection run after every commit: it reads the
    repository's own records (git, tags, handovers and recorded events) and
    asks no outside service, so it needs no credentials. The work tracker,
    the check results and releases published on the code host keep the
    events and the state the last full collection left.

    `no_secrets` is the collection a branch is allowed: it reads everything
    the run's own token reaches, and a tracker that needs a stored secret
    (Jira) keeps the events and the state the default branch's run left.

    `root` is the repository whose history is read; `store` is the checkout
    holding the shared measures files, normally a temporary worktree of the
    remote's default branch. `http` replaces the Jira client and
    `checks_http` the GitHub client in tests. `history` names the branch the
    changes are made on, which differs from the store's when the measures
    are kept on a branch of their own.
    """
    store = store or root
    config = load_config(store)
    events = load_events(store)
    as_of = now_utc()
    previous = read_json(store / MEASURES_DIR / OUTPUT_FILE)
    previous_sources = {s["id"]: s for s in (previous or {}).get("sources", [])}
    sources: list[dict[str, Any]] = []

    # Everything derived from git and the handovers is rebuilt from scratch on each run.
    events = {k: v for k, v in events.items() if v["source"] not in REBUILT}
    view = live_events(events)  # what a reading may count: nothing withdrawn
    projects = key_reader(config, root)
    deploy = config["deployments"]
    source_name = deploy["source"]
    raw: list[dict[str, Any]] = []
    deploy_status = {"id": "deployments", "adapter": source_name, "status": "ok", "last_sync": fmt_time(as_of)}
    try:
        if source_name == "tags":
            raw = deployments_from_tags(root, deploy["tag_pattern"])
        elif source_name == "handovers":
            raw = deployments_from_handovers(root, deploy["handover_glob"])
        elif source_name == "recorded":
            raw = [
                {"ref": e["ref"], "at": parse_time(e["at"]), "sha": e.get("sha", "")}
                for e in view.values()
                if e["type"] == "deployment.succeeded" and e["source"] == "recorded"
            ]
        else:
            raise SourceError("not_configured", f"unknown deployment source {source_name!r}")
    except SourceError as error:
        deploy_status.update(status=error.status, detail=error.detail)
    linked, shipped = link_deployments(root, raw, projects)
    for deployment in linked:
        event = deployment_event(deployment, source_name)
        if source_name == "recorded":
            event["sha"] = deployment.get("sha", "")
        events[event["id"]] = event
        if deployment.get("checks"):
            check = check_event(deployment["ref"], deployment["at"], deployment["checks"], "handovers")
            events[check["id"]] = check
    sources.append(deploy_status)

    known = {d["ref"]: d.get("sha", "") for d in linked if d.get("sha")}
    carried: dict[str, dict[str, str]] = {"production": shipped}
    released_at: dict[str, dict[str, datetime]] = {"production": {d["ref"]: d["at"] for d in linked}}
    stage_derived: list[dict[str, Any]] = []
    for stage in STAGES:
        settings = config["stages"][stage]
        if settings.get("source", "none") == "none":
            continue
        state = {"id": f"{stage}_releases", "adapter": settings["source"], "status": "ok",
                 "last_sync": fmt_time(as_of)}
        try:
            if on_commit and settings["source"] == "releases":
                releases = carried_releases(stage, view)
                state = carried_state(previous_sources, state)
            else:
                releases = stage_releases(root, stage, settings, view, known, checks_http)
        except SourceError as error:
            state.update(status=error.status, detail=error.detail)
            releases = []
        staged, stage_shipped = link_deployments(root, releases, projects)
        carried[stage] = stage_shipped
        released_at[stage] = {r["ref"]: r["at"] for r in staged}
        for release in staged:
            # An event names where it was read from: published releases are read from the code host.
            event = stage_event(stage, release, "github" if settings["source"] == "releases" else settings["source"])
            prior = events.get(event["id"])
            if prior and prior["source"] == "recorded":
                event["links"] = sorted(set(event["links"]) | set(prior.get("links", [])))
            events[event["id"]] = event
            if stage == "version" and release.get("sha"):
                known.setdefault(release["ref"], release["sha"])
        stage_derived += change_events(staged, stage)
        sources.append(state)

    derived = (
        stage_derived
        + failures_from_git(root, linked, shipped, config, history)
        + change_events(linked)
        + unplanned_events(linked, config)
        + obligations_from_handovers(root, deploy["handover_glob"], {d["ref"]: d["at"] for d in linked})
    )
    for event in derived:
        events.setdefault(event["id"], event)

    tracker = config["work_items"]["source"]
    if (on_commit and tracker in ("jira", "github", "pull_requests")) or (no_secrets and tracker == "jira"):
        if "work_items" in previous_sources:
            sources.append(previous_sources["work_items"])
    elif tracker in ("jira", "github", "pull_requests"):
        state = {"id": "work_items",
                 "adapter": {"jira": "jira-cloud", "github": "github-issues"}.get(tracker, "github-pulls"),
                 "status": "ok", "last_sync": fmt_time(as_of)}
        try:
            adapter: Any
            if tracker == "jira":
                adapter = JiraAdapter(http, config) if http else jira_from_env(config)
            else:
                repository = github_repository(root, config["work_items"].get("repository", ""),
                                               "work_items.repository")
                kind = GitHubIssuesAdapter if tracker == "github" else GitHubPullsAdapter
                adapter = kind(http or github_http(), config, repository, branch_starts(root))
            since = previous_sources.get("work_items", {}).get("cursor")
            for event in adapter.work_item_events(since):
                events[event["id"]] = event
            for event in adapter.incident_events():
                events[event["id"]] = event
            state["cursor"] = fmt_time(as_of)
        except SourceError as error:
            state.update(status=error.status, detail=error.detail)
            prior = previous_sources.get("work_items", {})
            if prior.get("cursor"):
                state["cursor"] = prior["cursor"]
            if prior.get("last_sync"):
                state["last_sync"] = prior["last_sync"]
        sources.append(state)

    ledger_on = config["ledger"]["source"] == "github"
    if ledger_on and on_commit:
        if "ledger" in previous_sources:
            sources.append(previous_sources["ledger"])
    elif ledger_on:
        state = {"id": "ledger", "adapter": "github-pulls", "status": "ok", "last_sync": fmt_time(as_of)}
        try:
            repository = github_repository(root, config["ledger"].get("repository", ""), "ledger.repository")
            reader = GitHubLedger(ledger_http or checks_http or github_http(), config, repository, root, projects)
            for event in reader.events(previous_sources.get("ledger", {}).get("cursor")):
                events[event["id"]] = event
            state["cursor"] = fmt_time(as_of)
        except SourceError as error:
            state.update(status=error.status, detail=error.detail)
            prior = previous_sources.get("ledger", {})
            for kept in ("cursor", "last_sync"):
                if prior.get(kept):
                    state[kept] = prior[kept]
        sources.append(state)

    obligation_checks = config["obligations"]["names"] if config["obligations"]["source"] == "checks" else []
    if obligation_checks and config["checks"]["source"] != "github":
        sources.append({"id": "obligations", "adapter": "checks", "status": "not_configured",
                        "last_sync": fmt_time(as_of), "detail": "obligations are read from checks, and checks.source is none"})
        obligation_checks = []
    if on_commit and config["checks"]["source"] == "github":
        for kept in ("checks", "obligations"):
            if kept in previous_sources and (kept == "checks" or obligation_checks):
                sources.append(previous_sources[kept])
    elif config["checks"]["source"] == "github":
        state = {"id": "checks", "adapter": "github", "status": "ok", "last_sync": fmt_time(as_of),
                 "counting": sorted(config["checks"]["names"])}
        # A result is a judgement of the checks that counted when it was read. When the
        # team names different ones, every result read from the code host is read again.
        if previous_sources.get("checks", {}).get("counting", []) != state["counting"]:
            events = {k: v for k, v in events.items()
                      if not (v["type"] == "deployment.checked" and v["source"] == "github")}
        try:
            if checks_http:
                reader = GitHubChecks(checks_http, config["checks"].get("repository") or "o/r", config["checks"]["names"])
            else:
                reader = github_from_env(root, config)
            known = {e["ref"] for e in events.values() if e["type"] == "deployment.checked"}
            obliged = {link for e in events.values() if e["type"].startswith("obligation.") and e["source"] == "github"
                       for link in e.get("links", [])}
            horizon = as_of - timedelta(days=int(config["work_items"]["lookback_days"]))
            asked = 0
            for deployment in sorted(linked, key=lambda d: d["at"], reverse=True):
                if asked >= CHECK_LOOKUPS_PER_RUN or deployment["at"] < horizon:
                    break
                need_check = deployment["ref"] not in known
                need_obligations = bool(obligation_checks) and deployment["ref"] not in obliged
                if not (need_check or need_obligations) or not re.fullmatch(r"[0-9a-f]{7,40}", deployment.get("sha", "")):
                    continue
                asked += 1
                outcomes = reader.outcomes(deployment["sha"])
                outcome = reader.result(deployment["sha"], outcomes) if need_check else None
                if outcome:
                    check = check_event(deployment["ref"], deployment["at"], outcome, "github")
                    events[check["id"]] = check
                if need_obligations:
                    for event in obligations_from_outcomes(deployment, obligation_checks, outcomes):
                        events[event["id"]] = event
        except SourceError as error:
            state.update(status=error.status, detail=error.detail)
            prior = previous_sources.get("checks", {})
            if prior.get("last_sync"):
                state["last_sync"] = prior["last_sync"]
        sources.append(state)
        if obligation_checks:
            sources.append({"id": "obligations", "adapter": "checks", "status": state["status"],
                            "last_sync": state["last_sync"]})

    if "failed_checks" in config["failures"]["sources"]:
        for event in failures_from_checks(live_events(events), linked):
            events[event["id"]] = event

    incidents = [e for e in live_events(events).values() if e["type"] == "incident.opened"]
    resolved = {e["ref"]: e["at"] for e in live_events(events).values() if e["type"] == "incident.resolved"}
    for event in failures_from_incidents(
        incidents, linked, config["failures"]["attribution_window_days"], resolved
    ):
        events[event["id"]] = event

    readings, quality = compute(live_events(events), config, sources, as_of)
    for problem in config_errors(config):
        print(f"measures: {problem}; left out of the measures file", file=sys.stderr)
    ticket_address = tracker_block(root, config)
    document = {
        "$schema": SCHEMA_URL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": fmt_time(as_of),
        "as_of": as_of.strftime("%Y-%m-%d"),
        "generator": {"name": "sloop-measures", "version": GENERATOR_VERSION},
        "sources": sources,
        **({"tracker": ticket_address} if ticket_address else {}),
        "definitions": [
            {k: v for k, v in d.items() if k != "requires"} for d in DEFINITIONS
        ],
        "readings": readings,
        "quality": quality,
    }
    if ledger_on:
        horizon = as_of - timedelta(days=int(config["work_items"]["lookback_days"]))
        document["ledger"] = build_ledger(live_events(events), carried, released_at, horizon)
    return {"document": document, "events": events}


def read_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def comparable(document: dict[str, Any] | None) -> str:
    """The document without the fields that change on every run."""
    if document is None:
        return ""
    copy = json.loads(json.dumps(document))
    # as_of stays: a collection on a new day rewrites the file, so its time is
    # the time of the last collection and a stalled schedule shows.
    copy.pop("generated_at", None)
    for source in copy.get("sources", []):
        source.pop("last_sync", None)
        source.pop("cursor", None)
    return json.dumps(copy, sort_keys=True)


def write_document(root: Path, document: dict[str, Any]) -> bool:
    path = root / MEASURES_DIR / OUTPUT_FILE
    if comparable(read_json(path)) == comparable(document):
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return True


# --------------------------------------------------------------------------
# Validation: the subset of JSON Schema that measures.schema.json uses


def validate(value: Any, schema: dict[str, Any], root: dict[str, Any], path: str = "$") -> list[str]:
    if "$ref" in schema:
        name = schema["$ref"].split("/")[-1]
        return validate(value, root["$defs"][name], root, path)
    errors: list[str] = []
    kinds = schema.get("type")
    if kinds:
        kinds = kinds if isinstance(kinds, list) else [kinds]
        checks = {
            "object": lambda v: isinstance(v, dict),
            "array": lambda v: isinstance(v, list),
            "string": lambda v: isinstance(v, str),
            "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
            "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
            "null": lambda v: v is None,
            "boolean": lambda v: isinstance(v, bool),
        }
        if not any(checks[k](value) for k in kinds):
            return [f"{path}: expected {' or '.join(kinds)}"]
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} is not one of {schema['enum']}")
    if isinstance(value, str) and "pattern" in schema and not re.search(schema["pattern"], value):
        errors.append(f"{path}: {value!r} does not match {schema['pattern']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: below {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: above {schema['maximum']}")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing {key}")
        properties = schema.get("properties", {})
        for key, item in value.items():
            if key in properties:
                errors.extend(validate(item, properties[key], root, f"{path}.{key}"))
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}: unexpected field {key}")
    if isinstance(value, list) and "items" in schema:
        for index, item in enumerate(value):
            errors.extend(validate(item, schema["items"], root, f"{path}[{index}]"))
    return errors


def load_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def validate_all(root: Path) -> list[str]:
    schema = load_schema()
    document = read_json(root / MEASURES_DIR / OUTPUT_FILE)
    if document is None:
        return [f"{MEASURES_DIR}/{OUTPUT_FILE} does not exist"]
    errors = validate(document, schema, schema)
    browse = (document.get("tracker") or {}).get("browse_url") if isinstance(document.get("tracker"), dict) else None
    if isinstance(browse, str) and len(BROWSE_PLACEHOLDER.findall(browse)) != 1:
        errors.append(f"$.tracker.browse_url: {browse!r} must carry exactly one placeholder, {{key}} or {{number}}")
    config_path = root / MEASURES_DIR / CONFIG_FILE
    if config_path.exists():
        errors.extend(f"{MEASURES_DIR}/{CONFIG_FILE}: {e}" for e in config_errors(load_config(root)))
    for index, reading in enumerate(document.get("readings") or []):
        if isinstance(reading, dict) and "to_date" in reading and reading.get("status") != "insufficient_evidence":
            errors.append(f"$.readings[{index}].to_date: only a reading with insufficient evidence carries a to-date value")
    major = str(document.get("schema_version", "0")).split(".")[0]
    if major != SCHEMA_VERSION.split(".")[0]:
        errors.append(f"$.schema_version: this collector reads {SCHEMA_VERSION.split('.')[0]}.x only")
    event_schema = {"$ref": "#/$defs/event"}
    for path in sorted((root / MEASURES_DIR / EVENTS_DIR).glob("*.jsonl")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                errors.extend(validate(json.loads(line), event_schema, schema, f"{path.name}:{number}"))
    return errors + event_clashes(root)


def event_clashes(root: Path) -> list[str]:
    """What the schema cannot see: one identifier on two lines, one step of a
    change recorded from two branches, and one claim held by two open runs.
    The store is never edited by hand, so these are read as the files stand."""
    clashes: list[str] = []
    seen: dict[str, str] = {}
    for path in sorted((root / MEASURES_DIR / EVENTS_DIR).glob("*.jsonl")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            ident = json.loads(line).get("id", "")
            where = f"{path.name}:{number}"
            if ident in seen:
                clashes.append(f"{where}: duplicate event id {ident}, first at {seen[ident]}")
            else:
                seen[ident] = where
    events = live_events(load_events(root))
    branches: dict[tuple[str, str], set[str]] = {}
    for event in events.values():
        if event["type"] == "loop.step" and event.get("branch"):
            branches.setdefault((event["ref"], event["kind"]), set()).add(event["branch"])
    for (change, kind), found in sorted(branches.items()):
        if len(found) > 1:
            clashes.append(f"change {change}: {kind} recorded from branches {', '.join(sorted(found))}")
    holders: dict[str, list[str]] = {}
    for change, run in run_states(events).items():
        if run["open"]:
            for claim in run["claims"]:
                holders.setdefault(claim, []).append(change)
    for claim, changes in sorted(holders.items()):
        if len(changes) > 1:
            clashes.append(f"{claim} claimed by open runs {', '.join(sorted(changes))}")
    return clashes


# --------------------------------------------------------------------------
# Status


def landed_changes(root: Path, history: str, config: dict[str, Any]) -> dict[str, str]:
    """Each change whose record is on the default branch, and when it first
    landed there. Read from git, so a change nobody recorded a step for is
    seen too. Empty where the team has not said where its records are kept."""
    pattern = config.get("runs", {}).get("records", "")
    if not pattern:
        return {}
    problem = run_records_problem(pattern)
    if problem:
        raise SourceError("not_configured", problem)
    before, after = (re.escape(part).replace(r"\*", "[^/]*") for part in pattern.split("{change}"))
    # A folder of records, changes/{change}/, matches whatever the folder holds.
    named = re.compile(before + r"([A-Za-z0-9][A-Za-z0-9._-]*?)" + after + (".*" if pattern.endswith("/") else ""))
    folder = pattern.split("{change}")[0].rpartition("/")[0].split("*")[0] or "."
    try:
        since = day_start(config["runs"].get("from")) or measured_from(config)
    except ValueError as error:
        raise SourceError("not_configured", f"{error} must be a day written YYYY-MM-DD") from None
    landed: dict[str, str] = {}
    # Oldest first along the default branch, so a record renamed later keeps the day it landed.
    log = git(root, "-c", "core.quotePath=false", "log", "--first-parent", "-m", "--reverse", "--no-renames",
              "--diff-filter=A", "--name-only", "--format=%x00%cI", history, "--", folder)
    for entry in log.split("\0")[1:]:
        at, *paths = entry.split("\n")
        for path in paths:
            match = named.fullmatch(path)
            if match:
                landed.setdefault(match.group(1), fmt_time(parse_time(at)))
    return {change: at for change, at in sorted(landed.items()) if since is None or parse_time(at) >= since}


def unrecorded_changes(events: dict[str, dict[str, Any]], landed: dict[str, str]) -> dict[str, dict[str, Any]]:
    """The landed changes whose run cannot be waited for, because it recorded
    no release. One with no step at all is held to the same day a release
    would give it; one still recording its steps is named and not yet late."""
    runs = run_states(events)
    return {
        change: {"landed": at, "steps": change in runs,
                 "verdict_due": "" if change in runs else fmt_time(parse_time(at) + VERDICT_GRACE)}
        for change, at in landed.items()
        if change not in runs or not (runs[change]["released"] or runs[change]["closed"])
    }


def status_report(root: Path, landed: dict[str, str] | None = None) -> tuple[list[str], dict[str, Any]]:
    document = read_json(root / MEASURES_DIR / OUTPUT_FILE)
    if document is None:
        return (
            [
                "No measures file in this repository.",
                "Say \"initialise the measures\", or run: measures.py init",
            ],
            {"present": False},
        )
    now = now_utc()
    age = (now - parse_time(document["generated_at"])).total_seconds()
    lines = [f"Measures as of {document['as_of']}, written by sloop-measures {document['generator']['version']}."]
    summary: dict[str, Any] = {"present": True, "age_seconds": int(age), "measures": {}, "sources": {}}
    errors = validate_all(root)
    if errors:
        lines.append(f"The file does not match its schema ({len(errors)} problems); first: {errors[0]}")
    for source in document["sources"]:
        note = f" ({source['detail']})" if source.get("detail") else ""
        lines.append(f"Source {source['id']} via {source['adapter']}: {source['status']}{note}, last answered {source['last_sync']}.")
        summary["sources"][source["id"]] = source["status"]
    for definition in document["definitions"]:
        max_age = definition["quality"]["max_age_seconds"]
        current = [
            r for r in document["readings"]
            if r["measure"] == definition["id"] and r["period"].startswith("rolling-")
        ]
        for reading in current:
            status = "stale" if age > max_age else reading["status"]
            if status == "ok":
                shown = shown_value(definition, reading)
            else:
                shown = f"cannot be read: {status.replace('_', ' ')} (n={reading['n']})"
                to_date = reading.get("to_date")
                if status == "insufficient_evidence" and to_date:
                    shown += f"; to date, not for comparison: {to_date['value']} ({to_date['basis']})"
            if reading.get("complete") is False and reading.get("covered"):
                shown += f" [to date: {reading['covered']['days']} days measured]"
            lines.append(f"{definition['label']}, {reading['period']}: {shown}.")
            summary["measures"][f"{definition['id']}/{reading['period']}"] = status
    quality = document["quality"]
    if quality.get("deployments_without_work_items") is not None:
        lines.append(
            f"{round(100 * quality['deployments_without_work_items'])}% of {quality['deployments']} "
            "deployments carry no work item key."
        )
    if quality.get("deployments_without_check_result") is not None:
        lines.append(
            f"{round(100 * quality['deployments_without_check_result'])}% of deployments have no check result."
        )
    if quality.get("failures_unrecovered"):
        lines.append(f"{quality['failures_unrecovered']} failed deployments have no recovery recorded.")
    lines.insert(1, f"Last collected {document['generated_at']}, {age_words(age)} ago.")
    summary["stale"] = age > STALE_AFTER.total_seconds()
    if summary["stale"]:
        lines.insert(2, f"Stale: the readings were last collected {age_words(age)} ago, more than two days; "
                        "the scheduled collection may not have run.")
    events = live_events(load_events(root))
    runs = loop_runs(events)
    summary["runs"] = {}
    for change, steps in runs.items():
        kinds = [s["kind"] for s in steps]
        fixes = kinds.count("fix")
        done = "verdict" in kinds
        backfilled = len([s for s in steps if s.get("backfilled")])
        lines.append(
            f"S Loop run {change}: {len(steps)} steps, {fixes} fixes, "
            f"{'closed by its verdict' if done else 'last step ' + kinds[-1]} ({steps[0]['at']} to {steps[-1]['at']})"
            + (f"; {backfilled} backfilled." if backfilled else ".")
        )
        summary["runs"][change] = {"steps": kinds, "fixes": fixes, "closed": done, "backfilled": backfilled}
    for change, run in run_states(events).items():
        if run["released"] and not run["closed"]:
            waited = (now - parse_time(run["released"])).total_seconds()
            overdue = now > parse_time(run["verdict_due"])
            lines.append(f"Released with no verdict: run {change}, released {run['released']}, "
                         f"waiting {age_words(waited)}; "
                         + (f"overdue since {run['verdict_due']}." if overdue else f"due by {run['verdict_due']}."))
            summary["runs"][change]["waiting_seconds"] = int(waited)
            summary["runs"][change]["verdict_due"] = run["verdict_due"]
            summary["runs"][change]["overdue"] = overdue
    missing, _ = unrecorded_lines(events, landed or {}, now)
    lines += missing
    summary["unrecorded_changes"] = unrecorded_changes(events, landed or {})
    return lines, summary


def unrecorded_lines(events: dict[str, dict[str, Any]], landed: dict[str, str], now: datetime) -> tuple[list[str], bool]:
    """A line for each landed change with no release recorded, and whether any is overdue."""
    lines, overdue = [], False
    for change, found in unrecorded_changes(events, landed).items():
        if found["steps"]:
            lines.append(f"Change {change}: its record landed {found['landed']} and its run has no release step; "
                         "record the release once it is real.")
            continue
        late = now > parse_time(found["verdict_due"])
        overdue = overdue or late
        lines.append(f"Change {change}: its record landed {found['landed']} and no step of its run was recorded; "
                     + (f"its verdict is overdue since {found['verdict_due']}. Read its signal, and record its "
                        "release and its verdict now." if late else f"its verdict is due by {found['verdict_due']}."))
    return lines, overdue


def verdicts_report(root: Path, now: datetime, landed: dict[str, str] | None = None) -> tuple[list[str], bool]:
    """Each run released with no verdict, when its verdict is due, and
    whether any is overdue. A run does not end at its release. `landed` adds
    the changes on the default branch whose run recorded nothing."""
    events = live_events(load_events(root))
    lines, overdue = unrecorded_lines(events, landed or {}, now)
    for change, run in run_states(events).items():
        if not run["released"] or run["closed"]:
            continue
        late = now > parse_time(run["verdict_due"])
        overdue = overdue or late
        lines.append(f"Run {change}: released {run['released']} with no verdict; "
                     + (f"overdue since {run['verdict_due']}. Read its signal and record its verdict now."
                        if late else f"due by {run['verdict_due']}."))
    return (lines or ["No run is waiting for a verdict."]), overdue


def age_words(seconds: float) -> str:
    """An age in whole days from a day on, in whole hours below."""
    days = int(seconds // 86400)
    if days >= 1:
        return f"{days} day{'s' if days > 1 else ''}"
    hours = int(seconds // 3600)
    return f"{hours} hour{'s' if hours != 1 else ''}"


# What a rate's numerator and denominator count, for the status report.
COUNTED = {
    "change-failure-rate": "deployments",
    "rework-rate": "deployments",
    "releases-past-failed-check": "checked deployments",
    "obligations-discharged": "obligations",
}


def shown_value(definition: dict[str, Any], reading: dict[str, Any]) -> str:
    """A reading's value in plain words."""
    kind = definition["measure_kind"]
    if kind == "time":
        agg = reading["aggregates"]
        return f"median {agg['median']} {definition['unit']}, 85th percentile {agg['p85']}"
    if kind == "count":
        return f"{reading['value']} {definition['unit']} ({reading['n']} in the period)"
    counted = COUNTED.get(definition["id"], "records")
    return f"{reading['value']}% ({reading['numerator']} of {reading['denominator']} {counted})"


# --------------------------------------------------------------------------
# Recording events from a pipeline or by hand


def step_event(change: str, step: str, at: datetime, sha: str = "", links: list[str] | None = None,
               branch: str = "", claims: list[str] | None = None, recorded: datetime | None = None,
               reason: str = "", verdict_due: str = "") -> dict[str, Any]:
    """One step of an S Loop run. A run is read back as every step recorded
    against its change, in time order; a fix is a step of its own, linked to
    the finding or failed check it answers. A scope step carries the
    identifiers the run claims; every step keeps the branch it was recorded
    from and when it was recorded, and one recorded well after it ended is
    marked as backfilled, with its reason."""
    linked = sorted(set(links or []))
    # Two fixes made in one commit share a time; the findings they answer keep them apart.
    ident = f"step:{change}:{step}:{fmt_time(at)}" + (":" + "+".join(linked) if linked else "")
    event = {
        "id": ident,
        "type": "loop.step",
        "at": fmt_time(at),
        "source": "recorded",
        "ref": change,
        "kind": step,
        "links": linked,
    }
    if sha:
        event["sha"] = sha
    if branch:
        event["branch"] = branch
    if claims:
        event["claims"] = sorted(set(claims))
    if verdict_due:
        event["verdict_due"] = verdict_due
    if recorded is not None:
        event["recorded_at"] = fmt_time(recorded)
        if recorded - at > BACKFILL_GRACE:
            event["backfilled"] = True
            event["reason"] = reason
    return event


def live_events(events: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The events a reading may count: none withdrawn, and no withdrawal."""
    withdrawn = {e["ref"] for e in events.values() if e["type"] == "event.withdrawn"}
    return {k: e for k, e in events.items() if e["type"] != "event.withdrawn" and k not in withdrawn}


def run_states(events: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Each run's owner, claims and whether it is open: open from its scope
    step until its verdict. Read from live events only."""
    runs: dict[str, dict[str, Any]] = {}
    for change, steps in loop_runs(events).items():
        scopes = [s for s in steps if s["kind"] == "scope"]
        releases = [s for s in steps if s["kind"] == "release"]
        closed = any(s["kind"] == "verdict" for s in steps)
        released = max((s["at"] for s in releases), default="")
        due = ""
        if released:
            named = [s["verdict_due"] for s in releases if s.get("verdict_due")]
            # A named day runs to its end; otherwise the verdict is due a day after the release.
            due = (fmt_time(parse_time(max(named) + "T00:00:00Z") + timedelta(days=1)) if named
                   else fmt_time(parse_time(released) + VERDICT_GRACE))
        runs[change] = {
            "branch": scopes[0].get("branch", "") if scopes else "",
            "scoped": scopes[0]["at"] if scopes else "",
            "claims": sorted({c for s in scopes for c in s.get("claims", [])}),
            "released": released,
            "verdict_due": due,
            "closed": closed,
            "open": bool(scopes) and not closed,
        }
    return runs


def claim_refusal(events: dict[str, dict[str, Any]], change: str, branch: str, claims: list[str]) -> str:
    """Why a scope step may not take its identifiers, or nothing. A change
    number names one run; any other claim is held while its run is open."""
    runs = run_states(live_events(events))
    mine = runs.get(change)
    if mine and mine["branch"] and branch and mine["branch"] != branch:
        return (f"change {change} is already claimed by the run on branch {mine['branch']}"
                f" (scoped {mine['scoped']}); take the next free change number")
    for other, run in runs.items():
        if other == change or not run["open"]:
            continue
        held = sorted(set(claims) & set(run["claims"]))
        if held:
            on = f" on branch {run['branch']}" if run["branch"] else ""
            return (f"{', '.join(held)} {'is' if len(held) == 1 else 'are'} already claimed by the open run of "
                    f"change {other}{on} (scoped {run['scoped']}); take the next free number")
    return ""


def current_branch(root: Path) -> str:
    """The branch a step is recorded from: the checkout's, or the CI's."""
    try:
        name = git(root, "rev-parse", "--abbrev-ref", "HEAD").strip()
    except SourceError:
        name = ""
    if name in ("", "HEAD"):
        name = os.environ.get("GITHUB_HEAD_REF") or os.environ.get("GITHUB_REF_NAME") or ""
    return name if REF_PATTERN.match(name or "-") and name else ""


def withdrawal(events: dict[str, dict[str, Any]], ident: str, reason: str, at: datetime) -> dict[str, Any]:
    """The event that withdraws a recorded one. Nothing is deleted: both stay."""
    target = events.get(ident)
    if target is None:
        raise Refused(f"no event {ident} in the store")
    if target["type"] == "event.withdrawn":
        raise Refused(f"{ident} is itself a withdrawal; record the event again instead")
    if target["source"] != "recorded":
        raise Refused(f"{ident} was read from {target['source']}: correct it at its source and collect again")
    if f"withdrawn:{ident}" in events:
        raise Refused(f"{ident} is already withdrawn")
    return {"id": f"withdrawn:{ident}", "type": "event.withdrawn", "at": fmt_time(at), "source": "recorded",
            "ref": ident, "reason": reason, "links": []}


def loop_runs(events: dict[str, dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Every recorded run, by change, its steps in time order."""
    runs: dict[str, list[dict[str, Any]]] = {}
    for event in events.values():
        if event["type"] == "loop.step":
            runs.setdefault(event["ref"], []).append(event)
    return {change: sorted(steps, key=lambda e: (e["at"], LOOP_STEPS.index(e["kind"])))
            for change, steps in sorted(runs.items())}


def record(root: Path, *recorded: dict[str, Any]) -> None:
    events = load_events(root)
    for event in recorded:
        events[event["id"]] = event
    write_events(root, events)


# --------------------------------------------------------------------------
# The measures as RDF, in the terms of the ontology in ../ontology/

ONTOLOGY_IRI = "https://dromologue.ai/ns/sloop#"
ONTOLOGY_VERSION = "1.7.0"
MEASURE_TERMS = {
    "cycle-time": "CycleTime",
    "change-failure-rate": "ChangeFailureRate",
    "change-lead-time": "ChangeLeadTime",
    "time-to-version": "TimeToVersion",
    "time-to-customer": "TimeToCustomer",
    "deployment-frequency": "DeploymentFrequency",
    "rework-rate": "ReworkRate",
    "failed-deployment-recovery-time": "FailedDeploymentRecoveryTime",
    "releases-past-failed-check": "ReleasesPastFailedCheck",
    "obligations-discharged": "ObligationsDischarged",
}
STATUS_TERMS = {
    "ok": "Readable",
    "insufficient_evidence": "InsufficientEvidence",
    "stale": "Stale",
    "source_failed": "SourceFailed",
    "no_source": "NoSource",
}


def turtle(document: dict[str, Any], base: str = "") -> str:
    """The readings as Turtle records that the ontology's shapes check.

    Each reading names the measure it reads, as the ontology defines it, so a
    reader can follow it to the measure's events, dimension and moves."""
    base = base or f"urn:sloop-measures:{document['as_of']}:"
    lines = [
        f"@prefix sloop: <{ONTOLOGY_IRI}> .",
        "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .",
        "",
    ]
    for reading in document["readings"]:
        term = MEASURE_TERMS.get(reading["measure"])
        if term is None:
            continue
        subject = f"<{base}{reading['measure']}/{reading['period']}>"
        facts = [
            "a sloop:Reading",
            f"sloop:ofMeasure sloop:{term}",
            f'sloop:period "{reading["period"]}"',
            f'sloop:readUnder "{reading["definition_version"]}"',
            f'sloop:asOf "{document["as_of"]}"^^xsd:date',
            f"sloop:readingStatus sloop:{STATUS_TERMS[reading['status']]}",
            f"sloop:evidenceCount {int(reading['n'])}",
        ]
        if reading.get("value") is not None:
            facts.append(f'sloop:value "{reading["value"]}"^^xsd:decimal')
        for key in ("median", "p85"):
            value = (reading.get("aggregates") or {}).get(key)
            if value is not None:
                facts.append(f'sloop:{key} "{value}"^^xsd:decimal')
        for key in ("numerator", "denominator"):
            if reading.get(key) is not None:
                facts.append(f"sloop:{key} {int(reading[key])}")
        covered = reading.get("covered")
        if covered:
            facts.append(f'sloop:coveredFrom "{covered["from"]}"^^xsd:date')
            facts.append(f'sloop:coveredTo "{covered["to"]}"^^xsd:date')
            facts.append(f"sloop:coveredDays {int(covered['days'])}")
        if "complete" in reading:
            facts.append(f"sloop:complete {'true' if reading['complete'] else 'false'}")
        to_date = reading.get("to_date")
        if to_date:
            facts.append(f'sloop:toDateValue "{to_date["value"]}"^^xsd:decimal')
            facts.append("sloop:toDateBasis " + json.dumps(to_date["basis"], ensure_ascii=False))
        lines.append(subject + "\n    " + " ;\n    ".join(facts) + " .\n")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Confluence page, generated from the file and overwritten each time


def confluence_html(document: dict[str, Any]) -> str:
    rows = []
    labels = {d["id"]: d for d in document["definitions"]}
    for reading in document["readings"]:
        definition = labels[reading["measure"]]
        if reading["status"] != "ok":
            value = "cannot be read: " + reading["status"].replace("_", " ")
        else:
            value = shown_value(definition, reading)
        rows.append(
            "<tr>"
            + "".join(
                f"<td>{html.escape(str(cell))}</td>"
                for cell in (definition["label"], reading["period"], value, reading["n"], reading["definition_version"])
            )
            + "</tr>"
        )
    return (
        "<p>Generated by sloop-measures from <code>measures/measures.json</code> on "
        f"{html.escape(document['generated_at'])}. The repository file is the source of truth: "
        "edits made here are overwritten on the next run.</p>"
        "<table><tbody><tr><th>Measure</th><th>Period</th><th>Reading</th><th>n</th>"
        "<th>Definition</th></tr>" + "".join(rows) + "</tbody></table>"
    )


def publish_confluence(root: Path, dry_run: bool, http: Http | None = None) -> str:
    document = read_json(root / MEASURES_DIR / OUTPUT_FILE)
    if document is None:
        raise SourceError("not_configured", "no measures file to publish")
    body = confluence_html(document)
    if dry_run:
        return body
    page_id = load_config(root)["confluence"].get("page_id")
    if not page_id:
        raise SourceError("not_configured", "confluence.page_id is not set in measures/config.json")
    if http is None:
        missing = [n for n in ("CONFLUENCE_BASE_URL", "CONFLUENCE_EMAIL", "CONFLUENCE_API_TOKEN") if not os.environ.get(n)]
        if missing:
            raise SourceError("not_configured", "missing environment: " + ", ".join(missing))
        http = jira_http(os.environ["CONFLUENCE_BASE_URL"], os.environ["CONFLUENCE_EMAIL"], os.environ["CONFLUENCE_API_TOKEN"])
    page = http("GET", f"/wiki/api/v2/pages/{page_id}", None)
    http(
        "PUT",
        f"/wiki/api/v2/pages/{page_id}",
        {
            "id": str(page_id),
            "status": "current",
            "title": page["title"],
            "body": {"representation": "storage", "value": body},
            "version": {"number": page["version"]["number"] + 1, "message": "sloop-measures update"},
        },
    )
    return f"Published to Confluence page {page_id}."


# --------------------------------------------------------------------------
# Initialising


def init(root: Path, args: argparse.Namespace, ignore: bool = True) -> list[str]:
    done = []
    path = root / MEASURES_DIR / CONFIG_FILE
    if path.exists() and not args.force:
        done.append(f"{path.relative_to(root)} already exists; left as it is (use --force to replace it).")
    else:
        config = json.loads(json.dumps(DEFAULT_CONFIG))
        config["deployments"]["source"] = args.deployments
        if args.tag_pattern:
            config["deployments"]["tag_pattern"] = args.tag_pattern
        tracker = args.work_items or ("jira" if args.jira_project else "none")
        if tracker == "jira" and not args.jira_project:
            raise SystemExit("--work-items jira needs at least one --jira-project.")
        config["work_items"]["source"] = tracker
        config["work_items"]["project_keys"] = args.jira_project
        if args.work_items_repository:
            config["work_items"]["repository"] = args.work_items_repository
        if args.started_label:
            config["work_items"]["started_labels"] = args.started_label
        if args.incident_jql:
            config["failures"]["incident_jql"] = args.incident_jql
        if getattr(args, "browse_url", ""):
            config["work_items"]["browse_url"] = args.browse_url
        if getattr(args, "run_records", ""):
            config["runs"]["records"] = args.run_records
        for problem in config_errors(config):
            raise SystemExit(f"Configuration error: {problem}.")
        config["checks"]["source"] = args.checks
        if args.checks_repository:
            config["checks"]["repository"] = args.checks_repository
        if getattr(args, "check_name", None):
            config["checks"]["names"] = args.check_name
        if getattr(args, "obligation_check", None):
            config["obligations"] = {"source": "checks", "names": args.obligation_check}
        if args.handover_glob:
            config["deployments"]["handover_glob"] = args.handover_glob
        if getattr(args, "sprint_start", ""):
            try:
                datetime.strptime(args.sprint_start, "%Y-%m-%d")
            except ValueError:
                raise SystemExit("--sprint-start takes a date, YYYY-MM-DD: the first day of any one sprint.")
            config["sprints"]["start"] = args.sprint_start
        if getattr(args, "sprint_days", 0):
            if args.sprint_days < 1:
                raise SystemExit("--sprint-days takes a whole number of days, 1 or more.")
            config["sprints"]["length_days"] = args.sprint_days
        for stage in STAGES:
            source = getattr(args, f"{stage}_source")
            settings = config["stages"][stage]
            settings["source"] = source
            settings["tag_pattern"] = getattr(args, f"{stage}_tag_pattern")
            if source == "handovers":
                settings["handover_glob"] = args.handover_glob or config["deployments"]["handover_glob"]
            if source == "tags" and not settings["tag_pattern"]:
                raise SystemExit(f"--{stage}-source tags needs --{stage}-tag-pattern.")
        if getattr(args, "ledger", "none") == "github":
            marker = getattr(args, "team_marker", "") or "label"
            config["ledger"]["source"] = "github"
            config["ledger"]["team"]["marked_by"] = marker
            config["ledger"]["team"]["names"] = [slug(name) for name in getattr(args, "team", [])]
            config["ledger"]["authors"] = bool(getattr(args, "ledger_authors", False))
        on_default = getattr(args, "store_on_default_branch", False)
        config["store"]["branch"] = "" if on_default else (getattr(args, "branch", "") or DEFAULT_STORE_BRANCH)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        done.append(f"Wrote {path.relative_to(root)}.")
    events = root / MEASURES_DIR / EVENTS_DIR
    events.mkdir(parents=True, exist_ok=True)
    keep = events / ".gitkeep"
    if not keep.exists() and not any(events.glob("*.jsonl")):
        keep.write_text("", encoding="utf-8")
    if not ignore:
        return done
    ignore_file = root / ".gitignore"
    lines = ignore_file.read_text(encoding="utf-8").splitlines() if ignore_file.exists() else []
    if ".env" not in lines:
        with ignore_file.open("a", encoding="utf-8") as handle:
            if lines and lines[-1] != "":
                handle.write("\n")
            handle.write(".env\n")
        done.append("Added .env to .gitignore.")
    return done


# --------------------------------------------------------------------------
# The shared store: one measures file on the remote, never a copy per person
#
# Every command that reads or writes the measures works on the remote's copy,
# in the repository being measured and nowhere else. It fetches the default
# branch, or the branch `store.branch` names, checks it out into a temporary
# worktree (the person's own working tree is never touched), reads or updates
# the files there, and pushes the update back. A store branch that does not
# exist yet is started empty, with the measures alone in it, so a repository
# whose default branch takes no outside files can still keep its own
# measures. A rejected push is fetched, recomputed and retried. `--local`
# works on the working tree instead, for a repository with no remote or for
# running offline.

PUSH_ATTEMPTS = 3
BOT_NAME = "sloop-measures"
BOT_EMAIL = "sloop-measures@users.noreply.github.com"


class Store:
    """Where the shared measures files live for one command."""

    def __init__(self, root: Path, local: bool, remote: str = "origin", branch: str = ""):
        self.root = root
        self.local = local
        self.remote = remote
        self.branch = branch
        self.path = root
        self.default = ""
        self.exists = True
        self._worktree: Path | None = None

    def resolve_branch(self) -> str:
        """--branch, else the checkout's own setting, else a store kept on
        the `measures` branch, else the default branch, where stores made
        before 2.10.0 live."""
        if self.branch:
            return self.branch
        path = self.root / MEASURES_DIR / CONFIG_FILE
        if path.exists():
            store = json.loads(path.read_text(encoding="utf-8")).get("store", {})
            if store.get("branch"):
                return store["branch"]
        if self.holds_store(DEFAULT_STORE_BRANCH):
            return DEFAULT_STORE_BRANCH
        return self.default_branch()

    def holds_store(self, branch: str) -> bool:
        """Whether the remote's branch holds a measures store set up to live there."""
        try:
            git(self.root, "fetch", "--quiet", self.remote, f"+refs/heads/{branch}:{self.tracking(branch)}")
            config = json.loads(git(self.root, "show", f"{self.tracking(branch)}:{MEASURES_DIR}/{CONFIG_FILE}"))
        except (SourceError, ValueError):
            return False
        return config.get("store", {}).get("branch") == branch

    def default_branch(self) -> str:
        try:
            head = git(self.root, "symbolic-ref", "--short", f"refs/remotes/{self.remote}/HEAD").strip()
            return head.split("/", 1)[1]
        except SourceError:
            pass
        try:
            out = git(self.root, "ls-remote", "--symref", self.remote, "HEAD")
            match = re.search(r"ref: refs/heads/(\S+)\s+HEAD", out)
            if match:
                return match.group(1)
        except SourceError:
            pass
        return "main"

    def open(self) -> "Store":
        if self.local:
            return self
        try:
            git(self.root, "remote", "get-url", self.remote)
        except SourceError:
            raise SourceError(
                "not_configured",
                f"no remote named {self.remote!r}: the measures live on the remote. "
                "Add one, or run with --local to work on this checkout alone.",
            ) from None
        self.default = self.default_branch()
        self.branch = self.resolve_branch()
        self.fetch()
        import tempfile

        self._worktree = Path(tempfile.mkdtemp(prefix="sloop-measures-"))
        start = self.tracking() if self.exists else self.empty_commit()
        git(self.root, "worktree", "add", "--detach", "--force", str(self._worktree), start)
        self.path = self._worktree
        # A store on a branch of its own takes the configuration the team committed
        # with the skill, the first time it is saved. After that the default branch's
        # copy still wins, because that is the one the team reviews: a team added or
        # a check named there must reach the store, or it is never read.
        mine, theirs = self.path / MEASURES_DIR / CONFIG_FILE, self.root / MEASURES_DIR / CONFIG_FILE
        if self.branch != self.default:
            try:
                reviewed = git(self.root, "show", f"{self.tracking(self.default)}:{MEASURES_DIR}/{CONFIG_FILE}")
                json.loads(reviewed)
            except (SourceError, ValueError):
                reviewed = ""
            if reviewed and (not mine.exists() or mine.read_text(encoding="utf-8") != reviewed):
                mine.parent.mkdir(parents=True, exist_ok=True)
                mine.write_text(reviewed, encoding="utf-8")
            elif not mine.exists() and theirs.exists():
                mine.parent.mkdir(parents=True, exist_ok=True)
                mine.write_text(theirs.read_text(encoding="utf-8"), encoding="utf-8")
        return self

    def tracking(self, branch: str = "") -> str:
        return f"refs/remotes/{self.remote}/{branch or self.branch}"

    def history(self) -> str:
        """The branch the changes are made on: the default branch, whichever
        branch holds the measures."""
        if self.local:
            return "HEAD"
        return self.tracking(self.default)

    def empty_commit(self) -> str:
        """A first commit with nothing in it, for a store branch not yet made."""
        identity = ["-c", f"user.name={BOT_NAME}", "-c", f"user.email={BOT_EMAIL}"]
        return git(self.root, *identity, "commit-tree", EMPTY_TREE, "-m",
                   "measures: start the measures store").strip()

    def fetch(self) -> None:
        if self.default and self.default != self.branch:
            git(self.root, "fetch", "--quiet", self.remote,
                f"+refs/heads/{self.default}:{self.tracking(self.default)}")
        try:
            git(self.root, "fetch", "--quiet", self.remote,
                f"+refs/heads/{self.branch}:{self.tracking()}")
            self.exists = True
        except SourceError:
            if self.branch == self.default:
                raise
            self.exists = False  # started on the first save
        try:
            git(self.root, "fetch", "--quiet", "--tags", self.remote)
        except SourceError:
            pass  # a clashing local tag must not stop the measures

    def refresh(self) -> None:
        """Move the worktree to the remote's latest copy, before a retry."""
        self.fetch()
        if self.exists:
            git(self.path, "reset", "--quiet", "--hard", self.tracking())

    def save(self, message: str) -> str:
        """Commit the measures files and push them to the remote's branch."""
        if self.local:
            return "Written to this checkout only (--local)."
        git(self.path, "add", "--all", MEASURES_DIR)
        if not git(self.path, "status", "--porcelain", "--", MEASURES_DIR).strip():
            return "No reading or source changed."
        identity = []
        try:
            git(self.path, "config", "user.email")
        except SourceError:
            identity = ["-c", f"user.name={BOT_NAME}", "-c", f"user.email={BOT_EMAIL}"]
        git(self.path, *identity, "commit", "--quiet", "-m", message)
        result = subprocess.run(
            ["git", "-C", str(self.path), "push", "--quiet", self.remote,
             f"HEAD:refs/heads/{self.branch}"],
            check=False, capture_output=True, text=True, env=git_environment(remote=True),
        )
        if result.returncode != 0:
            raise PushRejected(result.stderr.strip()[:300])
        return f"Pushed to {self.remote}/{self.branch}."

    def close(self) -> None:
        if self._worktree is not None:
            subprocess.run(
                ["git", "-C", str(self.root), "worktree", "remove", "--force", str(self._worktree)],
                check=False, capture_output=True, env=git_environment(),
            )
            self._worktree = None


class PushRejected(Exception):
    pass


def secrets_out_of_place(store: "Store") -> bool:
    """True where a pipeline has handed the tracker's token to a run that is
    not on the default branch. A branch runs its own copy of this script, so a
    token it is given is a token its author can read: the token is put down
    unused and the run says so. This is a warning to an honest team, not the
    control; the control is the protected environment setup.md describes."""
    if os.environ.get("GITHUB_ACTIONS") != "true" or store.local:
        return False
    ref = os.environ.get("GITHUB_REF", "")
    held = [n for n in SECRET_NAMES if n.startswith(("JIRA_", "CONFLUENCE_")) and n.endswith("_TOKEN")
            and os.environ.get(n)]
    if not held or not store.default or ref == f"refs/heads/{store.default}":
        return False
    for name in SECRET_NAMES:
        if name.startswith(("JIRA_", "CONFLUENCE_")):
            os.environ.pop(name, None)
    print(f"::warning title=A stored secret is within reach of a branch::{', '.join(held)} was given to a run on "
          f"{ref or 'an unnamed ref'}, which is not the default branch. Anyone who can push a branch can read it. "
          "It was not used. Move it to an environment restricted to the default branch and replace "
          "the token: see references/setup.md, Secrets.", file=sys.stderr)
    return True


def has_remote(root: Path, remote: str) -> bool:
    try:
        git(root, "remote", "get-url", remote)
        return True
    except SourceError:
        return False


def with_store(args: argparse.Namespace, root: Path, work: Callable[[Store], str], writes: bool, message: str) -> int:
    """Run `work` against the shared store, saving and retrying when it writes."""
    store = Store(root, local=args.local, remote=args.remote, branch=args.branch)
    refusal = ""
    try:
        store.open()
        for attempt in range(PUSH_ATTEMPTS):
            if attempt:
                store.refresh()
            output = work(store)
            if not writes:
                print(output)
                return 0
            try:
                saved = store.save(message)
            except PushRejected as error:
                refusal = str(error)
                continue
            print(output + ("\n" if output else "") + saved)
            return 0
        print(
            f"Not saved: the remote refused the update {PUSH_ATTEMPTS} times ({refusal}). "
            "Where the branch is protected, keep the store on a branch of its own: "
            "measures.py move-store.",
            file=sys.stderr,
        )
        return 0
    except SourceError as error:
        print(f"Not done: {error.detail}", file=sys.stderr)
        return 0
    except Refused as refusal:
        print(f"Refused: {refusal}", file=sys.stderr)
        return 1
    finally:
        store.close()


# --------------------------------------------------------------------------
# Command line


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="measures.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", default=".", help="the repository to measure (default: here)")
    parser.add_argument("--remote", default="origin", help="the remote holding the shared measures")
    parser.add_argument("--branch", default="", help="the branch holding them (default: the remote's default branch)")
    parser.add_argument("--local", action="store_true",
                        help="read and write this checkout instead of the remote (offline or no remote)")
    commands = parser.add_subparsers(dest="command", required=True)

    p_init = commands.add_parser("init", help="write measures/config.json in this checkout and keep .env out of git")
    p_init.add_argument("--deployments", choices=["tags", "recorded", "handovers"], default="tags")
    p_init.add_argument("--tag-pattern", default="")
    p_init.add_argument("--work-items", choices=["none", "jira", "github", "pull_requests"], default="",
                        help="the work tracker the stories are kept in, whatever hosts the code;"
                             " pull_requests treats each pull request as the work item")
    p_init.add_argument("--jira-project", action="append", default=[], help="a Jira project key; repeat for more")
    p_init.add_argument("--work-items-repository", default="",
                        help="owner/name of the GitHub repository holding the issues, if not origin")
    p_init.add_argument("--started-label", action="append", default=[],
                        help="a GitHub label meaning work has started; repeat for more (default: 'in progress')")
    p_init.add_argument("--incident-jql", default="")
    p_init.add_argument("--browse-url", default="",
                        help="where a person opens a ticket, with {key} or {number} where the key goes,"
                             " such as https://yourteam.example.net/browse/{key} (default: derived for"
                             " GitHub sources, none otherwise)")
    p_init.add_argument("--checks", choices=["none", "github"], default="none",
                        help="where to read whether a deployed commit had a failed check")
    p_init.add_argument("--checks-repository", default="", help="owner/name, if origin is not the GitHub repository")
    p_init.add_argument("--check-name", action="append", default=[],
                        help="a check that counts, such as the CI job's name; repeat for more (default: every check)")
    p_init.add_argument("--obligation-check", action="append", default=[],
                        help="a CI check that encodes one selected obligation; repeat for more"
                             " (default: obligations are read from the release handovers)")
    p_init.add_argument("--handover-glob", default="", help="where Ship's release handovers are kept")
    p_init.add_argument("--run-records", default="",
                        help="where each change's record is kept, with {change} for its identifier, such as "
                             "'changes/{change}-*.md'; a change that lands with no step recorded is then found")
    p_init.add_argument("--sprint-start", default="", help="the first day of any one sprint, YYYY-MM-DD (default 2024-01-01)")
    p_init.add_argument("--sprint-days", type=int, default=0, help="days in a sprint (default 14)")
    for stage, meaning in (("version", "a version is released"), ("customer", "a release reaches customers")):
        p_init.add_argument(f"--{stage}-source", choices=["none", "tags", "releases", "recorded", "handovers"], default="none",
                            help=f"how the record shows that {meaning}")
        p_init.add_argument(f"--{stage}-tag-pattern", default="", help=f"the tags that mark that {meaning}")
    p_init.add_argument("--ledger", choices=["none", "github"], default="none",
                        help="record every merged pull request by team, story and feature, and the release that carried it")
    p_init.add_argument("--team", action="append", default=[], help="a team that works in the repository; repeat for more")
    p_init.add_argument("--team-marker", choices=["label", "codeowners", "branch", "title"], default="label",
                        help="how a pull request says which team it is from (default: a team:<name> label)")
    p_init.add_argument("--ledger-authors", action="store_true",
                        help="keep each pull request's author, so a person can draw a page of their own")
    p_init.add_argument("--store-on-default-branch", action="store_true",
                        help="keep the measures on the default branch, not on a branch of their own (needs pushes to it)")
    p_init.add_argument("--force", action="store_true")

    p_collect = commands.add_parser("collect", help="read every source and update the shared measures")
    p_collect.add_argument("--dry-run", action="store_true", help="print the readings without saving")
    p_collect.add_argument("--on-commit", action="store_true",
                           help="the light collection after a commit: read the repository's own records only, "
                                "and keep the tracker's and the checks' last state; needs no credentials")
    p_collect.add_argument("--no-secrets", action="store_true",
                           help="the collection a branch is allowed: read what the run's own token reaches and "
                                "keep the last state of a tracker that needs a stored secret (Jira)")

    p_status = commands.add_parser("status", help="report the shared measures file in plain language")
    p_status.add_argument("--json", action="store_true")

    commands.add_parser("validate", help="check the shared measures file and events against the schema")

    p_dash = commands.add_parser("dashboard", help="write the measures dashboard as one self-contained HTML page")
    p_dash.add_argument("--out", default="", help="the file to write, such as site/measures.html")
    p_dash.add_argument("--store", action="store_true",
                        help="write the page into the store, as measures/dashboard.html beside measures.json, and push it")
    p_dash.add_argument("--title", default="", help="the page's title (default: Delivery measures)")
    p_dash.add_argument("--team", default="", help="draw the pull requests of one team only, with --out")
    p_dash.add_argument("--author", default="", help="draw the pull requests of one author only, with --out; "
                                                     "needs ledger.authors")

    p_dep = commands.add_parser("record-deployment", help="record a production deployment as it happens")
    p_dep.add_argument("--ref", required=True, help="a release or deployment identifier")
    p_dep.add_argument("--sha", required=True, help="the commit deployed")
    p_dep.add_argument("--at", default="", help="ISO 8601 time; default now")
    p_dep.add_argument("--unplanned", action="store_true", help="the deployment fixed or undid something in production")
    p_dep.add_argument("--checks", choices=["passed", "failed"], default="",
                       help="whether every check on the deployed commit had passed")

    p_rel = commands.add_parser("record-release",
                                help="record that a version was released, or a release reached customers")
    p_rel.add_argument("--stage", required=True, choices=list(STAGES))
    p_rel.add_argument("--ref", required=True, help="the version or release identifier")
    p_rel.add_argument("--sha", default="", help="the commit released")
    p_rel.add_argument("--of", default="",
                       help="for a customer release, the version or deployment it released, instead of --sha")
    p_rel.add_argument("--at", default="", help="ISO 8601 time; default now")

    p_fail = commands.add_parser("record-failure", help="record a rollback or incident against a deployment")
    p_fail.add_argument("--deployment", required=True, help="the deployment's ref")
    p_fail.add_argument("--kind", required=True, choices=["rollback", "hotfix", "incident"])
    p_fail.add_argument("--ref", required=True, help="an identifier for the failure, such as an incident key")
    p_fail.add_argument("--at", default="", help="ISO 8601 time; default now")

    p_rec = commands.add_parser("record-recovery", help="record that a failed deployment's failure was recovered")
    p_rec.add_argument("--deployment", required=True, help="the failed deployment's ref")
    p_rec.add_argument("--ref", required=True, help="an identifier for the recovery, such as an incident key")
    p_rec.add_argument("--at", default="", help="ISO 8601 time; default now")

    p_obl = commands.add_parser("record-obligations",
                                help="record which selected obligations were discharged at a release")
    p_obl.add_argument("--release", required=True, help="the release or deployment ref")
    p_obl.add_argument("--discharged", default="", help="comma-separated obligation identifiers whose check passed")
    p_obl.add_argument("--outstanding", default="", help="comma-separated identifiers whose check failed or did not run")
    p_obl.add_argument("--at", default="", help="ISO 8601 time; default now")

    p_step = commands.add_parser("record-step",
                                 help="record one step of an S Loop run, a fix included, against its change")
    p_step.add_argument("--change", default="", help="the change's identifier, such as its record's number")
    p_step.add_argument("--step", default="", choices=["", *LOOP_STEPS])
    p_step.add_argument("--claim", action="append", default=[],
                        help="at scope, an identifier the run takes: a requirement or task number or the planned"
                             " version; repeat for more")
    p_step.add_argument("--from-branch", default="", help="the branch the run works on (default: this checkout's)")
    p_step.add_argument("--reason", default="",
                        help="why a step is recorded late, or withdrawn: a short reference with no spaces")
    p_step.add_argument("--withdraw", default="", metavar="EVENT_ID",
                        help="withdraw a recorded event, keeping it in the record; needs --reason")
    p_step.add_argument("--sha", default="", help="the commit the step produced, if any")
    p_step.add_argument("--link", action="append", default=[],
                        help="a related identifier: a finding, a failed check run, a pull request or a version; repeat for more")
    p_step.add_argument("--at", default="", help="ISO 8601 time; default now")

    p_step.add_argument("--verdict-due", default="", metavar="YYYY-MM-DD",
                        help="at release, the day the signal can be read, when that is later than the next day")

    commands.add_parser("verdicts",
                        help="list the runs released with no verdict, and the changes that landed with no step"
                             " recorded where runs.records is set; exits 1 when one is overdue")

    p_move = commands.add_parser("move-store",
                                 help="copy a store kept on the default branch to a branch of its own")
    p_move.add_argument("--to", default=DEFAULT_STORE_BRANCH, help="the branch to keep it on (default: measures)")

    p_rdf = commands.add_parser("rdf", help="print the shared measures as Turtle, in the measures ontology's terms")
    p_rdf.add_argument("--base", default="", help="IRI under which the readings are named")

    p_pub = commands.add_parser("publish", help="overwrite the Confluence page from the shared measures file")
    p_pub.add_argument("--dry-run", action="store_true", help="print the page body instead")

    args = parser.parse_args(argv)
    root = Path(args.root).resolve()

    if args.command == "init":
        if args.branch and args.store_on_default_branch:
            parser.error("--branch and --store-on-default-branch name two different places")
        if not args.local and not args.store_on_default_branch:
            args.branch = args.branch or DEFAULT_STORE_BRANCH
            if has_remote(root, args.remote):
                # The measures are kept on a branch of their own, so their configuration is kept there too.
                return with_store(args, root, lambda store: "\n".join(init(store.path, args, ignore=False)),
                                  writes=True, message="measures: configure the measures")
            print(f"No remote named {args.remote!r}, so the configuration is written to this checkout; "
                  f"the measures will be kept on the {args.branch} branch once there is one.")
        print("\n".join(init(root, args)))
        print("Commit measures/config.json through your usual review; the readings are kept on the remote.")
        return 0

    if args.command == "collect":
        def run(store: Store) -> str:
            # The worktree is the remote branch, sharing this repository's history and tags.
            no_secrets = args.no_secrets or secrets_out_of_place(store)
            result = collect(store.path, history=store.history(), on_commit=args.on_commit, no_secrets=no_secrets)
            document = result["document"]
            if args.dry_run:
                return json.dumps(
                    {"readings": document["readings"], "quality": document["quality"], "sources": document["sources"]},
                    indent=2,
                )
            write_events(store.path, result["events"])
            write_document(store.path, document)
            return ""
        return with_store(args, root, run, writes=not args.dry_run, message="measures: update readings")

    if args.command == "status":
        def run(store: Store) -> str:
            lines, summary = status_report(store.path, landed_changes(store.path, store.history(), load_config(store.path)))
            where = "this checkout" if store.local else f"{store.remote}/{store.branch}"
            if args.json:
                summary["store"] = where
                return json.dumps(summary, indent=2)
            return f"Read from {where}.\n" + "\n".join(lines)
        return with_store(args, root, run, writes=False, message="")

    if args.command == "verdicts":
        late = []

        def waiting(store: Store) -> str:
            landed = landed_changes(store.path, store.history(), load_config(store.path))
            lines, overdue = verdicts_report(store.path, now_utc(), landed)
            late.append(overdue)
            return "\n".join(lines)
        code = with_store(args, root, waiting, writes=False, message="")
        return 1 if code == 0 and any(late) else code

    if args.command == "validate":
        outcome = {"errors": []}

        def run(store: Store) -> str:
            outcome["errors"] = validate_all(store.path)
            for error in outcome["errors"]:
                print(error, file=sys.stderr)
            return "Valid." if not outcome["errors"] else f"{len(outcome['errors'])} problems."
        with_store(args, root, run, writes=False, message="")
        return 1 if outcome["errors"] else 0

    if args.command == "dashboard":
        if not (args.out or args.store):
            parser.error("dashboard needs --out, or --store to keep the page in the store")
        if args.store and (args.team or args.author):
            parser.error("--store keeps the page for every team and a page for each team; "
                         "draw one team's or one author's page with --out")
        out = Path(args.out).resolve() if args.out else None

        def run(store: Store) -> str:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import dashboard  # noqa: PLC0415 - beside this script, loaded only for this command
            if read_json(store.path / MEASURES_DIR / OUTPUT_FILE) is None:
                raise SourceError("not_configured", "no measures file to draw; run collect first")
            document, events = dashboard.load(store.path / MEASURES_DIR)
            for name, value in (("--team", args.team), ("--author", args.author)):
                if value and not re.fullmatch(r"[A-Za-z0-9._-]+", value):
                    raise SourceError("not_configured", f"{name} takes a key such as payments, not {value!r}")
            if args.author and not any(r.get("author") for r in (document.get("ledger") or {}).get("pull_requests", [])):
                raise SourceError("not_configured", "the ledger keeps no authors; set ledger.authors to true in "
                                                    "measures/config.json and collect again")
            page = dashboard.render(document, events, args.title, now=now_utc(), team=args.team, author=args.author)
            written = []
            if out:
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(page, encoding="utf-8")
                written.append(str(out))
            if args.store:
                (store.path / MEASURES_DIR / DASHBOARD_FILE).write_text(page, encoding="utf-8")
                written.append(f"{MEASURES_DIR}/{DASHBOARD_FILE} in the store")
                teams = sorted({r["team"] for r in (document.get("ledger") or {}).get("pull_requests", [])
                                if r.get("team")})
                folder = store.path / MEASURES_DIR / TEAM_PAGES
                if folder.is_dir():
                    for stale in folder.glob("*.html"):
                        stale.unlink()
                for team in teams:
                    folder.mkdir(exist_ok=True)
                    (folder / f"{team}.html").write_text(
                        dashboard.render(document, events, args.title, now=now_utc(), team=team), encoding="utf-8")
                if teams:
                    written.append(f"a page for each of {len(teams)} teams in {MEASURES_DIR}/{TEAM_PAGES}/")
            return "Wrote " + " and ".join(written) + "."
        return with_store(args, root, run, writes=args.store, message="measures: draw the dashboard")

    if args.command == "move-store":
        if not REF_PATTERN.match(args.to):
            parser.error(f"{args.to!r} is not a usable branch name")
        source = Store(root, local=False, remote=args.remote)
        files: dict[str, bytes] = {}
        try:
            source.branch = source.default_branch()
            source.open()
            folder = source.path / MEASURES_DIR
            if not (folder / OUTPUT_FILE).exists():
                print(f"Not done: no measures store on {args.remote}/{source.branch} to move.", file=sys.stderr)
                return 1
            files = {str(f.relative_to(source.path)): f.read_bytes() for f in folder.rglob("*") if f.is_file()}
            moved_from = source.branch
        except SourceError as error:
            print(f"Not done: {error.detail}", file=sys.stderr)
            return 0
        finally:
            source.close()
        args.branch = args.to

        def run(store: Store) -> str:
            if (store.path / MEASURES_DIR / OUTPUT_FILE).exists():
                raise Refused(f"{args.remote}/{args.to} already holds a measures store; nothing was moved")
            for name, data in files.items():
                (store.path / name).parent.mkdir(parents=True, exist_ok=True)
                (store.path / name).write_bytes(data)
            config_path = store.path / MEASURES_DIR / CONFIG_FILE
            config = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else \
                json.loads(json.dumps(DEFAULT_CONFIG))
            config.setdefault("store", {})["branch"] = args.to
            config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
            return (f"Copied the store from {args.remote}/{moved_from} to {args.remote}/{args.to}. "
                    f"Every command now finds it there. Remove measures/ from {moved_from} through your usual "
                    f"review, and set store.branch to {args.to} in any measures/config.json kept there.")
        return with_store(args, root, run, writes=True, message=f"measures: keep the store on {args.to}")

    if args.command == "record-deployment":
        at = parse_time(args.at) if args.at else now_utc()
        recorded = [{
            "id": f"deploy:{args.ref}", "type": "deployment.succeeded", "at": fmt_time(at),
            "source": "recorded", "ref": args.ref, "sha": args.sha, "links": [],
        }]
        if args.unplanned:
            recorded.append(unplanned_event(args.ref, at, "recorded"))
        if args.checks:
            recorded.append(check_event(args.ref, at, args.checks, "recorded"))
        return with_store(args, root, lambda store: (record(store.path, *recorded), f"Recorded deployment {args.ref}.")[1],
                          writes=True, message=f"measures: record deployment {args.ref}")

    if args.command == "record-release":
        if not (args.sha or args.of):
            parser.error("record-release needs --sha, or --of naming the version it released")
        for value in (args.ref, args.of):
            if value and not REF_PATTERN.match(value):
                parser.error(f"{value!r} is not a usable identifier")
        at = parse_time(args.at) if args.at else now_utc()
        event = stage_event(args.stage, {"ref": args.ref, "at": at, "sha": args.sha,
                                         "links": [args.of] if args.of else []}, "recorded")
        return with_store(args, root, lambda store: (record(store.path, event),
                          f"Recorded {args.stage} release {args.ref}.")[1],
                          writes=True, message=f"measures: record {args.stage} release {args.ref}")

    if args.command == "record-recovery":
        at = parse_time(args.at) if args.at else now_utc()
        event = recovery_event(f"recorded:{args.ref}", at, args.deployment, "recorded")
        event["id"] = f"recovered:recorded:{args.deployment}:{args.ref}"
        return with_store(args, root, lambda store: (record(store.path, event), f"Recorded recovery of {args.deployment}.")[1],
                          writes=True, message=f"measures: record recovery {args.ref}")

    if args.command == "record-obligations":
        at = parse_time(args.at) if args.at else now_utc()
        recorded = [
            obligation_event(args.release, ident.strip(), state, at, "recorded")
            for state, listed in (("discharged", args.discharged), ("outstanding", args.outstanding))
            for ident in listed.split(",") if ident.strip()
        ]
        return with_store(args, root, lambda store: (record(store.path, *recorded),
                          f"Recorded {len(recorded)} obligations at {args.release}.")[1],
                          writes=True, message=f"measures: record obligations at {args.release}")

    if args.command == "record-step":
        recorded = now_utc()
        if args.reason and not REASON_PATTERN.match(args.reason):
            parser.error(f"{args.reason!r} is not a usable reason: a short reference with no spaces, such as missed-at-merge")
        if args.withdraw:
            if not args.reason:
                parser.error("--withdraw needs --reason")
            ident = args.withdraw

            def withdraw(store: Store) -> str:
                record(store.path, withdrawal(load_events(store.path), ident, args.reason, recorded))
                return f"Withdrew {ident}; it stays in the record and no reading counts it."
            return with_store(args, root, withdraw, writes=True, message=f"measures: withdraw {ident}")
        if not (args.change and args.step):
            parser.error("record-step needs --change and --step, or --withdraw")
        branch = args.from_branch or current_branch(root)
        for value in (args.change, *args.link, *args.claim, *([branch] if branch else [])):
            if not REF_PATTERN.match(value):
                parser.error(f"{value!r} is not a usable identifier")
        if args.claim and args.step != "scope":
            parser.error("identifiers are claimed at scope, before any other work")
        if args.sha and not re.fullmatch(r"[0-9a-f]{7,40}", args.sha):
            parser.error(f"{args.sha!r} is not a commit")
        if args.verdict_due:
            if args.step != "release":
                parser.error("--verdict-due is named at release, the step after which the verdict is read")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.verdict_due):
                parser.error(f"--verdict-due {args.verdict_due!r} is not a day, YYYY-MM-DD")
        at = parse_time(args.at) if args.at else recorded
        if args.verdict_due and args.verdict_due < fmt_time(at)[:10]:
            parser.error(f"--verdict-due {args.verdict_due} is before the release")
        if at - recorded > BACKFILL_GRACE:
            parser.error(f"--at {args.at} is in the future: record a step when it ends")
        if recorded - at > BACKFILL_GRACE and not args.reason:
            parser.error(f"--at {args.at} is more than five minutes ago, so the step is a backfill: "
                         "say why with --reason, a short reference such as missed-at-merge")
        event = step_event(args.change, args.step, at, args.sha, args.link, branch=branch,
                           claims=args.claim, recorded=recorded, reason=args.reason, verdict_due=args.verdict_due)

        def record_step(store: Store) -> str:
            if args.step == "scope":
                refusal = claim_refusal(load_events(store.path), args.change, branch, args.claim)
                if refusal:
                    raise Refused(refusal)
            record(store.path, event)
            done = f"Recorded {args.step} of change {args.change}" + (" (backfilled)." if event.get("backfilled") else ".")
            if args.step == "release":
                due = run_states(live_events(load_events(store.path)))[args.change]["verdict_due"]
                done += (f" The run is not over: read its signal and record its verdict by {due}"
                         " (measures.py verdicts lists every run still waiting).")
            return done
        return with_store(args, root, record_step,
                          writes=True, message=f"measures: record {args.step} of change {args.change}")

    if args.command == "rdf":
        def run(store: Store) -> str:
            document = read_json(store.path / MEASURES_DIR / OUTPUT_FILE)
            if document is None:
                raise SourceError("not_configured", "no measures file to describe")
            return turtle(document, args.base)
        return with_store(args, root, run, writes=False, message="")

    if args.command == "record-failure":
        at = parse_time(args.at) if args.at else now_utc()
        event = {
            "id": f"failure:{args.kind}:{args.ref}", "type": "failure.attributed", "at": fmt_time(at),
            "source": "recorded", "ref": args.ref, "kind": args.kind, "links": [args.deployment],
        }
        return with_store(args, root, lambda store: (record(store.path, event), f"Recorded {args.kind} {args.ref} against {args.deployment}.")[1],
                          writes=True, message=f"measures: record {args.kind} {args.ref}")

    if args.command == "publish":
        def publish(store: Store) -> str:
            if not args.dry_run and secrets_out_of_place(store):
                raise SourceError("not_configured", "the page is published from the default branch only")
            return publish_confluence(store.path, args.dry_run)
        return with_store(args, root, publish, writes=False, message="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
