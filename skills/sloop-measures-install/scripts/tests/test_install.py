# SPDX-License-Identifier: MIT
# Copyright 2026 dromologue.ai
"""Tests for install.py. Each test carries the acceptance criterion it binds,
from ../../SKILL.md, as a `SPEC:` marker.

Run from the repository root:
    python3 -m unittest discover -s skills/sloop-measures-install/scripts/tests
"""

from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import install as i  # noqa: E402

SOURCE = HERE.parents[2] / "sloop-measures"


def run(cwd: Path, *args: str, when: str = "2026-11-01T10:00:00Z") -> str:
    env = dict(os.environ, GIT_AUTHOR_NAME="T", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="T", GIT_COMMITTER_EMAIL="t@example.com",
               GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    return subprocess.run(args, cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout


class Repo:
    def __init__(self, path: Path, github: bool = True):
        self.path = path
        run(path, "git", "init", "--quiet", "--initial-branch=main")
        if github:
            run(path, "git", "remote", "add", "origin", "https://github.com/example/shop.git")

    def commit(self, message: str, when: str) -> None:
        name = f"f{len(list(self.path.glob('f*')))}"
        (self.path / name).write_text(message, encoding="utf-8")
        run(self.path, "git", "add", name, when=when)
        run(self.path, "git", "commit", "--quiet", "-m", message, when=when)

    def tag(self, name: str, when: str) -> None:
        run(self.path, "git", "tag", "-a", name, "-m", name, when=when)


def cli(*args: str) -> tuple[int, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = i.main(list(args))
    return code, out.getvalue() + err.getvalue()


class Install(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Repo(Path(self.tmp.name))
        for day in range(1, 8):
            self.repo.commit(f"SHOP-{day} change", f"2026-12-{day:02d}T08:00:00Z")
            self.repo.tag(f"v1.{day}.0", f"2026-12-{day:02d}T12:00:00Z")
        os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"

    def tearDown(self):
        os.environ.pop("SLOOP_MEASURES_NOW", None)
        self.tmp.cleanup()

    def test_installs_the_skill_config_and_job(self):
        # SPEC: AC-INST-01
        code, output = cli("--target", str(self.repo.path), "--source", str(SOURCE))
        self.assertEqual(code, 0, output)
        installed = self.repo.path / ".agents" / "skills" / "sloop-measures"
        self.assertTrue((installed / "scripts" / "measures.py").exists())
        self.assertTrue((installed / "ontology" / "ontology.ttl").exists())
        self.assertFalse((installed / "scripts" / "tests").exists())
        config = json.loads((self.repo.path / "measures" / "config.json").read_text())
        self.assertEqual(config["deployments"], {**config["deployments"], "source": "tags", "tag_pattern": "v[0-9]*"})
        self.assertEqual(config["checks"]["source"], "github")
        workflow = (self.repo.path / ".github" / "workflows" / "measures.yml").read_text()
        self.assertIn("MEASURES_SCRIPT: .agents/skills/sloop-measures/scripts/measures.py", workflow)
        self.assertIn("7 deployments found.", output)

    def test_run_from_the_installed_copy_it_keeps_the_skill_it_stands_beside(self):
        # SPEC: AC-INST-14
        # Found in the lab: setup copies the skills and names this installer in the copy. Run from there, it
        # removed the measures skill to make room for it and then had nothing to copy.
        import shutil
        skills = self.repo.path / ".claude" / "skills"
        shutil.copytree(SOURCE, skills / "sloop-measures")
        shutil.copytree(SOURCE.parent / "sloop-measures-install", skills / "sloop-measures-install")
        result = subprocess.run(
            [sys.executable, str(skills / "sloop-measures-install" / "scripts" / "install.py"),
             "--target", str(self.repo.path)], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((skills / "sloop-measures" / "scripts" / "measures.py").exists())
        self.assertTrue((self.repo.path / "measures" / "config.json").exists())

    def test_the_loops_own_examples_are_not_read_as_the_teams_handovers(self):
        # SPEC: AC-INST-15
        for folder in (".claude/skills/sloop-ship/references", ".agents/skills/sloop-method/references"):
            (self.repo.path / folder).mkdir(parents=True)
            (self.repo.path / folder / "example.md").write_text("sloop-release: 1.2.0\n")
        self.assertEqual(i.detect(self.repo.path)["handover_glob"], "")
        (self.repo.path / "docs" / "handovers").mkdir(parents=True)
        (self.repo.path / "docs" / "handovers" / "1.md").write_text("sloop-release: 1.2.0\n")
        self.assertEqual(i.detect(self.repo.path)["handover_glob"], "docs/handovers/*.md")

    def test_the_checks_a_release_must_pass_are_named(self):
        # SPEC: AC-INST-16
        # Found in the lab: an advisory scan that always failed held every release back, because every
        # check on the commit counted.
        code, output = cli("--target", str(self.repo.path), "--source", str(SOURCE), "--plan")
        self.assertIn("counting every check on the released commit", output)
        code, output = cli("--target", str(self.repo.path), "--source", str(SOURCE),
                           "--check-name", "test", "--check-name", "specs")
        self.assertEqual(code, 0, output)
        self.assertIn("Check results: github, counting test, specs", output)
        config = json.loads((self.repo.path / "measures" / "config.json").read_text())
        self.assertEqual(config["checks"]["names"], ["test", "specs"])
        workflow = (self.repo.path / ".github" / "workflows" / "measures.yml").read_text()
        self.assertIn("\n  sloop-measures:\n", workflow)

    def test_the_job_it_writes_is_hardened(self):
        # SPEC: AC-INST-17
        # Found in the lab: a repository that tests its own workflows failed on the job as it was first written.
        code, output = cli("--target", str(self.repo.path), "--source", str(SOURCE))
        self.assertEqual(code, 0, output)
        workflow = (self.repo.path / ".github" / "workflows" / "measures.yml").read_text()
        live = "\n".join(line for line in workflow.splitlines() if not line.lstrip().startswith("#"))
        self.assertIn("\npermissions:\n  contents: read\n", live)  # it starts read-only
        self.assertIn("    permissions:\n      contents: write", live)  # and only the job may write
        uses = re.findall(r"- uses: (\S+)", live)
        self.assertEqual(len(uses), 4)
        for action in uses:
            self.assertRegex(action, r"^[\w.-]+/[\w.-]+@[0-9a-f]{40}$")
        self.assertIn("persist-credentials: false", live)
        for script in re.findall(r"^\s+run: (.*)$", live, re.M):
            self.assertNotIn("${{", script)
        self.assertNotIn("pull_request_target", live)

    def test_no_stored_secret_is_within_reach_of_a_branch(self):
        # SPEC: AC-INST-19
        # A third party's scan found it: the job ran on any branch push with the Jira token in its environment.
        run(self.repo.path, "git", "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        code, output = cli("--target", str(self.repo.path), "--source", str(SOURCE), "--work-items", "jira", "--jira-project", "PAY")
        self.assertEqual(code, 0, output)
        workflow = (self.repo.path / ".github" / "workflows" / "measures.yml").read_text()
        live = "\n".join(line for line in workflow.splitlines() if not line.lstrip().startswith("#"))
        jobs = dict(re.findall(r"^  ([\w-]+):\n((?:    .*\n|\n)+)", live.split("\njobs:\n")[1] + "\n", re.M))
        self.assertEqual(set(jobs), {"sloop-measures", "sloop-measures-branch"})
        trusted, branch = jobs["sloop-measures"], jobs["sloop-measures-branch"]
        self.assertIn("    if: github.ref == 'refs/heads/trunk'\n", trusted)
        self.assertIn("    environment:\n      name: sloop-measures\n", trusted)
        self.assertIn("secrets.JIRA_API_TOKEN", trusted)
        self.assertIn("    if: github.ref != 'refs/heads/trunk'\n", branch)
        self.assertNotIn("secrets.", branch)
        self.assertNotIn("environment:", branch)
        self.assertIn("collect --no-secrets", branch)
        self.assertNotIn("secrets.", live.split("\njobs:\n")[0])  # nothing is handed to the whole workflow
        self.assertNotIn("secrets.GITHUB_TOKEN", live)
        self.assertIn("environments/sloop-measures/deployment-branch-policies -f name=trunk", output)
        self.assertIn("never as repository or organisation secrets", output)

    def test_the_security_guidance_ends_the_plan_and_the_report_and_an_old_job_is_warned_of(self):
        # SPEC: AC-INST-20
        base = ("--target", str(self.repo.path), "--source", str(SOURCE))
        code, plan = cli(*base, "--plan")
        self.assertEqual(code, 0, plan)
        code, report = cli(*base)
        self.assertEqual(code, 0, report)
        for output in (plan, report):
            said = output[output.index("Security, to explain to the person"):]
            self.assertIn("is handed a stored secret, from the environment sloop-measures", said)
            self.assertIn("required review", said)
            self.assertIn("pinned to commits", said)
            self.assertIn("setup.md#no-stored-secret-within-reach-of-a-branch", said)
            self.assertIn("https://github.com/dromologue-ai/sloop/blob/main/SECURITY.md", said)
            self.assertNotIn("WARNING", said)
        workflow = self.repo.path / ".github" / "workflows" / "measures.yml"
        workflow.write_text("jobs:\n  sloop-measures:\n    env:\n      JIRA_API_TOKEN: x\n", encoding="utf-8")
        for output in (cli(*base, "--plan")[1], cli(*base)[1]):
            self.assertIn("was written before S Loop 3.4.0 and hands its secrets to a run on any", output)
            self.assertIn("--force", output[output.index("WARNING"):])
        code, output = cli(*base, "--force")
        self.assertNotIn("WARNING", output)
        self.assertIn("sloop-measures-branch", workflow.read_text())

    def test_the_job_follows_a_workflow_that_publishes_with_its_own_token(self):
        # SPEC: AC-INST-18
        code, output = cli("--target", str(self.repo.path), "--source", str(SOURCE), "--plan")
        self.assertIn("name it with --release-workflow", output)
        code, output = cli("--target", str(self.repo.path), "--source", str(SOURCE),
                           "--release-workflow", "release", "--release-workflow", "ship it")
        self.assertEqual(code, 0, output)
        self.assertIn("and after each run of release, ship it", output)
        workflow = (self.repo.path / ".github" / "workflows" / "measures.yml").read_text()
        self.assertIn('\n  workflow_run:\n    workflows: ["release", "ship it"]\n    types: [completed]\n', workflow)

    def test_reads_the_repository_before_asking(self):
        # SPEC: AC-INST-02
        found = i.detect(self.repo.path)
        self.assertEqual((found["deployments"], found["tag_pattern"], found["github"]), ("tags", "v[0-9]*", True))
        self.assertEqual(found["work_item_projects"], ["SHOP"])
        with tempfile.TemporaryDirectory() as other:
            bare = Repo(Path(other), github=False)
            (bare.path / "docs" / "releases").mkdir(parents=True)
            (bare.path / "docs" / "releases" / "2026-12-01.md").write_text(
                '<!-- sloop-release: {"release": "1", "at": "2026-12-01T10:00:00Z"} -->\n', encoding="utf-8")
            (bare.path / "CLAUDE.md").write_text("notes\n", encoding="utf-8")
            found = i.detect(bare.path)
        self.assertEqual((found["deployments"], found["handover_glob"]), ("handovers", "docs/releases/*.md"))
        self.assertEqual(found["skills_dir"], ".claude/skills")
        self.assertFalse(found["github"])

    def test_a_second_run_keeps_the_teams_choices(self):
        # SPEC: AC-INST-03
        cli("--target", str(self.repo.path), "--source", str(SOURCE))
        config = self.repo.path / "measures" / "config.json"
        config.write_text(config.read_text().replace('"v[0-9]*"', '"release/*"'), encoding="utf-8")
        workflow = self.repo.path / ".github" / "workflows" / "measures.yml"
        workflow.write_text(workflow.read_text() + "# edited\n", encoding="utf-8")
        code, output = cli("--target", str(self.repo.path), "--source", str(SOURCE))
        self.assertEqual(code, 0, output)
        self.assertIn('"release/*"', config.read_text())
        self.assertTrue(workflow.read_text().endswith("# edited\n"))
        self.assertIn("left as it is", output)

    def test_plan_changes_nothing(self):
        # SPEC: AC-INST-04
        before = run(self.repo.path, "git", "status", "--porcelain")
        code, output = cli("--target", str(self.repo.path), "--source", str(SOURCE), "--plan")
        self.assertEqual(code, 0, output)
        self.assertIn("Plan, nothing changed", output)
        self.assertEqual(run(self.repo.path, "git", "status", "--porcelain"), before)
        self.assertFalse((self.repo.path / "measures").exists())

    def test_works_without_the_rest_of_the_loop(self):
        # SPEC: AC-INST-05
        with tempfile.TemporaryDirectory() as lone:
            alone = Path(lone) / "sloop-measures"
            i.copy_skill(SOURCE, alone)  # the measures skill with no S Loop skill beside it
            code, output = cli("--target", str(self.repo.path), "--source", str(alone))
        self.assertEqual(code, 0, output)
        self.assertIn("obligations discharged: cannot be read yet, no source", output)
        self.assertIn("change failure rate: 0.0", output)

    def test_refuses_outside_a_repository(self):
        # SPEC: AC-INST-06
        with tempfile.TemporaryDirectory() as empty:
            code, output = cli("--target", empty, "--source", str(SOURCE))
        self.assertEqual(code, 1)
        self.assertIn("is not a git repository", output)


class TeamsLedger(unittest.TestCase):
    def test_pull_requests_are_recorded_by_team_on_github_and_not_elsewhere(self):
        # SPEC: AC-INST-13
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            repo.commit("Add step 1", "2026-12-01T08:00:00Z")
            repo.tag("v1.0.0", "2026-12-01T12:00:00Z")
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none", "--plan")
            self.assertIn("Pull requests: each merged one recorded by team (a team:<name> label; say which teams", output)
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none",
                               "--team", "Payments", "--team", "search", "--team-marker", "codeowners",
                               "--ledger-authors")
            self.assertEqual(code, 0, output)
            ledger = json.loads((repo.path / "measures" / "config.json").read_text(encoding="utf-8"))["ledger"]
            self.assertEqual(ledger["source"], "github")
            self.assertEqual(ledger["team"], {"marked_by": "codeowners", "label_prefix": "team:",
                                              "names": ["payments", "search"]})
            self.assertTrue(ledger["authors"])
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp), github=False)
            repo.commit("Add step 1", "2026-12-01T08:00:00Z")
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none")
            self.assertEqual(code, 0, output)
            self.assertIn("Pull requests: not recorded by team", output)
            config = json.loads((repo.path / "measures" / "config.json").read_text(encoding="utf-8"))
            self.assertEqual(config["ledger"]["source"], "none")
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none",
                               "--ledger", "github", "--force")
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()


class StopPoints(unittest.TestCase):
    def test_each_stop_point_is_set_up_from_its_own_signal(self):
        # SPEC: AC-INST-07
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            for day in range(1, 4):
                repo.commit(f"SHOP-{day} change", f"2026-12-{day:02d}T08:00:00Z")
                repo.tag(f"v1.{day}.0", f"2026-12-{day:02d}T10:00:00Z")
                repo.tag(f"deploy-{day}", f"2026-12-{day:02d}T12:00:00Z")
            repo.tag("ga-1", "2026-12-04T12:00:00Z")
            found = i.detect(repo.path)
            self.assertEqual(set(found["tag_families"]), {"v*", "deploy-*", "ga-*"})
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none",
                               "--tag-pattern", "deploy-*", "--version-source", "tags",
                               "--version-tag-pattern", "v*", "--customer-source", "recorded")
            self.assertEqual(code, 0, output)
            config = json.loads((repo.path / "measures" / "config.json").read_text(encoding="utf-8"))
            self.assertEqual(config["deployments"]["tag_pattern"], "deploy-*")
            self.assertEqual(config["stages"]["version"], {"source": "tags", "tag_pattern": "v*", "handover_glob": ""})
            self.assertEqual(config["stages"]["customer"]["source"], "recorded")
            self.assertIn("When a release reaches customers: recorded by the pipeline", output)
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--plan",
                               "--version-source", "tags")
            self.assertEqual(code, 1)
            self.assertIn("--version-tag-pattern", output)


class WorkTracker(unittest.TestCase):
    def test_the_work_tracker_is_chosen_apart_from_the_code_host(self):
        # SPEC: AC-INST-08
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            for day in range(1, 5):
                repo.commit(f"Add step {day} (#{10 + day})", f"2026-12-{day:02d}T08:00:00Z")
                repo.tag(f"v1.{day}.0", f"2026-12-{day:02d}T12:00:00Z")
            self.assertEqual(i.detect(repo.path)["github_issue_references"], 4)
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--plan")
            self.assertIn("--work-items github", output)
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none",
                               "--work-items", "github")
            self.assertEqual(code, 0, output)
            config = json.loads((repo.path / "measures" / "config.json").read_text(encoding="utf-8"))
            self.assertEqual((config["work_items"]["source"], config["checks"]["source"]), ("github", "github"))
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none", "--force",
                               "--work-items", "jira", "--jira-project", "SHOP")
            self.assertEqual(code, 0, output)
            config = json.loads((repo.path / "measures" / "config.json").read_text(encoding="utf-8"))
            self.assertEqual((config["work_items"]["source"], config["checks"]["source"]), ("jira", "github"))
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--plan", "--work-items", "jira")
            self.assertEqual(code, 1)


class EveryMeasureReadable(unittest.TestCase):
    def test_pull_requests_releases_and_obligation_checks(self):
        # SPEC: AC-INST-09
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            for day in range(1, 4):
                repo.commit(f"Add step {day}", f"2026-12-{day:02d}T08:00:00Z")
                repo.tag(f"v1.{day}.0", f"2026-12-{day:02d}T12:00:00Z")
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none",
                               "--customer-source", "releases", "--customer-tag-pattern", "v*",
                               "--obligation-check", "policy", "--obligation-check", "licences",
                               "--sprint-start", "2026-01-05")
            self.assertEqual(code, 0, output)
            config = json.loads((repo.path / "measures" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(config["work_items"]["source"], "pull_requests")
        self.assertEqual(config["stages"]["customer"]["source"], "releases")
        self.assertEqual(config["obligations"], {"source": "checks", "names": ["policy", "licences"]})
        self.assertEqual(config["sprints"], {"start": "2026-01-05", "length_days": 14})
        self.assertIn("Sprints: 2 weeks each, one starting 2026-01-05", output)
        self.assertIn("each pull request is the work item", output)


class SprintCadence(unittest.TestCase):
    def test_the_plan_asks_for_the_sprints_and_the_install_writes_them(self):
        # SPEC: AC-INST-10
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            repo.commit("Add step 1", "2026-12-01T08:00:00Z")
            repo.tag("v1.0.0", "2026-12-01T12:00:00Z")
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none", "--plan")
            self.assertEqual(code, 0, output)
            self.assertIn("Ask the team the first day of one of its sprints and how many weeks a sprint lasts", output)
            for bad in (["--sprint-start", "5 January"], ["--sprint-start", "2026-01-05", "--sprint-weeks", "3", "--sprint-days", "21"]):
                code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none", *bad)
                self.assertNotEqual(code, 0, output)
                self.assertFalse((repo.path / "measures" / "config.json").exists())
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none",
                               "--sprint-start", "2026-01-07", "--sprint-weeks", "3")
            self.assertEqual(code, 0, output)
            config = json.loads((repo.path / "measures" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(config["sprints"], {"start": "2026-01-07", "length_days": 21})
        self.assertIn("Sprints: 3 weeks each, one starting 2026-01-07", output)


class ChangeRecords(unittest.TestCase):
    def test_the_plan_asks_where_change_records_are_and_the_answer_is_kept(self):
        # SPEC: AC-INST-21
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            repo.commit("Add step 1", "2026-12-01T08:00:00Z")
            base = ("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none")
            code, output = cli(*base, "--plan")
            self.assertEqual(code, 0, output)
            self.assertIn("Ask where each change's record is kept", output)
            code, output = cli(*base, "--run-records", "changes/*.md")
            self.assertNotEqual(code, 0, output)
            self.assertFalse((repo.path / "measures" / "config.json").exists())
            code, output = cli(*base, "--run-records", "changes/{change}-*.md")
            self.assertEqual(code, 0, output)
            config = json.loads((repo.path / "measures" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(config["runs"]["records"], "changes/{change}-*.md")


class TicketLinks(unittest.TestCase):
    def test_the_ticket_address_is_asked_only_where_it_cannot_be_derived(self):
        # SPEC: AC-INST-11
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            repo.commit("SHOP-1 start", "2026-12-01T08:00:00Z")
            repo.tag("v1.0.0", "2026-12-01T12:00:00Z")
            base = ("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none")
            code, output = cli(*base, "--plan", "--work-items", "jira", "--jira-project", "SHOP")
            self.assertEqual(code, 0, output)
            self.assertIn("Where does a person open a ticket?", output)
            for tracker, path in (("github", "issues"), ("pull_requests", "pull")):
                code, output = cli(*base, "--plan", "--work-items", tracker)
                self.assertNotIn("Where does a person open a ticket?", output)
                self.assertIn(f"https://github.com/example/shop/{path}/{{number}}", output)
            code, output = cli(*base, "--plan", "--work-items", "none")
            self.assertNotIn("Ticket links", output)
            code, output = cli(*base, "--plan", "--work-items", "jira", "--jira-project", "SHOP",
                               "--browse-url", "https://shop.example/browse/")
            self.assertEqual(code, 1)
            self.assertIn("work_items.browse_url", output)
            url = "https://shop.atlassian.net/browse/{key}"
            code, output = cli(*base, "--work-items", "jira", "--jira-project", "SHOP", "--browse-url", url)
            self.assertEqual(code, 0, output)
            config = json.loads((repo.path / "measures" / "config.json").read_text(encoding="utf-8"))
            self.assertEqual(config["work_items"]["browse_url"], url)


class StoreBranch(unittest.TestCase):
    def test_the_store_goes_on_a_branch_of_its_own_unless_the_team_says_otherwise(self):
        # SPEC: AC-INST-12
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            repo.commit("Add step 1", "2026-12-01T08:00:00Z")
            repo.tag("v1.0.0", "2026-12-01T12:00:00Z")
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none", "--plan")
            self.assertEqual(code, 0, output)
            self.assertIn("Measures store: a branch of its own, measures", output)
            self.assertIn("--store-on-default-branch", output)
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none")
            self.assertEqual(code, 0, output)
            config = json.loads((repo.path / "measures" / "config.json").read_text(encoding="utf-8"))
            self.assertEqual(config["store"]["branch"], "measures")
            self.assertIn("on the measures branch", output)
            code, output = cli("--target", str(repo.path), "--source", str(SOURCE), "--ci", "none",
                               "--store-on-default-branch", "--force")
            self.assertEqual(code, 0, output)
            config = json.loads((repo.path / "measures" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(config["store"]["branch"], "")
        self.assertIn("on the default branch", output)
