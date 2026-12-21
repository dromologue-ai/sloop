#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright 2026 dromologue.ai
"""Set the S Loop up in a repository: the skills, superpowers, and the team's answers.

Reads the repository first, then installs the S Loop skills where the team's
agent reads skills, puts superpowers in at its latest release (as a Claude Code
plugin, or as copied skills for any other agent), optionally adds the ontology
builder skills, and writes the team's answers to `sloop.json`. The measures are
set up afterwards by the measures installer, with the answers this script prints.

    python3 setup.py --plan            # what the repository shows, and what is still to ask
    python3 setup.py --tier standard --style A --confirmer "Priya Shah" ...

Python 3.10 or later and git, standard library only. It changes files in the
working tree only, and commits and pushes nothing.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path, PurePosixPath
from typing import Any

REPOSITORY = "dromologue-ai/sloop"
ARCHIVE = "https://codeload.github.com/{repo}/tar.gz/{ref}"
SUPERPOWERS = "https://github.com/obra/superpowers"
SUPERPOWERS_MARKETPLACE = {"source": {"source": "github", "repo": "obra/superpowers-marketplace"}}
SUPERPOWERS_PLUGIN = "superpowers@superpowers-marketplace"
CONFIG = "sloop.json"
LEFT_OUT = {"tests", "__pycache__"}
TIERS = ("guided", "standard", "lean")
STYLES = ("A", "B")
RELEASE_TAG = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
CONSTITUTIONS = ("CONSTITUTION.md", "constitution.md", "docs/constitution.md", ".specify/memory/constitution.md")
CI_FILES = {
    "github-actions": ".github/workflows",
    "gitlab-ci": ".gitlab-ci.yml",
    "azure-pipelines": "azure-pipelines.yml",
    "jenkins": "Jenkinsfile",
    "circleci": ".circleci/config.yml",
    "bitbucket-pipelines": "bitbucket-pipelines.yml",
    "buildkite": ".buildkite",
}
RUNTIMES = {
    "claude-code": (".claude", "CLAUDE.md"),
    "codex": ("AGENTS.md", ".codex"),
    "gemini": (".gemini", "GEMINI.md"),
    "cursor": (".cursor",),
}
DOCS = "https://github.com/dromologue-ai/sloop/blob/main/"
SP = "https://github.com/obra/superpowers"
# The questions setup asks, in order, each with the pages a person can read
# before answering. A question the repository answers is offered as a proposal.
QUESTIONS = [
    ("runtime", "Which agents does the team build with (Claude Code, Codex, Gemini CLI, Cursor, others)?",
     [("Where each agent reads skills", DOCS + "README.md#deploying-the-skills-in-your-ai-tool")]),
    ("host", "Where is the code hosted, and what is the default branch?",
     [("The files the loop keeps, and where", DOCS + "skills/sloop-method/references/files.md")]),
    ("merge", "Who may merge to the default branch, and which checks must pass first?",
     [("Review by somebody who did not build it", DOCS + "docs/explainers/practices/S-ship-09.md"),
      ("The enforced layer runs before release", DOCS + "docs/explainers/practices/S-ship-02.md")]),
    ("ci", "Which CI system runs the checks, and which of its checks encode the team's obligations?",
     [("Obligation checks run from the first commit", DOCS + "docs/explainers/practices/S-scaffold-06.md"),
      ("Obligations discharged", DOCS + "docs/explainers/measures/obligations-discharged.md")]),
    ("tracker", "Where are the stories and features kept, and what address opens one ({key} for its key)?",
     [("Cycle time, and where its clock starts", DOCS + "docs/explainers/measures/cycle-time.md"),
      ("Setting up the tracker", DOCS + "skills/sloop-measures/references/setup.md")]),
    ("teams", "Which teams work in this repository, and how does a pull request say which team it is from?",
     [("The ledger: pull requests by team, story and feature",
       DOCS + "skills/sloop-measures/references/definitions.md#the-ledger-pull-requests-by-team-story-and-feature"),
      ("Choosing the team marker",
       DOCS + "skills/sloop-measures/references/setup.md#several-teams-one-repository-the-ledger")]),
    ("release", "How does a change reach production, and what marks a version, a production deployment and a "
                "release to customers?",
     [("Time to version", DOCS + "docs/explainers/measures/time-to-version.md"),
      ("Change lead time", DOCS + "docs/explainers/measures/change-lead-time.md"),
      ("Time to customer", DOCS + "docs/explainers/measures/time-to-customer.md")]),
    ("incidents", "Where is a failed deployment or an incident recorded?",
     [("Change failure rate", DOCS + "docs/explainers/measures/change-failure-rate.md"),
      ("Failed deployment recovery time", DOCS + "docs/explainers/measures/failed-deployment-recovery-time.md")]),
    ("cadence", "When does a sprint start, and how many weeks does it last?",
     [("Deployment frequency", DOCS + "docs/explainers/measures/deployment-frequency.md")]),
    ("ceremony", "Which tier should a change run at by default (Guided, Standard, Lean), in which specification "
                 "style (A requirements, B contracts), and who confirms obligations that the builders propose?",
     [("Choosing the tier", DOCS + "docs/explainers/practices/S-method-01.md"),
      ("Choosing the specification style", DOCS + "docs/explainers/practices/S-method-02.md"),
      ("Why somebody else confirms the obligations", DOCS + "docs/explainers/practices/S-scaffold-02.md"),
      ("The working practices a change runs", DOCS + "skills/sloop-practices/SKILL.md")]),
    ("extras", "Install superpowers (needed for the working disciplines) and the ontology builder skills?",
     [("superpowers, and what each of its skills does", SP + "#readme"),
      ("Which S Loop discipline each superpowers skill runs", DOCS + "docs/explainers/README.md#the-working-practices"),
      ("The ontology builder skills", DOCS + "ontology-skills/README.md")]),
    ("measures", "Turn the measures on, keep them on their own branch or the default branch, and who reads them?",
     [("The ten measures", DOCS + "docs/explainers/README.md#the-measures"),
      ("The measures skill", DOCS + "skills/sloop-measures/SKILL.md"),
      ("The measures on a commit and on a schedule",
       DOCS + "skills/sloop-measures/references/setup.md#the-scheduled-job-and-every-commit")]),
    ("page", "Create the page that shows the measures: one for everyone who uses the repository, one for each "
             "team, and one of your own pull requests?",
     [("What the page shows", DOCS + "skills/sloop-measures/references/dashboard.md"),
      ("The three pages, and who each is for",
       DOCS + "skills/sloop-measures/references/dashboard.md#the-ledger-on-the-page"),
      ("What is kept about a person, and what is not", DOCS + "skills/sloop-measures/references/setup.md#privacy")]),
    ("security", "Who owns the repository's security settings, is the default branch protected by review, and "
                 "where will stored credentials be kept?",
     [("What the S Loop holds to on security, and what it relies on", DOCS + "SECURITY.md"),
      ("No stored secret within reach of a branch",
       DOCS + "skills/sloop-measures/references/setup.md#no-stored-secret-within-reach-of-a-branch"),
      ("The secrets the measures read", DOCS + "skills/sloop-measures/references/setup.md#secrets")]),
]
SECRETS = DOCS + "skills/sloop-measures/references/setup.md#no-stored-secret-within-reach-of-a-branch"
OLD_JOB = Path(".github") / "workflows" / "measures.yml"


def security_lines(root: Path, found: dict[str, Any], args: argparse.Namespace) -> list[str]:
    """The security guidance, said in full at every setup: what the S Loop does
    by itself, and what only the repository's owner can do. The agent reads
    every line of it to the person; none is left for them to find later."""
    branch = args.default_branch or found["default_branch"] or "main"
    owner = getattr(args, "security_owner", "") or "the repository's owner"
    lines = [
        f"Security, to explain to the person and settle before the first run (owner: {owner}):",
        f"  1. Keep every stored credential (a Jira or Confluence token) as a secret of the GitHub environment "
        f"sloop-measures, restricted to {branch}, and never as a repository or organisation secret. A push to any "
        "branch runs that branch's copy of a workflow, so a repository secret can be read by anyone who can push "
        f"a branch. The two commands: [No stored secret within reach of a branch]({SECRETS}).",
        "  2. Replace any tracker token that was ever kept as a repository secret while the measures job from "
        f"S Loop 3.3.0 or earlier was installed. It must be treated as read. [Why, and how]({SECRETS}).",
        "  3. Where the measures job was installed from S Loop 3.3.0 or earlier, write it again: run the measures "
        "installer with --force, then review and merge the new .github/workflows/measures.yml. "
        f"[The measures installer]({DOCS}skills/sloop-measures-install/SKILL.md).",
        f"  4. Protect {branch}: require a review by somebody who did not build the change, and the enforced checks, "
        "before a merge. The job that is handed secrets runs the script as it stands on that branch, so review "
        f"there is what keeps it honest. [Review by somebody who did not build it]({DOCS}docs/explainers/practices/S-ship-09.md).",
        "  5. Read the tracker with a service account that can read the named projects and nothing else, and "
        f"replace its token on a schedule. Keep the publishing credential apart from it. [The secrets the measures read]({DOCS}skills/sloop-measures/references/setup.md#secrets).",
        "  6. Never add a secret to the job that runs on branches, never switch a job to pull_request_target, and "
        "never weaken either to make a run pass. Keep every action pinned to a commit, with an update bot to move "
        f"the pins. [What the S Loop holds to]({DOCS}SECURITY.md).",
        "  7. Setup commits and pushes nothing. Every file it wrote, the workflow included, goes through the "
        "team's own review before it runs.",
        f"  8. Report a suspected vulnerability in the S Loop privately, not in a public issue. [How to report]({DOCS}SECURITY.md#reporting-a-fault).",
    ]
    job = root / OLD_JOB
    if job.exists() and "sloop-measures-branch" not in job.read_text(encoding="utf-8", errors="ignore"):
        lines.append(f"  WARNING: {OLD_JOB} here was written before S Loop 3.4.0 and hands its secrets to a run on any "
                     "branch. Do items 1, 2 and 3 now.")
    return lines


class Refusal(Exception):
    """Setup cannot go ahead; the message says why and what to do."""


def git(root: Path | None, *args: str) -> str:
    command = ["git", *(["-C", str(root)] if root else []), *args]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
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

def detect(root: Path) -> dict[str, Any]:
    found: dict[str, Any] = {}
    url = quiet(root, "remote", "get-url", "origin").strip()
    host = "none"
    for name, pattern in (("github", r"github\.com[:/]"), ("gitlab", r"gitlab"), ("bitbucket", r"bitbucket"),
                          ("azure-devops", r"dev\.azure\.com|visualstudio\.com")):
        if url and re.search(pattern, url):
            host = name
            break
    else:
        host = "other" if url else "none"
    found["host"] = host
    head = quiet(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").strip()
    found["default_branch"] = head.split("/", 1)[1] if "/" in head else (
        quiet(root, "branch", "--show-current").strip() or "main")
    found["ci"] = [name for name, path in CI_FILES.items() if (root / path).exists()]
    found["runtimes"] = [name for name, marks in RUNTIMES.items() if any((root / m).exists() for m in marks)]
    found["skills_dir"] = ".claude/skills" if "claude-code" in found["runtimes"] else ".agents/skills"
    found["constitution"] = next((c for c in CONSTITUTIONS if (root / c).exists()), "")
    found["codeowners"] = next((c for c in ("CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS")
                                if (root / c).exists()), "")
    found["measures_installed"] = (root / "measures" / "config.json").exists()
    found["configured"] = (root / CONFIG).exists()
    return found


def open_questions(found: dict[str, Any]) -> list[str]:
    """Every question, each with what the repository already suggests."""
    hints = {
        "runtime": ", ".join(found["runtimes"]) or "none found",
        "host": f"{found['host']}, default branch {found['default_branch']}",
        "merge": f"CODEOWNERS at {found['codeowners']}" if found["codeowners"] else "",
        "ci": ", ".join(found["ci"]) or "none found",
        "ceremony": f"constitution at {found['constitution']}" if found["constitution"] else "no constitution yet",
        "measures": "already installed" if found["measures_installed"] else "",
        "security": (f"CODEOWNERS at {found['codeowners']}" if found["codeowners"] else "no CODEOWNERS file")
                    + "; branch protection and secrets are settings the repository does not show, so ask",
    }
    lines = []
    for key, question, reading in QUESTIONS:
        hint = hints.get(key)
        line = question + (f" (the repository shows: {hint})" if hint else "")
        line += "\n   Read first: " + "; ".join(f"[{label}]({url})" for label, url in reading)
        lines.append(line)
    return lines


# --------------------------------------------------------------------------
# Getting the S Loop skills

def local_source() -> Path | None:
    """The S Loop repository this script sits in, when it is a checkout."""
    parents = Path(__file__).resolve().parents
    root = parents[3] if len(parents) > 3 else None
    return root if root and (root / "skills" / "sloop-method" / "SKILL.md").exists() else None


def fetch(ref: str, into: Path) -> Path:
    """Download the S Loop at `ref` and unpack its skills and ontology builder skills."""
    url = ARCHIVE.format(repo=REPOSITORY, ref=ref)
    try:
        with urllib.request.urlopen(url, timeout=120) as response:
            data = response.read()
    except OSError as error:
        raise Refusal(f"could not download {url}: {error}. Pass --source with a clone of the S Loop.") from None
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member in archive.getmembers():
            parts = PurePosixPath(member.name).parts
            if len(parts) < 3 or parts[1] not in ("skills", "ontology-skills"):
                continue
            if ".." in parts or member.issym() or member.islnk() or not (member.isfile() or member.isdir()):
                continue
            target = into.joinpath(*parts[1:])
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            source = archive.extractfile(member)
            if source is not None:
                target.write_bytes(source.read())
    if not (into / "skills" / "sloop-method" / "SKILL.md").exists():
        raise Refusal(f"the download from {url} holds no S Loop skills")
    return into


def sloop_skills(source: Path) -> list[Path]:
    return sorted(p.parent for p in (source / "skills").glob("sloop-*/SKILL.md"))


def ontology_skills(source: Path) -> list[Path]:
    return sorted(p.parent for p in (source / "ontology-skills").glob("*/SKILL.md"))


def copy_skill(source: Path, target: Path) -> None:
    if source.resolve() == target.resolve():
        return
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target, ignore=lambda _, names: [n for n in names if n in LEFT_OUT])


# --------------------------------------------------------------------------
# superpowers, always at its latest release

def latest_superpowers(repository: str = "") -> str:
    repository = repository or SUPERPOWERS
    best: tuple[tuple[int, ...], str] | None = None
    for line in git(None, "ls-remote", "--tags", repository).splitlines():
        name = line.split("\t")[1].removeprefix("refs/tags/")
        match = RELEASE_TAG.match(name)
        if match:
            key = tuple(int(p) for p in match.groups())
            if best is None or key > best[0]:
                best = (key, name)
    if best is None:
        raise Refusal(f"{repository} has no release tag of the form vX.Y.Z")
    return best[1]


def copy_superpowers(target: Path, repository: str = "") -> tuple[str, list[str]]:
    repository = repository or SUPERPOWERS
    tag = latest_superpowers(repository)
    with tempfile.TemporaryDirectory() as work:
        tree = Path(work) / "superpowers"
        git(None, "clone", "--quiet", "--depth", "1", "--branch", tag, repository, str(tree))
        names = sorted(p.parent.name for p in (tree / "skills").glob("*/SKILL.md"))
        for name in names:
            copy_skill(tree / "skills" / name, target / name)
            if (tree / "LICENSE").exists() and not (target / name / "LICENSE").exists():
                shutil.copy2(tree / "LICENSE", target / name / "LICENSE")
    return tag, names


def enable_superpowers_plugin(root: Path) -> Path:
    """Add the superpowers marketplace and plugin to the project's Claude Code settings,
    keeping everything else in them. Claude Code then keeps the plugin at its latest release."""
    path = root / ".claude" / "settings.json"
    settings: dict[str, Any] = {}
    if path.exists():
        try:
            settings = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise Refusal(f"{path} is not valid JSON ({error}); fix it, then run setup again") from None
    settings.setdefault("extraKnownMarketplaces", {})["superpowers-marketplace"] = SUPERPOWERS_MARKETPLACE
    settings.setdefault("enabledPlugins", {})[SUPERPOWERS_PLUGIN] = True
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    return path


# --------------------------------------------------------------------------
# Installing

def repo_root(target: str) -> Path:
    path = Path(target).resolve()
    top = quiet(path, "rev-parse", "--show-toplevel").strip() if path.is_dir() else ""
    if not top:
        raise Refusal(f"{path} is not a git repository; run setup inside the repository the team works in")
    return Path(top)


def skills_dirs(args: argparse.Namespace, found: dict[str, Any]) -> list[str]:
    """Every folder the team's agents read skills from. Claude Code reads
    `.claude/skills`; the others read `.agents/skills`. A team that builds
    with both needs the skills in both, or one agent finds none."""
    if args.skills_dir:
        return [args.skills_dir]
    runtimes = args.runtime or found["runtimes"]
    dirs = []
    if "claude-code" in runtimes or not runtimes:
        dirs.append(".claude/skills")
    if any(name != "claude-code" for name in runtimes):
        dirs.append(".agents/skills")
    return dirs if runtimes else [found["skills_dir"]]


def answers(args: argparse.Namespace, found: dict[str, Any], superpowers: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema": "1.3.0",
        "runtimes": args.runtime or found["runtimes"] or ["other"],
        "skills_dir": skills_dirs(args, found)[0],
        "skills_dirs": skills_dirs(args, found),
        "host": {"kind": args.host or found["host"], "default_branch": args.default_branch or found["default_branch"]},
        "merge": {"who": args.merger, "required_checks": args.required_check},
        "ci": {"kind": args.ci or (found["ci"][0] if found["ci"] else "none"), "obligation_checks": args.obligation_check},
        "tracker": {"kind": args.tracker, "browse_url": args.browse_url},
        "teams": {"names": args.team, "marked_by": args.team_marker},
        "release": {"route": args.release_route},
        "incidents": {"source": args.incidents},
        "ceremony": {"tier": args.tier, "style": args.style, "constitution": args.constitution or found["constitution"],
                     "confirmer": args.confirmer},
        "superpowers": superpowers,
        "ontology_skills": args.ontology_skills,
        "measures": {"on": not args.no_measures, "store": "default-branch" if args.store_on_default_branch else "measures",
                     "readers": args.reader},
        "page": {"shared": not args.no_page and not args.no_measures,
                 "personal": args.personal_page and not args.no_measures},
        "security": {"owner": args.security_owner, "secrets": "environment:sloop-measures"},
    }


def validate(args: argparse.Namespace) -> None:
    if args.tier not in TIERS:
        raise Refusal(f"--tier must be one of {', '.join(TIERS)}")
    if args.style not in STYLES:
        raise Refusal("--style must be A (requirements and criteria) or B (contracts)")
    if args.browse_url and not re.match(r"^https://\S*\{(key|number)\}\S*$", args.browse_url):
        raise Refusal("--browse-url must start with https:// and hold {key} or {number} where the ticket goes")
    if not args.confirmer:
        raise Refusal("--confirmer is needed: the person who confirms the obligations the builders propose "
                      "(S Loop never lets the builder confirm their own)")


TRACKERS = {"github": "github", "github-issues": "github", "jira": "jira", "pull-requests": "pull_requests",
            "pull_requests": "pull_requests", "none": "none"}


def measures_command(skills_dir: str, args: argparse.Namespace, host: str = "", ci: str = "") -> str:
    """The installer's command with every answer already given, so nobody
    types an answer twice or loses one between the two skills."""
    parts = ["python3", f"{skills_dir}/sloop-measures-install/scripts/install.py", "--plan",
             "--skills-dir", skills_dir]
    tracker = TRACKERS.get(str(args.tracker).strip().lower().replace(" ", "-"))
    if tracker and tracker != "none":
        parts += ["--work-items", tracker]
    for check in args.required_check:
        parts += ["--check-name", f"'{check}'"]
    if ci:
        parts += ["--ci", "github" if ci == "github-actions" else "none"]
    if host and host != "github":
        parts += ["--ledger", "none"]
    if args.store_on_default_branch:
        parts.append("--store-on-default-branch")
    if args.browse_url:
        parts += ["--browse-url", f"'{args.browse_url}'"]
    for check in args.obligation_check:
        parts += ["--obligation-check", check]
    for team in args.team:
        parts += ["--team", team]
    if args.team or args.team_marker != "label":
        parts += ["--team-marker", args.team_marker]
    if args.personal_page:
        parts.append("--ledger-authors")
    return " ".join(parts)


def page_lines(skills_dir: str, args: argparse.Namespace) -> list[str]:
    """How each reader gets the page: static HTML, the same in any agent or browser."""
    script = f"python3 {skills_dir}/sloop-measures/scripts/measures.py dashboard"
    lines = ["The measures page for everyone is written by the measures job after each collection, as "
             "measures/dashboard.html in the store, with one page for each team in measures/teams/. "
             f"To open it now: {script} --out measures.html"]
    if args.personal_page:
        lines.append(f"A page of your own pull requests: {script} --author <your login> --out my-measures.html "
                     "(written where you ask, never kept in the store)")
    lines.append("Each page is one HTML file with no script: open it in a browser, or have the agent show it "
                 "(in Claude, as an artifact).")
    return lines


def install(args: argparse.Namespace) -> list[str]:
    root = repo_root(args.target)
    found = detect(root)
    if args.plan:
        lines = [f"Repository: {root}", json.dumps(found, indent=2, sort_keys=True), "", "Questions to ask:"]
        lines += [f"{n}. {q}" for n, q in enumerate(open_questions(found), 1)]
        lines.append("")
        lines += security_lines(root, found, args)
        lines.append("")
        lines.append("Nothing was changed.")
        return lines
    validate(args)
    every_dir = [root / d for d in skills_dirs(args, found)]
    skills_dir = every_dir[0]
    report = []

    with tempfile.TemporaryDirectory() as work:
        source = Path(args.source).resolve() if args.source else local_source() or fetch(args.ref, Path(work))
        installed = sloop_skills(source)
        if not installed:
            raise Refusal(f"{source} holds no S Loop skills under skills/")
        for skill in installed:
            for folder in every_dir:
                copy_skill(skill, folder / skill.name)
        report.append(f"Installed {len(installed)} S Loop skills in {', '.join(str(d) for d in every_dir)}: "
                      + ", ".join(s.name for s in installed))
        if args.ontology_skills:
            extra = ontology_skills(source)
            for skill in extra:
                for folder in every_dir:
                    copy_skill(skill, folder / skill.name)
            report.append(f"Installed {len(extra)} ontology builder skills in {skills_dir}")

    runtimes = args.runtime or found["runtimes"]
    mode = args.superpowers or ("plugin" if runtimes == ["claude-code"] else "copy")
    superpowers: dict[str, Any] = {"mode": mode}
    if mode == "plugin":
        path = enable_superpowers_plugin(root)
        report.append(f"Enabled the superpowers plugin in {path}; Claude Code keeps it at its latest release")
    elif mode == "copy":
        tag, names = copy_superpowers(skills_dir, args.superpowers_repository)
        for folder in every_dir[1:]:
            for name in names:
                copy_skill(skills_dir / name, folder / name)
        superpowers["version"] = tag
        report.append(f"Installed superpowers {tag}, {len(names)} skills, in {skills_dir}; "
                      "run setup again to take a newer release")
    else:
        report.append("superpowers left out: the steps name its skills, so the working disciplines will not run "
                      "until it is installed")

    config = root / CONFIG
    if config.exists() and not args.force:
        report.append(f"Kept the team's answers in {config}; pass --force to replace them")
    else:
        config.write_text(json.dumps(answers(args, found, superpowers), indent=2) + "\n", encoding="utf-8")
        report.append(f"Wrote the team's answers to {config}")

    if not args.no_measures:
        report.append("Next, set up the measures with the answers given: "
                      + measures_command(skills_dirs(args, found)[0], args,
                                         args.host or found["host"],
                                         args.ci or (found["ci"][0] if found["ci"] else "none")))
        if not args.no_page:
            report += page_lines(skills_dirs(args, found)[0], args)
    report += security_lines(root, found, args)
    report.append("Nothing was committed or pushed; review the changes and commit them.")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--target", default=".", help="the repository to set up (default: here)")
    parser.add_argument("--plan", action="store_true", help="show what the repository shows and the questions; change nothing")
    parser.add_argument("--source", help="a clone of the S Loop to install from")
    parser.add_argument("--ref", default="main", help="the S Loop release or branch to download (default: main)")
    parser.add_argument("--skills-dir", help="where the agent reads skills (default: detected)")
    parser.add_argument("--runtime", action="append", default=[], help="an agent the team uses; repeat")
    parser.add_argument("--host", help="where the code is hosted")
    parser.add_argument("--default-branch")
    parser.add_argument("--merger", default="", help="who may merge to the default branch")
    parser.add_argument("--required-check", action="append", default=[], help="a check that must pass to merge; repeat")
    parser.add_argument("--ci", help="the CI system")
    parser.add_argument("--obligation-check", action="append", default=[], help="a CI check that encodes an obligation")
    parser.add_argument("--tracker", default="none", help="where stories and features are kept")
    parser.add_argument("--browse-url", default="", help="the address that opens a ticket, with {key}")
    parser.add_argument("--team", action="append", default=[], help="a team that works in the repository; repeat")
    parser.add_argument("--team-marker", default="label", choices=("label", "codeowners", "branch", "title"),
                        help="how a pull request names its team (default: a team:<name> label)")
    parser.add_argument("--no-page", action="store_true", help="do not set up the page that shows the measures")
    parser.add_argument("--personal-page", action="store_true",
                        help="also keep each pull request's author, so a person can draw a page of their own")
    parser.add_argument("--release-route", default="", help="how a change reaches production, in the team's words")
    parser.add_argument("--incidents", default="none", help="where failed deployments and incidents are recorded")
    parser.add_argument("--tier", default="standard", help="the default tier: guided, standard or lean")
    parser.add_argument("--style", default="A", help="the default specification style: A or B")
    parser.add_argument("--constitution", help="the constitution's path, if not detected")
    parser.add_argument("--confirmer", default="", help="who confirms the obligations the builders propose")
    parser.add_argument("--superpowers", choices=("plugin", "copy", "none"),
                        help="plugin for Claude Code, copy for any other agent (default: chosen from the runtimes)")
    parser.add_argument("--superpowers-repository", default="", help=argparse.SUPPRESS)
    parser.add_argument("--ontology-skills", action="store_true", help="also install the ontology builder skills")
    parser.add_argument("--no-measures", action="store_true", help="leave the measures out")
    parser.add_argument("--store-on-default-branch", action="store_true", help="keep the measures on the default branch")
    parser.add_argument("--reader", action="append", default=[], help="who reads the measures; repeat")
    parser.add_argument("--security-owner", default="",
                        help="who owns the repository's security settings: the environment that holds the secrets, "
                             "branch protection and token rotation")
    parser.add_argument("--force", action="store_true", help="replace sloop.json if it exists")
    args = parser.parse_args(argv)
    try:
        for line in install(args):
            print(line)
    except Refusal as refusal:
        print(f"Setup refused: {refusal}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
