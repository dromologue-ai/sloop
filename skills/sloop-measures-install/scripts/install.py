#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright 2026 dromologue.ai
"""Install the S Loop measures in a repository, in one step.

Reads the repository first, then copies the measures skill into it, writes
measures/config.json, adds the nightly job, and shows the first readings
without saving anything to the remote. Nothing else from the S Loop is needed.

    python3 install.py --plan          # say what would be done, and change nothing
    python3 install.py                 # do it
    python3 install.py --jira-project PAY --skills-dir .claude/skills

Python 3.10 or later and git, standard library only.
"""

from __future__ import annotations

import argparse
import collections
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any

SKILL = "sloop-measures"
REPOSITORY = "dromologue-ai/sloop"
ARCHIVE = "https://codeload.github.com/{repo}/tar.gz/{ref}"
LEFT_OUT = {"tests", "__pycache__"}
KEY = re.compile(r"\b([A-Z][A-Z0-9]{1,9})-[0-9]+\b")
WORKFLOW = Path(".github") / "workflows" / "measures.yml"
BROWSE_URL = re.compile(r"^https://[^\s]*\{(key|number)\}[^\s]*$")
TICKET_QUESTION = ("Where does a person open a ticket? Give the address with {key} where the ticket key goes, "
                   "for example https://yourteam.atlassian.net/browse/{key}. Leave it blank to keep tickets "
                   "as plain keys.")


class Refusal(Exception):
    """The install cannot go ahead; the message says why and what to do."""


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise Refusal(f"git {args[0]} failed: {result.stderr.strip()[:200]}")
    return result.stdout


def quiet(root: Path, *args: str) -> str:
    try:
        return git(root, *args)
    except Refusal:
        return ""


# --------------------------------------------------------------------------
# Reading the repository before asking anything


# Folders never read for the team's own handovers: the agents' skill folders hold
# the S Loop's worked examples, which are not this repository's releases.
SKIPPED_DIRS = {".git", "node_modules", ".claude", ".agents", ".codex", ".cursor", ".gemini", ".github", "vendor"}


def tag_pattern(tags: list[str]) -> str:
    """The narrowest of a few common patterns that covers most release tags."""
    if not tags:
        return ""
    for pattern, test in (("v[0-9]*", r"^v[0-9]"), ("[0-9]*", r"^[0-9]"), ("release-*", r"^release-")):
        if sum(1 for t in tags if re.match(test, t)) * 2 > len(tags):
            return pattern
    return "*"


def tag_families(tags: list[str]) -> dict[str, int]:
    """The kinds of tag the repository keeps, by shape, such as `v*` and
    `ga-*`, so the team can say which marks which stop point."""
    families: collections.Counter[str] = collections.Counter()
    for tag in tags:
        prefix = re.match(r"^[A-Za-z_./-]*", tag).group(0)
        rest = tag[len(prefix):]
        suffix = re.sub(r"^[0-9.]*", "", rest)
        suffix = re.match(r"^[-+._]?[A-Za-z]*", suffix).group(0) if suffix else ""
        families[f"{prefix}*{suffix}*" if suffix else f"{prefix}*"] += 1
    return dict(families.most_common(6))


def detect(root: Path) -> dict[str, Any]:
    """What the repository already shows: its remote, tags, handovers,
    deployment workflows and the work item keys in its commits."""
    found: dict[str, Any] = {}
    url = quiet(root, "remote", "get-url", "origin").strip()
    found["remote"] = bool(url)
    found["github"] = bool(re.search(r"github\.com[:/]", url))
    tags = [t for t in quiet(root, "tag", "--list").split() if t]
    found["tags"] = len(tags)
    found["tag_pattern"] = tag_pattern(tags)
    found["tag_families"] = tag_families(tags)

    handovers = sorted(
        str(p.parent.relative_to(root))
        for p in root.glob("**/*.md")
        if not any(part in SKIPPED_DIRS or part.startswith("sloop-") for part in p.relative_to(root).parts[:-1])
        and "sloop-release:" in p.read_text(encoding="utf-8", errors="ignore")
        and "<version>" not in p.read_text(encoding="utf-8", errors="ignore")
    )
    found["handover_glob"] = f"{collections.Counter(handovers).most_common(1)[0][0]}/*.md" if handovers else ""

    workflows = root / ".github" / "workflows"
    deploying = []
    if workflows.is_dir():
        for path in sorted(workflows.glob("*.y*ml")):
            text = path.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"environment:\s*['\"]?production|\bdeploy", text, re.I) and path.name != "measures.yml":
                deploying.append(str(path.relative_to(root)))
    found["deployment_workflows"] = deploying

    if tags:
        found["deployments"] = "tags"
    elif found["handover_glob"]:
        found["deployments"] = "handovers"
    elif deploying:
        found["deployments"] = "recorded"
    else:
        found["deployments"] = "tags"

    subjects = quiet(root, "log", "-500", "--format=%s%n%b")
    counts = collections.Counter(KEY.findall(subjects))
    found["work_item_projects"] = [k for k, n in counts.most_common(5) if n >= 3]
    found["github_issue_references"] = len(re.findall(r"(?<![\w/#])#[0-9]+\b", subjects))

    if (root / ".claude").is_dir() or (root / "CLAUDE.md").exists():
        found["skills_dir"] = ".claude/skills"
    else:
        found["skills_dir"] = ".agents/skills"
    return found


# --------------------------------------------------------------------------
# Getting the measures skill


def local_source() -> Path | None:
    """The measures skill beside this one, when the S Loop repository is here."""
    candidate = Path(__file__).resolve().parents[2] / SKILL
    return candidate if (candidate / "SKILL.md").exists() else None


def fetch(ref: str, into: Path) -> Path:
    """Download the S Loop at `ref` and unpack only the measures skill."""
    url = ARCHIVE.format(repo=REPOSITORY, ref=ref)
    try:
        with urllib.request.urlopen(url, timeout=120) as response:
            data = response.read()
    except OSError as error:
        raise Refusal(f"could not download {url}: {error}. Pass --source with a copy of skills/{SKILL}.") from None
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member in archive.getmembers():
            parts = PurePosixPath(member.name).parts
            if len(parts) < 4 or parts[1:3] != ("skills", SKILL):
                continue
            if ".." in parts or member.issym() or member.islnk() or not (member.isfile() or member.isdir()):
                continue
            target = into.joinpath(*parts[2:])
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            source = archive.extractfile(member)
            if source is not None:
                target.write_bytes(source.read())
    skill = into / "skills" / SKILL
    if not (skill / "SKILL.md").exists():
        raise Refusal(f"the download from {url} holds no skills/{SKILL}")
    return skill


def copy_skill(source: Path, target: Path) -> None:
    # The installer is often run from the copy the setup skill has just made, so the
    # skill beside it is already the one in place: removing it first would delete it.
    if source.resolve() == target.resolve():
        return
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target, ignore=lambda _, names: [n for n in names if n in LEFT_OUT])


# --------------------------------------------------------------------------
# Installing


FOLLOWS = (
    "  # workflow_run:\n"
    '  #   workflows: ["release"]\n'
    "  #   types: [completed]\n"
)


TRUSTED = "github.ref == 'refs/heads/main'"
UNTRUSTED = "github.ref != 'refs/heads/main'"
ENVIRONMENT = "sloop-measures"


def default_branch(root: Path) -> str:
    """The branch the remote calls its default, which alone is handed secrets."""
    head = quiet(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").strip()
    name = head.split("/", 1)[1] if "/" in head else ""
    if not name:
        match = re.search(r"ref: refs/heads/(\S+)\s+HEAD", quiet(root, "ls-remote", "--symref", "origin", "HEAD"))
        name = match.group(1) if match else ""
    # A name is written into the workflow only where it is plainly a branch name.
    return name if re.fullmatch(r"[\w][\w./-]*", name) else "main"


def workflow_text(skill: Path, script: str, release_workflows: list[str] | None = None,
                  branch: str = "main") -> str:
    text = (skill / "references" / "workflow-example.yml").read_text(encoding="utf-8")
    text = re.sub(r"MEASURES_SCRIPT: \S+", f"MEASURES_SCRIPT: {script}", text, count=1)
    # The job handed the secrets runs on the default branch alone, and the other
    # job everywhere else: both lines must be there, or a secret is left exposed.
    if text.count(f"    if: {TRUSTED}\n") != 1 or text.count(f"    if: {UNTRUSTED}\n") != 1:
        raise SystemExit("The job's example no longer holds the lines that keep secrets to the default branch.")
    text = text.replace(f"    if: {TRUSTED}\n", f"    if: {TRUSTED.replace('main', branch)}\n")
    text = text.replace(f"    if: {UNTRUSTED}\n", f"    if: {UNTRUSTED.replace('main', branch)}\n")
    if release_workflows:
        # A release published by a workflow with its own token starts no run of the
        # measures job, so the job is told to follow the workflows that publish.
        if FOLLOWS not in text:
            raise SystemExit("The job's example no longer holds the lines --release-workflow fills in.")
        names = ", ".join(json.dumps(name) for name in release_workflows)
        text = text.replace(FOLLOWS, f"  workflow_run:\n    workflows: [{names}]\n    types: [completed]\n")
    return text


DOCS = "https://github.com/dromologue-ai/sloop/blob/main/"
SECRETS = DOCS + "skills/sloop-measures/references/setup.md#no-stored-secret-within-reach-of-a-branch"


def security_lines(root: Path, tracker: str, ci: str, old_job: bool = False) -> list[str]:
    """The security guidance the person is told at every install, in full."""
    branch = default_branch(root)
    lines = ["Security, to explain to the person and settle before the job first runs:"]
    if old_job:
        lines += [
            f"  WARNING: {WORKFLOW} here was written before S Loop 3.4.0 and hands its secrets to a run on any",
            "  branch, where anyone who can push a branch can read them. Run this installer again with --force to",
            "  write the job afresh, move the secrets to the environment below, and replace the tracker's token.",
        ]
    if ci == "github":
        lines += [
            f"  Only the job on {branch} is handed a stored secret, from the environment {ENVIRONMENT}. The job for",
            "  every other ref is handed none. Never add a secret to it, and never use pull_request_target.",
        ]
    if tracker == "jira" and ci == "github":
        lines += [
            f"  Keep the Jira credentials where no branch can read them. Create the environment {ENVIRONMENT},",
            f"  restricted to {branch}, then add JIRA_BASE_URL, JIRA_EMAIL and JIRA_API_TOKEN (a read-only service",
            "  account) as secrets of that environment, never as repository or organisation secrets:",
            f"    gh api -X PUT repos/{{owner}}/{{repo}}/environments/{ENVIRONMENT} --input - <<< "
            '\'{"deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}\'',
            f"    gh api -X POST repos/{{owner}}/{{repo}}/environments/{ENVIRONMENT}/deployment-branch-policies "
            f"-f name={branch} -f type=branch",
            f"    gh secret set JIRA_API_TOKEN --env {ENVIRONMENT}   (and JIRA_BASE_URL, JIRA_EMAIL)",
            "  A repository secret is given to any workflow on any branch, so anyone who can push a branch can read it.",
            "  Delete any repository secret of the same name, and replace a token that was ever kept as one.",
        ]
    elif tracker == "jira":
        lines += [
            "  Keep the Jira credentials (a read-only service account) in a protected variable given to the",
            f"  default branch alone, and run collect --no-secrets on every other branch.",
        ]
    lines += [
        f"  Protect {branch} with a required review, so the script the trusted job runs has been read by a second",
        "  person. Keep the actions pinned to commits, with an update bot to move the pins.",
        f"  The whole rule, with the reasons: {SECRETS}",
        f"  What the S Loop holds to and relies on, and how to report a fault: {DOCS}SECURITY.md",
    ]
    return lines


def measures(root: Path, script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), "--root", str(root), *args],
        capture_output=True, text=True, check=False,
    )


def summary(output: str) -> list[str]:
    """One line per measure, from a dry-run collection, for the person to read."""
    try:
        data = json.loads(output)
    except ValueError:
        return ["The first collection printed no readings."]
    lines = []
    for reading in data.get("readings", []):
        if reading["period"] != "rolling-90d":
            continue
        name = reading["measure"].replace("-", " ")
        if reading["status"] == "ok":
            lines.append(f"  {name}: {reading['value']} (from {reading['n']} records)")
        else:
            lines.append(f"  {name}: cannot be read yet, {reading['status'].replace('_', ' ')}")
    quality = data.get("quality", {})
    lines.append(f"  {quality.get('deployments', 0)} deployments found.")
    return lines


def repo_root(target: str) -> Path:
    top = quiet(Path(target).resolve(), "rev-parse", "--show-toplevel").strip()
    if not top:
        raise Refusal(f"{target} is not a git repository: run this from inside the repository to measure.")
    return Path(top)


def records_line(args: argparse.Namespace, root: Path) -> str:
    """The plan's line on change records: what is set, or the question to ask."""
    if args.run_records:
        if args.run_records.count("{change}") != 1:
            raise Refusal("--run-records takes a path with {change} once, such as 'changes/{change}-*.md'")
        return f"Change records: {args.run_records}; a change that lands with no step recorded is found by `verdicts`"
    seen = "This repository has a changes/ folder. " if (root / "changes").is_dir() else ""
    return (f"Change records: not set, so a change nobody recorded a step for goes unnoticed. {seen}Ask where each "
            "change's record is kept, and pass --run-records, such as 'changes/{change}-*.md' or 'changes/{change}/'")


def sprint_line(args: argparse.Namespace) -> str:
    """The plan's line on sprints: what is set, or the question to ask."""
    if args.sprint_start:
        try:
            datetime.strptime(args.sprint_start, "%Y-%m-%d")
        except ValueError:
            raise Refusal("--sprint-start takes a date, YYYY-MM-DD: the first day of any one sprint.")
    if args.sprint_weeks and args.sprint_days:
        raise Refusal("Give the sprint length once, with --sprint-weeks or --sprint-days.")
    if args.sprint_weeks < 0 or args.sprint_days < 0:
        raise Refusal("A sprint lasts at least one day.")
    days = args.sprint_days or args.sprint_weeks * 7
    if args.sprint_start:
        length = f"{days // 7} weeks" if days and days % 7 == 0 else f"{days} days" if days else "2 weeks"
        return f"Sprints: {length} each, one starting {args.sprint_start}; every trend on the dashboard is by sprint"
    return ("Sprints: not set. Ask the team the first day of one of its sprints and how many weeks a sprint "
            "lasts, and pass --sprint-start and --sprint-weeks; until then the dashboard counts two-week "
            "sprints from 2024-01-01")

def ticket_line(root: Path, tracker: str, args: argparse.Namespace) -> str:
    """The plan's line on ticket links: the address set, the one derived for a
    GitHub source, or, for any other tracker, the question to ask the team."""
    if args.browse_url:
        if not BROWSE_URL.match(args.browse_url) or len(re.findall(r"\{(?:key|number)\}", args.browse_url)) != 1:
            raise Refusal("work_items.browse_url (--browse-url) must start with https://, hold no spaces and "
                          "carry exactly one placeholder, {key} or {number}.")
    if tracker == "none":
        return ""
    if tracker in ("github", "pull_requests"):
        if args.browse_url:
            return f"Ticket links: {args.browse_url}, as given"
        repository = args.work_items_repository
        if not repository:
            match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$",
                              quiet(root, "remote", "get-url", "origin").strip())
            repository = match.group(1) if match else ""
        kind = "issues" if tracker == "github" else "pull"
        if not repository:
            return (f"Ticket links: derived at each collection as <server>/<owner>/<name>/{kind}/{{number}}; "
                    "pass --browse-url to use another address")
        return (f"Ticket links: https://github.com/{repository}/{kind}/{{number}}, derived from the repository "
                "(GITHUB_SERVER_URL replaces https://github.com on GitHub Enterprise); pass --browse-url to "
                "use another address")
    if args.browse_url:
        return f"Ticket links: {args.browse_url}"
    return f"Ticket links: not set, so tickets stay plain keys. Ask the team: {TICKET_QUESTION} Pass the answer as --browse-url"


def install(args: argparse.Namespace) -> list[str]:
    root = repo_root(args.target)
    if sys.version_info < (3, 10):
        raise Refusal("the measures need Python 3.10 or later.")
    found = detect(root)
    skills_dir = args.skills_dir or found["skills_dir"]
    deployments = args.deployments or found["deployments"]
    pattern = args.tag_pattern or found["tag_pattern"] or "v*"
    checks = args.checks or ("github" if found["github"] else "none")
    ci = args.ci or ("github" if found["github"] or (root / ".github").is_dir() else "none")
    target = root / skills_dir / SKILL
    script_rel = f"{skills_dir}/{SKILL}/scripts/measures.py"

    # On GitHub with no tracker named, each pull request is the work item, so cycle time has a source.
    tracker = args.work_items or ("jira" if args.jira_project else
                                  "pull_requests" if found["github"] and not found["work_item_projects"] else "none")
    if tracker == "jira" and not args.jira_project:
        raise Refusal("--work-items jira needs at least one --jira-project.")
    plan = [
        f"Repository: {root}",
        f"Copy the measures skill to {skills_dir}/{SKILL}/"
        + (" (replacing the copy there)" if target.exists() else ""),
        f"In production with full CI passed (deployments) read from: {deployments}"
        + (f", tags matching {pattern} ({found['tags']} tags now)" if deployments == "tags" else "")
        + (f", handovers in {args.handover_glob or found['handover_glob']}" if deployments == "handovers" else ""),
        "Work items: " + (
            f"Jira projects {', '.join(args.jira_project)}" if tracker == "jira" else
            "GitHub Issues" + (f" in {args.work_items_repository}" if args.work_items_repository else
                               " in this repository") if tracker == "github" else
            "each pull request is the work item (pass --work-items github or --work-items jira where the "
            "stories are kept in a tracker)" if tracker == "pull_requests" else
            "none, so cycle time reads 'no source'"
            + (f" (commits mention Jira keys {', '.join(found['work_item_projects'])}: pass "
               "--jira-project to read them)" if found["work_item_projects"] else "")
            + (f" (commits mention {found['github_issue_references']} GitHub issue or pull request "
               "numbers: pass --work-items github to read GitHub Issues)"
               if found["github_issue_references"] >= 3 else "")),
        ticket_line(root, tracker, args),
        f"Check results: {checks}" + (
            f", counting {', '.join(args.check_name)}" if args.check_name and checks != "none" else
            ", counting every check on the released commit: a check that always fails, such as an advisory scan, "
            "holds every release back, so name the ones that must pass with --check-name" if checks != "none" else ""),
        "Obligations: " + (f"the CI checks {', '.join(args.obligation_check)}, one obligation each"
                           if args.obligation_check else
                           "read from the release handovers; name the CI check that encodes each obligation "
                           "with --obligation-check where there are none"),
        sprint_line(args),
        records_line(args, root),
        "Measures store: " + ("the default branch, as asked (the nightly job must be allowed to push to it)"
                              if args.store_on_default_branch else
                              "a branch of its own, measures, in this repository, so nothing is pushed to the default "
                              "branch; ask the team before using the default branch instead "
                              "(--store-on-default-branch)"),
    ]
    if args.sprint_weeks:
        args.sprint_days = args.sprint_weeks * 7
    stages = {}
    for stage, meaning in (("version", "a version is released"), ("customer", "a release reaches customers")):
        source = getattr(args, f"{stage}_source") or "none"
        pattern_for = getattr(args, f"{stage}_tag_pattern")
        if source == "tags" and not pattern_for:
            raise Refusal(f"--{stage}-source tags needs --{stage}-tag-pattern.")
        stages[stage] = (source, pattern_for)
        plan.append(f"When {meaning}: " + (
            f"tags matching {pattern_for}" if source == "tags" else
            "recorded by the pipeline with measures.py record-release" if source == "recorded" else
            "releases published on GitHub" + (f" with tags matching {pattern_for}" if pattern_for else "")
            if source == "releases" else
            "read from the handovers" if source == "handovers" else
            "not set up, so time to " + stage + " reads 'no source'"))
    if len(found["tag_families"]) > 1:
        plan.append("Tag families found: " + ", ".join(f"{k} ({n})" for k, n in found["tag_families"].items())
                    + ". Say which marks a version, production and customer release.")
    ledger = (args.ledger or ("github" if found["github"] else "none")) == "github"
    if ledger and not found["github"]:
        raise Refusal("--ledger github reads pull requests from GitHub, and origin is not on GitHub.")
    marked = {"label": "a team:<name> label", "codeowners": "the CODEOWNERS owner of most of its files",
              "branch": "a <team>/ branch prefix", "title": "a <team>: title prefix"}[args.team_marker]
    plan.append(
        f"Pull requests: each merged one recorded by team ({marked}"
        + (f"; teams {', '.join(args.team)}" if args.team else "; say which teams with --team")
        + "), story and feature (a feature:<name> label), and reconciled with the release that carried it"
        + ("; authors kept, for a page of one's own" if args.ledger_authors else "")
        if ledger else "Pull requests: not recorded by team, story and feature (no ledger on this host)")
    plan += [
        f"Measures job (every push and nightly): {WORKFLOW}" + (
            ", and after each run of " + ", ".join(args.release_workflow) if args.release_workflow else
            "; where a workflow publishes releases with its own token, name it with --release-workflow, "
            "since such a release starts no run") if ci == "github" else
        "Measures job: none written; run `measures.py collect` on every push and nightly from your CI",
    ]
    if not found["remote"]:
        plan.append("No remote named origin: the measures live on the remote, so add one before the first collection.")
    if found["deployment_workflows"] and deployments != "recorded":
        plan.append("Deployment workflows found: " + ", ".join(found["deployment_workflows"])
                    + ". Tags stay the source; switch to recorded deployments with --deployments recorded.")
    plan = [line for line in plan if line]
    if args.plan:
        job = root / WORKFLOW
        stale = job.exists() and "sloop-measures-branch" not in job.read_text(encoding="utf-8", errors="ignore")
        return ["Plan, nothing changed:"] + ["  " + line for line in plan] + security_lines(root, tracker, ci, stale)

    done = ["Installed the S Loop measures:"] + ["  " + line for line in plan]
    with tempfile.TemporaryDirectory(prefix="sloop-measures-install-") as tmp:
        source = Path(args.source).resolve() if args.source else (local_source() if not args.ref else None)
        if source is None:
            source = fetch(args.ref or "main", Path(tmp))
        if not (source / "SKILL.md").exists():
            raise Refusal(f"{source} is not the measures skill: it holds no SKILL.md.")
        copy_skill(source, target)
    script = target / "scripts" / "measures.py"

    # The configuration is written to the checkout, for the team's review; the store itself is started on
    # the branch it names by the first nightly collection.
    init = ["--local", "init", "--deployments", deployments, "--tag-pattern", pattern, "--checks", checks]
    for name in args.check_name:
        init += ["--check-name", name]
    if args.handover_glob or found["handover_glob"]:
        init += ["--handover-glob", args.handover_glob or found["handover_glob"]]
    init += ["--work-items", tracker]
    for key in args.jira_project:
        init += ["--jira-project", key]
    if args.work_items_repository:
        init += ["--work-items-repository", args.work_items_repository]
    if args.browse_url and tracker != "none":
        init += ["--browse-url", args.browse_url]
    if args.run_records:
        init += ["--run-records", args.run_records]
    for name in args.obligation_check:
        init += ["--obligation-check", name]
    if args.sprint_start:
        init += ["--sprint-start", args.sprint_start]
    if args.sprint_days:
        init += ["--sprint-days", str(args.sprint_days)]
    for stage, (source, pattern_for) in stages.items():
        init += [f"--{stage}-source", source]
        if pattern_for:
            init += [f"--{stage}-tag-pattern", pattern_for]
    if ledger:
        init += ["--ledger", "github", "--team-marker", args.team_marker]
        for team in args.team:
            init += ["--team", team]
        if args.ledger_authors:
            init.append("--ledger-authors")
    if args.store_on_default_branch:
        init.append("--store-on-default-branch")
    if args.force:
        init.append("--force")
    result = measures(root, script, *init)
    done += ["  " + line for line in result.stdout.strip().splitlines() if line.startswith(("Wrote", "Added", "measures"))]
    if "already exists" in result.stdout:
        done.append("  measures/config.json already exists and was left as it is (use --force to replace it).")

    old_job = False
    if ci == "github":
        workflow = root / WORKFLOW
        if workflow.exists() and not args.force:
            old_job = "sloop-measures-branch" not in workflow.read_text(encoding="utf-8", errors="ignore")
            done.append(f"  {WORKFLOW} already exists and was left as it is (use --force to replace it).")
        else:
            workflow.parent.mkdir(parents=True, exist_ok=True)
            branch = default_branch(root)
            workflow.write_text(workflow_text(target, script_rel, args.release_workflow, branch), encoding="utf-8")
            done.append(f"  Wrote {WORKFLOW}: only the job on {branch} is handed a stored secret.")

    first = measures(root, script, "--local", "collect", "--dry-run")
    done.append("The first readings, over 90 days, saved nowhere:")
    done += summary(first.stdout)
    done += [
        "Next:",
        f"  Commit {skills_dir}/{SKILL}/, measures/config.json, .gitignore"
        + (f" and {WORKFLOW}" if ci == "github" else "") + " through your usual review.",
        "  Once merged, the nightly job keeps one shared measures file, and the dashboard page beside it, "
        + ("on the default branch." if args.store_on_default_branch else "on the measures branch."),
    ]
    done += security_lines(root, tracker, ci, old_job)
    if tracker in ("github", "pull_requests") and ci != "github":
        done.append("  Give the nightly collection a GITHUB_TOKEN that can read the repository's issues.")
    return done


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="install.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--target", default=".", help="the repository to install into (default: here)")
    parser.add_argument("--plan", action="store_true", help="say what would be done, and change nothing")
    parser.add_argument("--skills-dir", default="", help="where the agent reads skills from (default: detected)")
    parser.add_argument("--source", default="", help="a copy of skills/sloop-measures to install from")
    parser.add_argument("--ref", default="", help="the S Loop release or branch to download (default: main)")
    parser.add_argument("--deployments", choices=["tags", "recorded", "handovers"], default="")
    parser.add_argument("--tag-pattern", default="")
    parser.add_argument("--handover-glob", default="")
    parser.add_argument("--work-items", choices=["none", "jira", "github", "pull_requests"], default="",
                        help="where the stories are kept, chosen apart from where the code is hosted"
                             " (default on GitHub: each pull request)")
    parser.add_argument("--jira-project", action="append", default=[], help="a Jira project key; repeat for more")
    parser.add_argument("--work-items-repository", default="",
                        help="owner/name of the GitHub repository holding the issues, if not this one")
    parser.add_argument("--browse-url", default="",
                        help="where a person opens a ticket, with {key} or {number} where the key goes"
                             " (default: derived for GitHub sources, plain keys otherwise)")
    parser.add_argument("--checks", choices=["none", "github"], default="")
    parser.add_argument("--check-name", action="append", default=[],
                        help="a check that must pass before a release counts, by the name the code host shows on "
                             "the commit (on GitHub the job's name, not the workflow's); repeat for more "
                             "(default: every check on the commit)")
    parser.add_argument("--release-workflow", action="append", default=[], metavar="NAME",
                        help="a workflow that publishes releases with its own GITHUB_TOKEN, by its name; the "
                             "measures job then runs when it finishes, since such a release starts no run "
                             "(repeat for more)")
    for stage, meaning in (("version", "a version is released"), ("customer", "a release reaches customers")):
        parser.add_argument(f"--{stage}-source", choices=["none", "tags", "releases", "recorded", "handovers"], default="",
                            help=f"how the record shows that {meaning} (default: not set up)")
        parser.add_argument(f"--{stage}-tag-pattern", default="", help=f"the tags that mark that {meaning}")
    parser.add_argument("--run-records", default="",
                        help="where each change's record is kept, with {change} for its identifier, such as "
                             "'changes/{change}-*.md'")
    parser.add_argument("--sprint-start", default="", help="the first day of any one sprint, YYYY-MM-DD")
    parser.add_argument("--sprint-weeks", type=int, default=0, help="weeks in a sprint, the team's cadence (default 2)")
    parser.add_argument("--sprint-days", type=int, default=0, help="days in a sprint, where it is not whole weeks")
    parser.add_argument("--obligation-check", action="append", default=[],
                        help="a CI check that encodes one selected obligation; repeat for more")
    parser.add_argument("--ci", choices=["none", "github"], default="", help="write the nightly job for this CI")
    parser.add_argument("--ledger", choices=["none", "github"], default="",
                        help="record every merged pull request by team, story and feature (default on GitHub: github)")
    parser.add_argument("--team", action="append", default=[], help="a team that works in the repository; repeat for more")
    parser.add_argument("--team-marker", choices=["label", "codeowners", "branch", "title"], default="label",
                        help="how a pull request says which team it is from (default: a team:<name> label)")
    parser.add_argument("--ledger-authors", action="store_true",
                        help="keep each pull request's author, so a person can draw a page of their own")
    parser.add_argument("--store-on-default-branch", action="store_true",
                        help="keep the measures on the default branch rather than a branch of their own")
    parser.add_argument("--force", action="store_true", help="replace an existing configuration and job")
    parser.add_argument("--detect", action="store_true", help="print what the repository shows, as JSON, and stop")
    args = parser.parse_args(argv)
    try:
        if args.detect:
            print(json.dumps(detect(repo_root(args.target)), indent=2))
            return 0
        print("\n".join(install(args)))
        return 0
    except Refusal as refusal:
        print(f"Not installed: {refusal}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
