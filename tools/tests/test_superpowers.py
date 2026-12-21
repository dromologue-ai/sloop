"""Tests for tools/superpowers.py, run against a made-up superpowers repository."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import superpowers as tool  # noqa: E402


def run(*args, cwd):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


def upstream(releases: dict[str, list[str]]) -> Path:
    """A local git repository with one tagged commit per release, holding these skills."""
    repo = Path(tempfile.mkdtemp()) / "superpowers"
    repo.mkdir()
    run("git", "init", "-q", "-b", "main", cwd=repo)
    run("git", "config", "user.email", "t@example.com", cwd=repo)
    run("git", "config", "user.name", "t", cwd=repo)
    (repo / "LICENSE").write_text("MIT License\n")
    for tag, skills in releases.items():
        if (repo / "skills").exists():
            subprocess.run(["rm", "-rf", str(repo / "skills")], check=True)
        for name in skills:
            (repo / "skills" / name).mkdir(parents=True)
            (repo / "skills" / name / "SKILL.md").write_text(f"---\nname: {name}\n---\n{tag}\n")
        run("git", "add", "-A", cwd=repo)
        run("git", "commit", "-q", "-m", tag, cwd=repo)
        run("git", "tag", "-a", tag, "-m", tag, cwd=repo)
    return repo


class SuperpowersTest(unittest.TestCase):
    def setUp(self):
        self.repo = upstream({"v1.0.0": ["test-driven-development"],
                              "v1.10.0": ["test-driven-development", "systematic-debugging"],
                              "v1.9.0": ["test-driven-development"]})
        self.root = Path(tempfile.mkdtemp())
        (self.root / "skills" / "sloop-ship").mkdir(parents=True)
        self.lock = self.root / "superpowers.lock.json"
        patches = [mock.patch.object(tool, "REPOSITORY", str(self.repo)),
                   mock.patch.object(tool, "ROOT", self.root),
                   mock.patch.object(tool, "LOCK", self.lock)]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def name_in_sloop(self, *names):
        text = " ".join(f"`superpowers:{name}`" for name in names)
        (self.root / "skills" / "sloop-ship" / "SKILL.md").write_text(text + "\n")

    def test_latest_release_is_the_highest_version_not_the_last_tag(self):
        tag, commit = tool.latest_release()
        self.assertEqual(tag, "v1.10.0")
        self.assertEqual(commit, tool.git("rev-parse", "v1.10.0^{commit}", cwd=self.repo).strip())

    def test_update_pins_the_latest_release_and_its_skills(self):
        lock = tool.update()
        self.assertEqual(lock["version"], "v1.10.0")
        self.assertEqual(lock["skills"], ["systematic-debugging", "test-driven-development"])
        self.assertEqual(json.loads(self.lock.read_text())["version"], "v1.10.0")

    def test_install_copies_the_latest_skills_with_the_licence(self):
        target = Path(tempfile.mkdtemp()) / "skills"
        tag, names = tool.install(target)
        self.assertEqual(tag, "v1.10.0")
        self.assertIn("v1.10.0", (target / "systematic-debugging" / "SKILL.md").read_text())
        self.assertTrue((target / "test-driven-development" / "LICENSE").exists())

    def test_install_replaces_an_older_copy(self):
        target = Path(tempfile.mkdtemp())
        tool.install(target, "v1.0.0")
        (target / "test-driven-development" / "stale.md").write_text("old")
        tool.install(target)
        self.assertFalse((target / "test-driven-development" / "stale.md").exists())

    def test_check_refuses_a_skill_the_pinned_release_does_not_hold(self):
        tool.update()
        self.name_in_sloop("test-driven-development", "writing-plans")
        problems = tool.check(self.root)
        self.assertEqual(len(problems), 1)
        self.assertIn("superpowers:writing-plans", problems[0])

    def test_check_passes_when_every_named_skill_is_held(self):
        tool.update()
        self.name_in_sloop("test-driven-development", "systematic-debugging")
        self.assertEqual(tool.check(self.root), [])

    def test_latest_fails_while_a_newer_release_exists(self):
        tool.update()
        lock = json.loads(self.lock.read_text())
        lock["version"] = "v1.9.0"
        self.lock.write_text(json.dumps(lock))
        self.assertEqual(tool.main(["--latest"]), 1)
        self.assertEqual(tool.main(["--if-online"]), 0)

    def test_latest_passes_on_the_newest_release(self):
        tool.update()
        self.assertEqual(tool.main(["--latest"]), 0)


if __name__ == "__main__":
    unittest.main()
