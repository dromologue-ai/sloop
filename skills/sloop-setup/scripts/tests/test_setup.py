# SPDX-License-Identifier: MIT
# Copyright 2026 dromologue.ai
"""Tests for setup.py. Each test carries the acceptance criterion it binds,
from ../../SKILL.md, as a `SPEC:` marker.

Run from the repository root:
    python3 -m unittest discover -s skills/sloop-setup/scripts/tests
"""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import setup as s  # noqa: E402

SLOOP = HERE.parents[3]


def run(cwd: Path, *args: str) -> None:
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


def repository(claude: bool = False) -> Path:
    path = Path(tempfile.mkdtemp()) / "shop"
    path.mkdir()
    run(path, "git", "init", "--quiet", "--initial-branch=main")
    run(path, "git", "remote", "add", "origin", "https://github.com/example/shop.git")
    (path / ".github" / "workflows").mkdir(parents=True)
    (path / ".github" / "workflows" / "ci.yml").write_text("on: push\n")
    if claude:
        (path / ".claude").mkdir()
        (path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"allow": ["Bash(ls)"]}}))
    return path


def superpowers() -> Path:
    """A made-up superpowers repository with two releases."""
    path = Path(tempfile.mkdtemp()) / "superpowers"
    path.mkdir()
    run(path, "git", "init", "--quiet", "--initial-branch=main")
    run(path, "git", "config", "user.email", "t@example.com")
    run(path, "git", "config", "user.name", "t")
    (path / "LICENSE").write_text("MIT License\n")
    for tag in ("v1.9.0", "v1.10.0"):
        skill = path / "skills" / "test-driven-development"
        skill.mkdir(parents=True, exist_ok=True)
        (skill / "SKILL.md").write_text(f"---\nname: test-driven-development\n---\n{tag}\n")
        run(path, "git", "add", "-A")
        run(path, "git", "commit", "--quiet", "-m", tag)
        run(path, "git", "tag", "-a", tag, "-m", tag)
    return path


def setup(*args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = s.main(list(args))
    return code, out.getvalue(), err.getvalue()


class SetupTest(unittest.TestCase):
    def setUp(self):
        self.upstream = str(superpowers())

    def install(self, repo: Path, *extra: str) -> tuple[int, str, str]:
        return setup("--target", str(repo), "--source", str(SLOOP), "--confirmer", "Priya Shah",
                     "--superpowers-repository", self.upstream, *extra)

    # SPEC: AC-SETUP-01
    def test_plan_reads_the_repository_and_changes_nothing(self):
        repo = repository()
        before = sorted(p.as_posix() for p in repo.rglob("*") if ".git/" not in p.as_posix())
        code, out, _ = setup("--target", str(repo), "--plan")
        self.assertEqual(code, 0)
        self.assertIn('"host": "github"', out)
        self.assertIn("github-actions", out)
        self.assertIn("Nothing was changed.", out)
        self.assertEqual(before, sorted(p.as_posix() for p in repo.rglob("*") if ".git/" not in p.as_posix()))

    # SPEC: AC-SETUP-02
    def test_plan_lists_every_question_with_a_page_to_read_first(self):
        _, out, _ = setup("--target", str(repository()), "--plan")
        for number in range(1, len(s.QUESTIONS) + 1):
            self.assertIn(f"\n{number}. ", out)
        self.assertEqual(out.count("Read first: ["), len(s.QUESTIONS))
        for _, _, reading in s.QUESTIONS:
            for _, url in reading:
                self.assertTrue(url.startswith("https://"), url)

    # SPEC: AC-SETUP-02
    def test_every_s_loop_page_a_question_links_to_exists(self):
        for _, _, reading in s.QUESTIONS:
            for _, url in reading:
                if url.startswith(s.DOCS):
                    self.assertTrue((SLOOP / url[len(s.DOCS):].split("#")[0]).exists(), url)

    # SPEC: AC-SETUP-13
    def test_the_security_guidance_is_given_in_full_with_the_plan_and_the_report(self):
        import re
        repo = repository()
        _, plan, _ = setup("--target", str(repo), "--plan")
        code, report, err = self.install(repo, "--security-owner", "Asha Rao")
        self.assertEqual(code, 0, err)
        for out in (plan, report):
            said = out[out.index("Security, to explain to the person"):]
            for number in range(1, 9):
                self.assertIn(f"\n  {number}. ", said)
            for words in ("environment sloop-measures", "never as a repository or organisation secret",
                          "Replace any tracker token", "installer with --force", "require a review",
                          "service account", "pull_request_target", "pinned to a commit",
                          "commits and pushes nothing", "privately"):
                self.assertIn(words, said)
            links = re.findall(r"\]\((\S+?)\)", said)
            self.assertGreaterEqual(len(links), 7)
            for url in links:
                self.assertTrue(url.startswith("https://"), url)
                if url.startswith(s.DOCS):
                    page = SLOOP / url[len(s.DOCS):].split("#")[0]
                    self.assertTrue(page.exists(), url)
                    if "#" in url:  # the heading the link lands on is there
                        headings = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-")
                                    for h in re.findall(r"^#+ (.+)$", page.read_text(), re.M)}
                        self.assertIn(url.split("#")[1], headings, url)
            self.assertNotIn("WARNING", said)
        self.assertIn("owner: Asha Rao", report)
        self.assertEqual(json.loads((repo / "sloop.json").read_text())["security"]["owner"], "Asha Rao")
        job = repo / ".github" / "workflows" / "measures.yml"
        job.parent.mkdir(parents=True, exist_ok=True)
        job.write_text("jobs:\n  sloop-measures:\n    env:\n      JIRA_API_TOKEN: x\n")
        _, plan, _ = setup("--target", str(repo), "--plan")
        self.assertIn("WARNING: .github/workflows/measures.yml here was written before S Loop 3.4.0", plan)

    # SPEC: AC-SETUP-03
    def test_installs_every_s_loop_skill_without_its_tests(self):
        repo = repository()
        code, out, err = self.install(repo)
        self.assertEqual(code, 0, err)
        installed = sorted(p.name for p in (repo / ".agents" / "skills").glob("sloop-*"))
        self.assertEqual(installed, sorted(p.name for p in (SLOOP / "skills").glob("sloop-*")))
        self.assertFalse((repo / ".agents" / "skills" / "sloop-measures" / "scripts" / "tests").exists())

    # SPEC: AC-SETUP-04
    def test_copies_the_latest_superpowers_release_for_an_agent_other_than_claude_code(self):
        repo = repository()
        self.install(repo)
        skill = repo / ".agents" / "skills" / "test-driven-development"
        self.assertIn("v1.10.0", (skill / "SKILL.md").read_text())
        self.assertTrue((skill / "LICENSE").exists())
        self.assertEqual(json.loads((repo / "sloop.json").read_text())["superpowers"],
                         {"mode": "copy", "version": "v1.10.0"})

    # SPEC: AC-SETUP-05
    def test_enables_the_plugin_for_claude_code_and_keeps_the_other_settings(self):
        repo = repository(claude=True)
        self.install(repo)
        settings = json.loads((repo / ".claude" / "settings.json").read_text())
        self.assertTrue(settings["enabledPlugins"]["superpowers@superpowers-marketplace"])
        self.assertEqual(settings["permissions"], {"allow": ["Bash(ls)"]})
        self.assertFalse((repo / ".claude" / "skills" / "test-driven-development").exists())
        self.assertTrue((repo / ".claude" / "skills" / "sloop-method" / "SKILL.md").exists())

    # SPEC: AC-SETUP-06
    def test_writes_the_answers_and_keeps_them_on_a_second_run(self):
        repo = repository()
        self.install(repo, "--tier", "guided", "--style", "B", "--team", "payments", "--team", "search",
                     "--tracker", "jira", "--browse-url", "https://example.atlassian.net/browse/{key}")
        answers = json.loads((repo / "sloop.json").read_text())
        self.assertEqual(answers["ceremony"]["tier"], "guided")
        self.assertEqual(answers["ceremony"]["confirmer"], "Priya Shah")
        self.assertEqual(answers["teams"]["names"], ["payments", "search"])
        self.assertEqual(answers["host"], {"kind": "github", "default_branch": "main"})
        _, out, _ = self.install(repo, "--tier", "lean")
        self.assertIn("Kept the team's answers", out)
        self.assertEqual(json.loads((repo / "sloop.json").read_text())["ceremony"]["tier"], "guided")
        self.install(repo, "--tier", "lean", "--force")
        self.assertEqual(json.loads((repo / "sloop.json").read_text())["ceremony"]["tier"], "lean")

    # SPEC: AC-SETUP-07
    def test_refuses_without_a_confirmer_or_outside_a_repository(self):
        repo = repository()
        code, _, err = setup("--target", str(repo), "--source", str(SLOOP))
        self.assertEqual(code, 1)
        self.assertIn("--confirmer", err)
        self.assertFalse((repo / "sloop.json").exists())
        code, _, err = setup("--target", tempfile.mkdtemp(), "--confirmer", "P")
        self.assertEqual(code, 1)
        self.assertIn("not a git repository", err)
        code, _, err = self.install(repo, "--tier", "heroic")
        self.assertEqual(code, 1)

    # SPEC: AC-SETUP-08
    def test_names_the_measures_installer_next_and_installs_the_ontology_skills_when_asked(self):
        repo = repository()
        _, out, _ = self.install(repo, "--ontology-skills", "--obligation-check", "policy")
        self.assertIn(".agents/skills/sloop-measures-install/scripts/install.py --plan --skills-dir .agents/skills "
                      "--ci github --obligation-check policy", out)
        self.assertTrue((repo / ".agents" / "skills" / "create-an-ontology" / "SKILL.md").exists())
        _, out, _ = self.install(repo, "--no-measures", "--force")
        self.assertNotIn("install.py", out)

    # SPEC: AC-SETUP-11
    def test_the_installer_command_carries_every_answer_already_given(self):
        # Found in the lab: the command named only the teams, so the tracker, the checks and the marker
        # were asked for twice or lost between the two skills.
        repo = repository()
        _, out, _ = self.install(repo, "--tracker", "github", "--required-check", "test", "--required-check",
                                 "lint and types", "--team", "viewer")
        self.assertIn("install.py --plan --skills-dir .agents/skills --work-items github --check-name 'test' "
                      "--check-name 'lint and types' --ci github --team viewer --team-marker label", out)
        _, out, _ = self.install(repo, "--host", "gitlab", "--force")
        self.assertIn("--ledger none", out)
        self.assertNotIn("--work-items", out)  # no tracker named: the installer's own default stands

    # SPEC: AC-SETUP-12
    def test_a_team_with_two_agents_gets_the_skills_where_each_reads_them(self):
        # Found in the lab: Claude Code and Codex were both named, and only .claude/skills was filled.
        repo = repository(claude=True)
        _, out, _ = self.install(repo, "--runtime", "claude-code", "--runtime", "codex")
        for folder in (".claude", ".agents"):
            self.assertTrue((repo / folder / "skills" / "sloop-method" / "SKILL.md").exists(), folder)
            self.assertTrue((repo / folder / "skills" / "test-driven-development" / "SKILL.md").exists(), folder)
        answers = json.loads((repo / "sloop.json").read_text())
        self.assertEqual((answers["skills_dir"], answers["skills_dirs"]),
                         (".claude/skills", [".claude/skills", ".agents/skills"]))
        _, out, _ = self.install(repo, "--skills-dir", "tools/skills", "--force")
        self.assertEqual(json.loads((repo / "sloop.json").read_text())["skills_dirs"], ["tools/skills"])

    # SPEC: AC-SETUP-10
    def test_offers_the_page_for_everyone_each_team_and_one_person(self):
        repo = repository()
        _, out, _ = self.install(repo, "--team", "payments", "--team-marker", "codeowners", "--personal-page")
        self.assertIn("--team payments --team-marker codeowners --ledger-authors", out)
        self.assertIn("measures/dashboard.html in the store, with one page for each team", out)
        self.assertIn("dashboard --author <your login> --out my-measures.html", out)
        self.assertEqual(json.loads((repo / "sloop.json").read_text())["page"], {"shared": True, "personal": True})
        _, out, _ = self.install(repo, "--no-page", "--force")
        self.assertNotIn("dashboard", out)
        self.assertEqual(json.loads((repo / "sloop.json").read_text())["page"], {"shared": False, "personal": False})

    # SPEC: AC-SETUP-09
    def test_commits_nothing(self):
        repo = repository()
        self.install(repo)
        self.assertEqual(subprocess.run(["git", "-C", str(repo), "log", "--oneline"], capture_output=True,
                                        text=True).stdout, "")


if __name__ == "__main__":
    unittest.main()
