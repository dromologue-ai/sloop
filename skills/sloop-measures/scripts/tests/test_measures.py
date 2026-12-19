# SPDX-License-Identifier: MIT
# Copyright 2026 dromologue.ai
"""Tests for measures.py. Each test carries the acceptance criterion it binds,
from references/definitions.md, as a `SPEC:` marker.

Run from the repository root:
    python3 -m unittest discover -s skills/sloop-measures/scripts/tests
"""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import measures as m  # noqa: E402

AS_OF = datetime(2026, 12, 16, tzinfo=timezone.utc)


def run(cwd: Path, *args: str, when: str = "2026-11-01T10:00:00Z") -> str:
    env = dict(os.environ)
    env.update(
        GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.com",
        GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.com",
        GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when,
    )
    return subprocess.run(args, cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout


class Repo:
    """A throwaway git repository with dated commits and tags."""

    def __init__(self, path: Path):
        self.path = path
        run(path, "git", "init", "--quiet", "--initial-branch=main")
        run(path, "git", "config", "user.email", "test@example.com")
        run(path, "git", "config", "user.name", "Test")

    def commit(self, message: str, when: str) -> str:
        name = f"f{len(list(self.path.glob('f*')))}"
        (self.path / name).write_text(message, encoding="utf-8")
        run(self.path, "git", "add", name, when=when)
        run(self.path, "git", "commit", "--quiet", "-m", message, when=when)
        return run(self.path, "git", "rev-parse", "HEAD").strip()

    def tag(self, name: str, when: str) -> None:
        run(self.path, "git", "tag", "-a", name, "-m", name, when=when)

    def config(self, **extra) -> None:
        config = m.merge(m.DEFAULT_CONFIG, extra)
        (self.path / "measures").mkdir(exist_ok=True)
        (self.path / "measures" / "config.json").write_text(json.dumps(config), encoding="utf-8")


def deploy(ref: str, at: str, links=()) -> dict:
    return {"id": f"deploy:{ref}", "type": "deployment.succeeded", "at": at,
            "source": "tags", "ref": ref, "links": list(links)}


def started(key: str, at: str) -> dict:
    return {"id": f"jira:{key}:started", "type": "work_item.started", "at": at,
            "source": "jira", "ref": key, "links": []}


def failure(kind: str, ref: str, at: str, deployment: str) -> dict:
    return {"id": f"failure:{kind}:{ref}", "type": "failure.attributed", "at": at,
            "source": "derived", "ref": ref, "kind": kind, "links": [deployment]}


def as_map(events) -> dict:
    return {e["id"]: e for e in events}


def reading(readings, measure, period):
    return next(r for r in readings if r["measure"] == measure and r["period"] == period)


JIRA_CONFIG = m.merge(m.DEFAULT_CONFIG, {"work_items": {"source": "jira", "project_keys": ["PAY"]}})
OK_SOURCES = [{"id": "deployments", "status": "ok"}, {"id": "work_items", "status": "ok"}]


class CycleTime(unittest.TestCase):
    def test_median_and_p85_from_start_to_carrying_deployment(self):
        # SPEC: AC-CT-01
        events = [deploy("v1", "2026-12-10T00:00:00Z", [f"PAY-{i}" for i in range(1, 6)])]
        for i, day in enumerate([9, 8, 6, 5, 0], start=1):  # 1, 2, 4, 5 and 10 days
            events.append(started(f"PAY-{i}", f"2026-12-{day:02d}T00:00:00Z" if day else "2026-11-30T00:00:00Z"))
        readings, _ = m.compute(as_map(events), JIRA_CONFIG, OK_SOURCES, AS_OF)
        r = reading(readings, "cycle-time", "rolling-30d")
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["n"], 5)
        self.assertEqual(r["aggregates"]["median"], 4.0)
        self.assertEqual(r["aggregates"]["p85"], 7.0)  # 5 + (10 - 5) * 0.4
        self.assertEqual(r["value"], 4.0)
        self.assertEqual(r["definition_version"], "1.0.0")

    def test_clock_stops_at_first_deployment_after_start(self):
        # SPEC: AC-CT-03
        events = [
            deploy("v1", "2026-12-01T00:00:00Z", ["PAY-1"]),
            deploy("v2", "2026-12-05T00:00:00Z", ["PAY-1"]),
            started("PAY-1", "2026-12-02T00:00:00Z"),
        ]
        config = m.merge(JIRA_CONFIG, {})
        readings, _ = m.compute(as_map(events), config, OK_SOURCES, AS_OF)
        r = reading(readings, "cycle-time", "rolling-30d")
        self.assertEqual(r["n"], 1)

        # With the minimum lowered, the one value shows: three days, to v2.
        m.DEFINITIONS[0]["quality"]["min_evidence"] = 1
        try:
            readings, _ = m.compute(as_map(events), config, OK_SOURCES, AS_OF)
        finally:
            m.DEFINITIONS[0]["quality"]["min_evidence"] = 5
        self.assertEqual(reading(readings, "cycle-time", "rolling-30d")["value"], 3.0)

    def test_too_little_evidence_reports_no_number(self):
        # SPEC: AC-CT-04
        events = [deploy("v1", "2026-12-10T00:00:00Z", ["PAY-1"]), started("PAY-1", "2026-12-09T00:00:00Z")]
        readings, _ = m.compute(as_map(events), JIRA_CONFIG, OK_SOURCES, AS_OF)
        r = reading(readings, "cycle-time", "rolling-30d")
        self.assertEqual(r["status"], "insufficient_evidence")
        self.assertIsNone(r["value"])
        self.assertEqual(r["aggregates"], {"median": None, "p85": None})
        self.assertEqual(r["n"], 1)

    def test_no_work_item_source_means_no_reading(self):
        # SPEC: AC-CT-05
        events = [deploy("v1", "2026-12-10T00:00:00Z")]
        readings, quality = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        self.assertEqual(reading(readings, "cycle-time", "rolling-30d")["status"], "no_source")
        self.assertIsNone(quality["work_items_without_start"])


class JiraAdapterClock(unittest.TestCase):
    def fake(self, histories, current="done"):
        statuses = [
            {"id": "1", "statusCategory": {"key": "new"}},
            {"id": "3", "statusCategory": {"key": "indeterminate"}},
            {"id": "10", "statusCategory": {"key": "done"}},
        ]
        page = {"issues": [{
            "key": "PAY-7",
            "fields": {"status": {"statusCategory": {"key": current}}, "summary": "Client name here"},
            "changelog": {"total": len(histories), "histories": histories},
        }], "isLast": True}
        calls = []

        def http(method, path, body):
            calls.append(path)
            return statuses if path == "/rest/api/3/status" else page
        return http, calls

    def test_reopened_item_keeps_its_first_start(self):
        # SPEC: AC-CT-02
        def move(at, to):
            return {"created": at, "items": [{"field": "status", "to": to}]}
        http, calls = self.fake([
            move("2026-12-01T09:00:00.000+0000", "3"),
            move("2026-12-03T09:00:00.000+0000", "10"),
            move("2026-12-04T09:00:00.000+0000", "1"),
            move("2026-12-05T09:00:00.000+0000", "3"),
            move("2026-12-06T09:00:00.000+0000", "10"),
        ])
        events = m.JiraAdapter(http, JIRA_CONFIG).work_item_events(None)
        found = {e["type"]: e for e in events}
        self.assertEqual(found["work_item.started"]["at"], "2026-12-01T09:00:00Z")
        self.assertEqual(found["work_item.done"]["at"], "2026-12-06T09:00:00Z")
        self.assertIn("/rest/api/3/search/jql?", calls[-1])
        self.assertIn("issuetype+not+in", calls[-1])
        # Keys and timestamps only: the summary never reaches an event.
        self.assertNotIn("Client name here", json.dumps(events))


GITHUB_CONFIG = m.merge(m.DEFAULT_CONFIG, {"work_items": {"source": "github", "repository": "example/shop"}})


class GitHubIssuesClock(unittest.TestCase):
    """Stories kept in GitHub Issues, whatever hosts the code."""

    def fake(self, issues, timelines):
        calls = []

        def http(method, path, body):
            calls.append(path)
            if "/timeline" in path:
                number = int(path.split("/issues/")[1].split("/")[0])
                return timelines.get(number, []) if "page=1" in path else []
            return issues if "page=1" in path else []
        return http, calls

    def test_started_is_the_earliest_signal_and_done_the_last_completed_close(self):
        # SPEC: AC-GH-01
        issue = {"number": 12, "state": "closed", "state_reason": "completed", "labels": [],
                 "title": "Client name here", "body": "Private notes"}
        dropped = {"number": 13, "state": "closed", "state_reason": "not_planned", "labels": []}
        timelines = {
            12: [
                {"event": "labeled", "label": {"name": "In progress"}, "created_at": "2026-12-03T09:00:00Z"},
                {"event": "cross-referenced", "created_at": "2026-12-02T09:00:00Z",
                 "source": {"issue": {"number": 40, "pull_request": {},
                                      "repository": {"full_name": "example/shop"}}}},
                {"event": "closed", "state_reason": "completed", "created_at": "2026-12-05T09:00:00Z"},
                {"event": "reopened", "created_at": "2026-12-06T09:00:00Z"},
                {"event": "closed", "state_reason": "completed", "created_at": "2026-12-07T09:00:00Z"},
            ],
            13: [
                {"event": "labeled", "label": {"name": "in progress"}, "created_at": "2026-12-03T09:00:00Z"},
                {"event": "closed", "state_reason": "not_planned", "created_at": "2026-12-04T09:00:00Z"},
            ],
        }
        http, calls = self.fake([issue, dropped, {"number": 40, "pull_request": {}, "labels": []}], timelines)
        branches = {"GH-12": m.parse_time("2026-12-01T15:00:00Z")}
        adapter = m.GitHubIssuesAdapter(http, GITHUB_CONFIG, "example/shop", branches)
        found = {(e["ref"], e["type"]): e for e in adapter.work_item_events(None)}
        started = found[("GH-12", "work_item.started")]
        self.assertEqual((started["at"], started["links"]), ("2026-12-01T15:00:00Z", ["GH-40"]))
        self.assertEqual(found[("GH-12", "work_item.done")]["at"], "2026-12-07T09:00:00Z")
        self.assertNotIn(("GH-13", "work_item.done"), found)
        self.assertFalse(any(ref == "GH-40" for ref, _ in found))  # a pull request is not a work item
        self.assertNotIn("Client name here", json.dumps(list(found.values())))
        self.assertNotIn("Private notes", json.dumps(list(found.values())))
        self.assertTrue(all(c.startswith("/repos/example/shop/issues") for c in calls))

    def test_squash_merge_with_a_pull_request_number_carries_the_issue(self):
        # SPEC: AC-GH-02
        self.assertEqual(m.github_keys_in("Add export (#40)\n\nFixes example/shop#12, see other/repo#9",
                                          "example/shop"), {"GH-40", "GH-12"})
        start = m.GitHubIssuesAdapter.event("GH-12", "work_item.started", m.parse_time("2026-12-01T00:00:00Z"))
        start["links"] = ["GH-40"]
        events = [deploy("v1", "2026-12-04T00:00:00Z", ["GH-40"]), start]
        with with_minimum("cycle-time", 1):
            readings, quality = m.compute(as_map(events), GITHUB_CONFIG, OK_SOURCES, AS_OF)
        self.assertEqual(reading(readings, "cycle-time", "rolling-30d")["value"], 3.0)
        self.assertEqual(quality["work_items_without_start"], 0)

    def test_incidents_are_issues_with_the_incident_label(self):
        # SPEC: AC-GH-03
        incident = {"number": 50, "state": "closed", "state_reason": "completed", "labels": [{"name": "incident"}],
                    "created_at": "2026-12-04T10:00:00Z", "closed_at": "2026-12-04T16:00:00Z",
                    "body": "Broken after #12 shipped"}
        http, calls = self.fake([incident], {})
        events = m.GitHubIssuesAdapter(http, GITHUB_CONFIG, "example/shop").work_item_events(None)
        found = {e["type"]: e for e in events}
        self.assertEqual(found["incident.opened"]["links"], ["GH-12"])
        self.assertEqual(found["incident.resolved"]["at"], "2026-12-04T16:00:00Z")
        self.assertFalse(any("/timeline" in c for c in calls))

    def test_the_tracker_is_chosen_apart_from_the_code_host(self):
        # SPEC: AC-GH-04
        jira = m.key_reader(JIRA_CONFIG)
        github = m.key_reader(GITHUB_CONFIG)
        message = "PAY-7 add the export (#40)"
        self.assertEqual((jira(message), github(message)), ({"PAY-7"}, {"GH-40"}))
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            run(repo.path, "git", "remote", "add", "origin", "https://github.com/example/shop.git")
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = m.main(["--root", str(repo.path), "init", "--work-items", "jira", "--jira-project", "PAY",
                               "--checks", "github"])
            config = json.loads((repo.path / "measures" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 0)
        self.assertEqual((config["work_items"]["source"], config["checks"]["source"]), ("jira", "github"))


class ChangeFailureRate(unittest.TestCase):
    def test_rate_counts_each_failed_deployment_once(self):
        # SPEC: AC-CFR-01
        events = [deploy(f"v{i}", f"2026-12-{i:02d}T00:00:00Z") for i in range(1, 9)]
        events += [
            failure("revert", "a1", "2026-12-02T01:00:00Z", "v1"),
            failure("hotfix", "a2", "2026-12-02T02:00:00Z", "v1"),
            failure("rollback", "a3", "2026-12-05T01:00:00Z", "v4"),
        ]
        readings, _ = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        r = reading(readings, "change-failure-rate", "rolling-30d")
        self.assertEqual((r["numerator"], r["denominator"], r["value"]), (2, 8, 25.0))
        self.assertEqual(reading(readings, "change-failure-rate", "2026-12")["evidence"], "events/2026-12.jsonl")

    def test_incident_goes_to_latest_deployment_of_a_linked_item(self):
        # SPEC: AC-CFR-04
        deployments = [
            {"ref": "v1", "at": m.parse_time("2026-12-01T00:00:00Z"), "links": ["PAY-1"]},
            {"ref": "v2", "at": m.parse_time("2026-12-03T00:00:00Z"), "links": ["PAY-1", "PAY-2"]},
            {"ref": "v3", "at": m.parse_time("2026-12-04T00:00:00Z"), "links": ["PAY-3"]},
        ]
        incidents = [
            {"ref": "OPS-1", "at": "2026-12-05T00:00:00Z", "links": ["PAY-1"]},
            {"ref": "OPS-2", "at": "2026-12-30T00:00:00Z", "links": ["PAY-3"]},  # outside the window
        ]
        found = m.failures_from_incidents(incidents, deployments, 7)
        self.assertEqual([(f["ref"], f["links"]) for f in found], [("OPS-1", ["v2"])])


class FromGit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Repo(Path(self.tmp.name))
        os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"

    def tearDown(self):
        os.environ.pop("SLOOP_MEASURES_NOW", None)
        self.tmp.cleanup()

    def test_revert_and_hotfix_attribution(self):
        # SPEC: AC-CFR-02, AC-CFR-03, AC-SRC-02
        r = self.repo
        bad = r.commit("PAY-1 add the export", "2026-12-01T10:00:00Z")
        r.tag("v1", "2026-12-01T12:00:00Z")
        r.commit(f'Revert "PAY-1 add the export"\n\nThis reverts commit {bad}.', "2026-12-02T10:00:00Z")
        r.tag("v2", "2026-12-02T12:00:00Z")
        r.commit("hotfix: PAY-2 guard the empty list", "2026-12-02T15:00:00Z")
        r.tag("v3", "2026-12-03T12:00:00Z")
        late = r.commit("PAY-3 the importer", "2026-12-04T10:00:00Z")
        r.tag("v4", "2026-12-04T12:00:00Z")
        r.commit(f"Revert the importer\n\nThis reverts commit {late}.", "2026-12-15T10:00:00Z")  # 11 days on
        r.config(work_items={"project_keys": ["PAY"]})
        result = m.collect(r.path)
        failures = {e["ref"][:7]: e for e in result["events"].values() if e["type"] == "failure.attributed"}
        kinds = sorted((e["kind"], e["links"][0]) for e in failures.values())
        self.assertEqual(kinds, [("hotfix", "v2"), ("revert", "v1")])
        v1 = result["events"]["deploy:v1"]
        self.assertEqual(v1["links"], ["PAY-1"])
        self.assertEqual(v1["at"], "2026-12-01T12:00:00Z")

    def test_file_validates_and_an_unchanged_rerun_writes_nothing(self):
        # SPEC: AC-FILE-01, AC-FILE-02
        r = self.repo
        for day in range(1, 7):
            r.commit(f"PAY-{day} change", f"2026-12-{day:02d}T10:00:00Z")
            r.tag(f"v{day}", f"2026-12-{day:02d}T12:00:00Z")
        r.config()
        result = m.collect(r.path)
        m.write_events(r.path, result["events"])
        self.assertTrue(m.write_document(r.path, result["document"]))
        self.assertEqual(m.validate_all(r.path), [])
        cfr = reading(result["document"]["readings"], "change-failure-rate", "rolling-30d")
        self.assertEqual((cfr["status"], cfr["value"]), ("ok", 0.0))

        os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T03:00:00Z"
        again = m.collect(r.path)
        self.assertEqual(m.write_events(r.path, again["events"]), [])
        self.assertFalse(m.write_document(r.path, again["document"]))

    def test_schema_refuses_free_text_in_an_event(self):
        # SPEC: AC-FILE-03
        schema = m.load_schema()
        event = deploy("v1", "2026-12-01T00:00:00Z")
        self.assertEqual(m.validate(event, {"$ref": "#/$defs/event"}, schema), [])
        event["summary"] = "Acme Ltd payment export"
        self.assertTrue(m.validate(event, {"$ref": "#/$defs/event"}, schema))

    def test_failed_source_gives_no_number_and_keeps_its_cursor(self):
        # SPEC: AC-SRC-01
        r = self.repo
        r.commit("PAY-1 change", "2026-12-01T10:00:00Z")
        r.tag("v1", "2026-12-01T12:00:00Z")
        r.config(work_items={"source": "jira", "project_keys": ["PAY"]})
        previous = {"sources": [{"id": "work_items", "adapter": "jira-cloud", "status": "ok",
                                 "last_sync": "2026-12-10T00:00:00Z", "cursor": "2026-12-10T00:00:00Z"}]}
        (r.path / "measures" / "measures.json").write_text(json.dumps(previous), encoding="utf-8")

        def refused(method, path, body):
            raise m.SourceError("auth_failed", "HTTP 401 from /rest/api/3/status")
        result = m.collect(r.path, http=refused)
        source = next(s for s in result["document"]["sources"] if s["id"] == "work_items")
        self.assertEqual((source["status"], source["cursor"]), ("auth_failed", "2026-12-10T00:00:00Z"))
        ct = reading(result["document"]["readings"], "cycle-time", "rolling-30d")
        self.assertEqual((ct["status"], ct["value"]), ("source_failed", None))


class Handovers(unittest.TestCase):
    def test_release_lines_become_deployments_and_template_lines_are_skipped(self):
        # SPEC: AC-SRC-03
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "handovers").mkdir(parents=True)
            (root / "docs" / "handovers" / "2026-12-01.md").write_text(
                '<!-- sloop-release: {"release": "2026.12.1", "at": "2026-12-01T14:30:00Z", '
                '"sha": "a46dfdc", "environment": "production"} -->\n'
                '<!-- sloop-release: {"release": "<version>", "at": "<ISO 8601 time, UTC>", '
                '"sha": "<commit deployed>", "environment": "production"} -->\n'
                '<!-- sloop-release: {"release": "s1", "at": "2026-12-01T15:00:00Z", "environment": "staging"} -->\n',
                encoding="utf-8",
            )
            found = m.deployments_from_handovers(root, "docs/handovers/*.md")
        self.assertEqual([(d["ref"], m.fmt_time(d["at"])) for d in found], [("2026.12.1", "2026-12-01T14:30:00Z")])


class SharedStore(unittest.TestCase):
    """The measures live once, on the remote, and every clone updates that copy."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.remote = base / "remote.git"
        run(base, "git", "init", "--quiet", "--bare", "--initial-branch=main", str(self.remote))
        (base / "alice").mkdir()
        self.alice = Repo(base / "alice")
        run(self.alice.path, "git", "remote", "add", "origin", str(self.remote))
        for day in range(1, 7):
            self.alice.commit(f"PAY-{day} change", f"2026-12-{day:02d}T10:00:00Z")
            self.alice.tag(f"v{day}", f"2026-12-{day:02d}T12:00:00Z")
        run(self.alice.path, "git", "push", "--quiet", "origin", "main", "--tags")
        run(base, "git", "clone", "--quiet", str(self.remote), str(base / "bob"))
        self.bob = base / "bob"
        os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"

    def tearDown(self):
        os.environ.pop("SLOOP_MEASURES_NOW", None)
        self.tmp.cleanup()

    def cli(self, where: Path, *args: str) -> str:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = m.main(["--root", str(where), *args])
        self.assertEqual(code, 0, err.getvalue())
        return out.getvalue() + err.getvalue()

    def remote_file(self, path: str) -> str:
        return run(self.remote, "git", "show", f"main:{path}")

    def test_collect_updates_the_remote_copy_and_leaves_the_checkout_alone(self):
        # SPEC: AC-STORE-01
        output = self.cli(self.alice.path, "collect")
        self.assertIn("Pushed to origin/main", output)
        document = json.loads(self.remote_file("measures/measures.json"))
        self.assertEqual(document["quality"]["deployments"], 6)
        self.assertFalse((self.alice.path / "measures").exists())
        self.assertEqual(run(self.alice.path, "git", "status", "--porcelain").strip(), "")
        self.assertEqual(run(self.alice.path, "git", "worktree", "list").count("\n"), 1)

    def test_a_second_clone_reads_and_updates_the_same_file(self):
        # SPEC: AC-STORE-02
        self.cli(self.alice.path, "collect")
        status = self.cli(self.bob, "status")
        self.assertIn("Read from origin/main", status)
        self.assertIn("Change failure rate, rolling-30d: 0.0%", status)

        # Bob records a rollback; it lands in the one shared file, on top of Alice's update.
        self.cli(self.bob, "record-failure", "--deployment", "v6", "--kind", "rollback",
                 "--ref", "OPS-9", "--at", "2026-12-06T13:00:00Z")
        self.cli(self.alice.path, "collect")
        document = json.loads(self.remote_file("measures/measures.json"))
        cfr = reading(document["readings"], "change-failure-rate", "rolling-30d")
        self.assertEqual((cfr["numerator"], cfr["denominator"]), (1, 6))
        log = run(self.remote, "git", "log", "--format=%s", "main")
        self.assertEqual(log.count("measures:"), 3)
        self.assertFalse((self.bob / "measures").exists())

    def test_without_a_remote_it_says_so_and_local_still_works(self):
        # SPEC: AC-STORE-03
        run(self.alice.path, "git", "remote", "remove", "origin")
        self.assertIn("no remote named 'origin'", self.cli(self.alice.path, "status"))
        self.assertIn("this checkout only", self.cli(self.alice.path, "--local", "collect"))
        self.assertTrue((self.alice.path / "measures" / "measures.json").exists())

    def test_a_store_branch_of_its_own_is_started_in_the_same_repository(self):
        # SPEC: AC-STORE-04
        # A revert on the default branch must still be read when the measures live on another branch.
        bad = run(self.alice.path, "git", "rev-parse", "v6^{commit}").strip()
        self.alice.commit(f"Revert change\n\nThis reverts commit {bad}.", "2026-12-07T10:00:00Z")
        self.alice.tag("v7", "2026-12-07T12:00:00Z")
        run(self.alice.path, "git", "push", "--quiet", "origin", "main", "--tags")
        main_before = run(self.remote, "git", "rev-parse", "main").strip()
        output = self.cli(self.alice.path, "--branch", "measures", "init", "--tag-pattern", "v*",
                          "--check-name", "test", "--check-name", "specs")
        self.assertIn("Pushed to origin/measures", output)
        self.assertIn("Pushed to origin/measures", self.cli(self.alice.path, "--branch", "measures", "collect"))
        self.assertEqual(run(self.remote, "git", "rev-parse", "main").strip(), main_before)
        files = run(self.remote, "git", "ls-tree", "-r", "--name-only", "measures").split()
        self.assertTrue(files and all(f.startswith("measures/") for f in files), files)
        config = json.loads(run(self.remote, "git", "show", "measures:measures/config.json"))
        self.assertEqual(config["store"]["branch"], "measures")
        self.assertEqual(config["checks"]["names"], ["test", "specs"])
        document = json.loads(run(self.remote, "git", "show", "measures:measures/measures.json"))
        self.assertEqual(document["quality"]["deployments"], 7)
        cfr = reading(document["readings"], "change-failure-rate", "rolling-30d")
        self.assertEqual(cfr["numerator"], 1)
        # A second clone finds the same store through the configuration kept on it.
        self.assertIn("Read from origin/measures", self.cli(self.bob, "--branch", "measures", "status"))

    def test_each_step_of_a_run_and_its_fixes_are_kept_in_the_repository(self):
        # SPEC: AC-LOOP-01
        steps = [("scope", "2026-12-08T09:00:00Z", []), ("scaffold", "2026-12-08T10:00:00Z", []),
                 ("specify", "2026-12-08T11:00:00Z", []), ("build", "2026-12-08T13:00:00Z", []),
                 ("review", "2026-12-08T14:00:00Z", ["F-01"]), ("fix", "2026-12-08T15:00:00Z", ["F-01"]),
                 ("release", "2026-12-08T16:00:00Z", ["v7"]), ("verdict", "2026-12-09T09:00:00Z", [])]
        for step, at, links in reversed(steps):
            args = ["record-step", "--change", "069", "--step", step, "--at", at]
            for link in links:
                args += ["--link", link]
            self.cli(self.bob, *args)
        events = "".join(run(self.remote, "git", "show", f"main:measures/events/{name}")
                         for name in ("2026-12.jsonl",))
        recorded = [json.loads(line) for line in events.splitlines() if '"loop.step"' in line]
        self.assertEqual([e["kind"] for e in sorted(recorded, key=lambda e: e["at"])], [s for s, _, _ in steps])
        self.assertEqual(next(e for e in recorded if e["kind"] == "fix")["links"], ["F-01"])
        # A second finding fixed in the same commit, at the same time, is a fix of its own.
        self.cli(self.bob, "record-step", "--change", "069", "--step", "fix", "--at", "2026-12-08T15:00:00Z",
                 "--link", "F-02")
        self.cli(self.alice.path, "collect")
        status = self.cli(self.bob, "status")
        self.assertIn("S Loop run 069: 9 steps, 2 fixes, closed by its verdict", status)
        self.assertEqual(self.cli(self.alice.path, "validate").strip().splitlines()[-1], "Valid.")

    def test_a_step_outside_the_loop_or_with_free_text_is_refused(self):
        # SPEC: AC-LOOP-02
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            m.main(["--root", str(self.bob), "record-step", "--change", "069", "--step", "deploy"])
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            m.main(["--root", str(self.bob), "record-step", "--change", "dark mode", "--step", "scope"])
        event = m.step_event("069", "fix", m.parse_time("2026-12-08T15:00:00Z"), links=["F-01"])
        event["summary"] = "fixed the contrast"
        schema = m.load_schema()
        self.assertTrue(m.validate(event, schema["$defs"]["event"], schema))


def commit_event(sha: str, at: str, deployment: str) -> dict:
    return {"id": f"commit:{sha}", "type": "change.committed", "at": at,
            "source": "derived", "ref": sha, "links": [deployment]}


def simple(event_type: str, ident: str, at: str, links, source="derived", **extra) -> dict:
    return {"id": ident, "type": event_type, "at": at, "source": source,
            "ref": ident.split(":")[-1], "links": list(links), **extra}


def with_minimum(measure: str, minimum: int):
    """Lower one definition's minimum evidence inside a `with` block."""
    definition = next(d for d in m.DEFINITIONS if d["id"] == measure)

    class Lowered:
        def __enter__(self):
            self.before = definition["quality"]["min_evidence"]
            definition["quality"]["min_evidence"] = minimum

        def __exit__(self, *exc):
            definition["quality"]["min_evidence"] = self.before
    return Lowered()


class ChangeLeadTime(unittest.TestCase):
    def test_median_and_p85_in_hours_from_commit_to_deployment(self):
        # SPEC: AC-LT-01
        events = [deploy("v1", "2026-12-10T00:00:00Z")]
        for i, hours in enumerate([1, 2, 4, 5, 10]):
            events.append(commit_event(f"c{i}", f"2026-12-09T{24 - hours:02d}:00:00Z", "v1"))
        readings, _ = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        r = reading(readings, "change-lead-time", "rolling-30d")
        self.assertEqual((r["status"], r["n"]), ("ok", 5))
        self.assertEqual(r["aggregates"], {"median": 4.0, "p85": 7.0})

    def test_first_deployment_merges_and_data_commits_are_not_counted(self):
        # SPEC: AC-LT-02
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            repo.commit("PAY-1 the start of the history", "2026-01-01T10:00:00Z")
            repo.tag("v1", "2026-12-01T12:00:00Z")
            repo.commit("PAY-2 a change", "2026-12-02T10:00:00Z")
            repo.commit("measures: update readings", "2026-12-02T11:00:00Z")
            run(repo.path, "git", "checkout", "--quiet", "-b", "side", when="2026-12-02T11:30:00Z")
            repo.commit("PAY-3 on a branch", "2026-12-02T12:00:00Z")
            run(repo.path, "git", "checkout", "--quiet", "main", when="2026-12-02T12:30:00Z")
            run(repo.path, "git", "merge", "--quiet", "--no-ff", "-m", "Merge PAY-3", "side",
                when="2026-12-02T13:00:00Z")
            repo.tag("v2", "2026-12-02T14:00:00Z")
            repo.config()
            os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"
            try:
                result = m.collect(repo.path)
            finally:
                os.environ.pop("SLOOP_MEASURES_NOW", None)
        commits = sorted(e["at"] for e in result["events"].values() if e["type"] == "change.committed")
        self.assertEqual(commits, ["2026-12-02T10:00:00Z", "2026-12-02T12:00:00Z"])


    def test_a_deployment_with_a_failed_check_is_not_the_stop(self):
        # SPEC: AC-LT-03
        events = [deploy("v1", "2026-12-10T00:00:00Z"), deploy("v2", "2026-12-10T06:00:00Z"),
                  simple("deployment.checked", "checks:v1", "2026-12-10T00:00:00Z", ["v1"], "github", kind="failed"),
                  simple("deployment.checked", "checks:v2", "2026-12-10T06:00:00Z", ["v2"], "github", kind="passed")]
        for i in range(5):
            events.append(commit_event(f"c{i}", "2026-12-09T22:00:00Z", "v1"))
        config = m.merge(m.DEFAULT_CONFIG, {"checks": {"source": "github"}})
        readings, quality = m.compute(as_map(events), config, OK_SOURCES[:1], AS_OF)
        self.assertEqual(reading(readings, "change-lead-time", "rolling-30d")["aggregates"]["median"], 8.0)
        self.assertEqual(quality["deployments_held_by_failed_check"], 1)
        loose = m.merge(config, {"deployments": {"require_passed_checks": False}})
        readings, _ = m.compute(as_map(events), loose, OK_SOURCES[:1], AS_OF)
        self.assertEqual(reading(readings, "change-lead-time", "rolling-30d")["aggregates"]["median"], 2.0)


class StopPoints(unittest.TestCase):
    """Time to version and time to customer, either side of production."""

    def history(self, repo: Repo) -> None:
        repo.commit("PAY-0 the start of the history", "2026-11-20T10:00:00Z")
        repo.tag("v1.0.0", "2026-11-20T11:00:00Z")
        repo.tag("ga-1", "2026-11-20T12:00:00Z")
        for day in range(1, 7):
            repo.commit(f"PAY-{day} change", f"2026-12-{day:02d}T10:00:00Z")
            repo.tag(f"v1.0.{day}", f"2026-12-{day:02d}T12:00:00Z")
        repo.tag("ga-2", "2026-12-08T10:00:00Z")

    def collect(self, repo: Repo, **config) -> dict:
        repo.config(**config)
        os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"
        try:
            return m.collect(repo.path)
        finally:
            os.environ.pop("SLOOP_MEASURES_NOW", None)

    def test_each_stop_point_reads_from_its_own_tags(self):
        # SPEC: AC-TV-01
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            self.history(repo)
            result = self.collect(repo, deployments={"tag_pattern": "v*"}, stages={
                "version": {"source": "tags", "tag_pattern": "v*"},
                "customer": {"source": "tags", "tag_pattern": "ga-*"}})
        readings = result["document"]["readings"]
        version = reading(readings, "time-to-version", "rolling-30d")
        customer = reading(readings, "time-to-customer", "rolling-30d")
        self.assertEqual((version["status"], version["n"], version["value"]), ("ok", 6, 2.0))
        # Each change waits from its commit to the next general release on 8 December.
        self.assertEqual((customer["status"], customer["n"]), ("ok", 6))
        self.assertEqual(customer["aggregates"]["median"], 108.0)  # 168, 144, 120, 96, 72 and 48 hours
        self.assertEqual(result["document"]["quality"]["customer_releases"], 2)
        self.assertEqual(m.validate(result["document"], m.load_schema(), m.load_schema()), [])

    def test_a_stop_point_nobody_set_up_has_no_source(self):
        # SPEC: AC-TV-02
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            self.history(repo)
            result = self.collect(repo)
        readings = result["document"]["readings"]
        for measure in ("time-to-version", "time-to-customer"):
            self.assertEqual(reading(readings, measure, "rolling-30d")["status"], "no_source")
        self.assertEqual(reading(readings, "change-lead-time", "rolling-30d")["status"], "ok")

    def test_a_pipeline_records_versions_and_customer_releases(self):
        # SPEC: AC-TC-01
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            shas = {}
            for day in range(1, 8):
                shas[day] = repo.commit(f"PAY-{day} change", f"2026-12-{day:02d}T10:00:00Z")
            repo.config(stages={"version": {"source": "recorded"}, "customer": {"source": "recorded"}})
            for day in range(1, 8):
                self.assertEqual(m.main(["--local", "--root", str(repo.path), "record-release", "--stage", "version",
                                         "--ref", f"build-{day}", "--sha", shas[day],
                                         "--at", f"2026-12-{day:02d}T11:00:00Z"]), 0)
            self.assertEqual(m.main(["--local", "--root", str(repo.path), "record-release", "--stage", "customer",
                                     "--ref", "store-1", "--of", "build-7", "--at", "2026-12-08T10:00:00Z"]), 0)
            os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"
            try:
                result = m.collect(repo.path)
            finally:
                os.environ.pop("SLOOP_MEASURES_NOW", None)
        readings = result["document"]["readings"]
        version = reading(readings, "time-to-version", "rolling-30d")
        self.assertEqual((version["n"], version["value"]), (6, 1.0))
        customer = result["events"]["customer:store-1"]
        self.assertEqual(customer["sha"], shas[7])
        self.assertIn("build-7", customer["links"])

    def test_handover_lines_name_their_stop_point(self):
        # SPEC: AC-TC-02
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "handovers").mkdir(parents=True)
            (root / "docs" / "handovers" / "r.md").write_text(
                '<!-- sloop-release: {"release": "2026.12.1", "at": "2026-12-01T10:00:00Z", "sha": "a46dfdc"} -->\n'
                '<!-- sloop-release: {"release": "2026.12.1-ga", "at": "2026-12-04T10:00:00Z", "sha": "a46dfdc", '
                '"stage": "customer"} -->\n', encoding="utf-8")
            production = m.deployments_from_handovers(root, "docs/handovers/*.md")
            customer = m.deployments_from_handovers(root, "docs/handovers/*.md", "customer")
        self.assertEqual([d["ref"] for d in production], ["2026.12.1"])
        self.assertEqual([d["ref"] for d in customer], ["2026.12.1-ga"])


class DeploymentFrequency(unittest.TestCase):
    def test_per_week_over_a_covered_period(self):
        # SPEC: AC-DF-01
        events = [deploy("v0", "2026-10-01T00:00:00Z")]
        events += [deploy(f"v{i}", f"2026-12-{i:02d}T00:00:00Z") for i in range(1, 7)]
        readings, _ = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        r = reading(readings, "deployment-frequency", "rolling-30d")
        self.assertEqual((r["status"], r["n"], r["value"]), ("ok", 6, 1.4))

    def test_quiet_month_reads_zero_and_uncovered_period_cannot_be_read(self):
        # SPEC: AC-DF-02
        events = [deploy("v1", "2026-10-15T00:00:00Z"), deploy("v2", "2026-12-01T00:00:00Z")]
        readings, _ = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        november = reading(readings, "deployment-frequency", "2026-11")
        self.assertEqual((november["status"], november["value"]), ("ok", 0.0))
        october = reading(readings, "deployment-frequency", "2026-10")
        self.assertEqual((october["status"], october["value"]), ("insufficient_evidence", None))
        self.assertEqual(reading(readings, "deployment-frequency", "rolling-90d")["status"], "insufficient_evidence")


class ReworkRate(unittest.TestCase):
    def test_deployments_shipping_a_revert_or_hotfix_are_unplanned(self):
        # SPEC: AC-RW-01
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            bad = repo.commit("PAY-1 add the export", "2026-12-01T10:00:00Z")
            repo.tag("v1", "2026-12-01T12:00:00Z")
            repo.commit(f"Revert the export\n\nThis reverts commit {bad}.", "2026-12-02T10:00:00Z")
            repo.tag("v2", "2026-12-02T12:00:00Z")
            repo.commit("hotfix: guard the empty list", "2026-12-03T10:00:00Z")
            repo.tag("v3", "2026-12-03T12:00:00Z")
            for day in range(4, 9):
                repo.commit(f"PAY-{day} change", f"2026-12-{day:02d}T10:00:00Z")
                repo.tag(f"v{day}", f"2026-12-{day:02d}T12:00:00Z")
            repo.config()
            os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"
            try:
                result = m.collect(repo.path)
            finally:
                os.environ.pop("SLOOP_MEASURES_NOW", None)
        unplanned = sorted(e["ref"] for e in result["events"].values() if e["type"] == "deployment.unplanned")
        self.assertEqual(unplanned, ["v2", "v3"])
        r = reading(result["document"]["readings"], "rework-rate", "rolling-30d")
        self.assertEqual((r["numerator"], r["denominator"], r["value"]), (2, 8, 25.0))

    def test_handover_and_recorded_deployments_can_be_marked_unplanned(self):
        # SPEC: AC-RW-02
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "handovers").mkdir(parents=True)
            (root / "docs" / "handovers" / "r.md").write_text(
                '<!-- sloop-release: {"release": "2026.12.2", "at": "2026-12-02T10:00:00Z", '
                '"unplanned": true, "checks": "failed"} -->\n', encoding="utf-8")
            found = m.deployments_from_handovers(root, "docs/handovers/*.md")
        self.assertEqual((found[0].get("unplanned"), found[0].get("checks")), (True, "failed"))
        events = m.unplanned_events(found, m.DEFAULT_CONFIG)
        self.assertEqual([(e["ref"], e["source"]) for e in events], [("2026.12.2", "handovers")])
        recorded = m.unplanned_event("deploy-77", m.parse_time("2026-12-03T00:00:00Z"), "recorded")
        readings, _ = m.compute(as_map([deploy("deploy-77", "2026-12-03T00:00:00Z"), recorded]),
                                m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        self.assertEqual(reading(readings, "rework-rate", "rolling-30d")["numerator"], 1)


class RecoveryTime(unittest.TestCase):
    def test_revert_recovers_at_the_deployment_that_ships_it(self):
        # SPEC: AC-RT-01
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            repo.commit("PAY-0 start", "2026-11-30T10:00:00Z")
            repo.tag("v0", "2026-11-30T12:00:00Z")
            bad = repo.commit("PAY-1 add the export", "2026-12-01T10:00:00Z")
            repo.tag("v1", "2026-12-01T12:00:00Z")
            repo.commit(f"Revert the export\n\nThis reverts commit {bad}.", "2026-12-01T14:00:00Z")
            repo.tag("v2", "2026-12-01T18:00:00Z")
            repo.config()
            os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"
            try:
                result = m.collect(repo.path)
            finally:
                os.environ.pop("SLOOP_MEASURES_NOW", None)
        recovered = [e for e in result["events"].values() if e["type"] == "failure.recovered"]
        self.assertEqual([(e["at"], e["links"]) for e in recovered], [("2026-12-01T18:00:00Z", ["v1"])])
        with with_minimum("failed-deployment-recovery-time", 1):
            readings, _ = m.compute(result["events"], m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        self.assertEqual(reading(readings, "failed-deployment-recovery-time", "rolling-30d")["value"], 6.0)

    def test_earliest_recovery_counts_and_unrecovered_failures_are_reported(self):
        # SPEC: AC-RT-02
        events = [
            deploy("v1", "2026-12-01T00:00:00Z"), deploy("v2", "2026-12-02T00:00:00Z"),
            failure("rollback", "a1", "2026-12-01T01:00:00Z", "v1"),
            failure("rollback", "a2", "2026-12-02T01:00:00Z", "v2"),
            simple("failure.recovered", "recovered:r1", "2026-12-01T05:00:00Z", ["v1"], "recorded"),
            simple("failure.recovered", "recovered:r2", "2026-12-01T03:00:00Z", ["v1"], "recorded"),
        ]
        with with_minimum("failed-deployment-recovery-time", 1):
            readings, quality = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        r = reading(readings, "failed-deployment-recovery-time", "rolling-30d")
        self.assertEqual((r["n"], r["value"]), (1, 3.0))
        self.assertEqual(quality["failures_unrecovered"], 1)

    def test_resolved_incident_recovers_its_deployment(self):
        # SPEC: AC-RT-03
        deployments = [{"ref": "v1", "at": m.parse_time("2026-12-01T00:00:00Z"), "links": ["PAY-1"]}]
        incidents = [{"ref": "OPS-1", "at": "2026-12-01T02:00:00Z", "links": ["PAY-1"]}]
        found = m.failures_from_incidents(incidents, deployments, 7, {"OPS-1": "2026-12-01T09:30:00Z"})
        self.assertEqual(sorted((e["type"], e["at"]) for e in found),
                         [("failure.attributed", "2026-12-01T02:00:00Z"), ("failure.recovered", "2026-12-01T09:30:00Z")])


class PastFailedCheck(unittest.TestCase):
    def test_rate_over_deployments_with_a_known_result(self):
        # SPEC: AC-CHK-01
        events = [deploy(f"v{i}", f"2026-12-{i:02d}T00:00:00Z") for i in range(1, 7)]
        for i in range(1, 6):
            kind = "failed" if i == 3 else "passed"
            events.append(simple("deployment.checked", f"checks:v{i}", f"2026-12-{i:02d}T00:00:00Z",
                                 [f"v{i}"], "github", kind=kind))
        config = m.merge(m.DEFAULT_CONFIG, {"checks": {"source": "github"}})
        readings, quality = m.compute(as_map(events), config, OK_SOURCES[:1], AS_OF)
        r = reading(readings, "releases-past-failed-check", "rolling-30d")
        self.assertEqual((r["numerator"], r["denominator"], r["value"]), (1, 5, 20.0))
        self.assertEqual(quality["deployments_without_check_result"], 0.167)

    def test_github_results_from_check_runs_and_statuses(self):
        # SPEC: AC-CHK-02
        answers = {
            "aaa": ([{"name": "test", "status": "completed", "conclusion": "success"},
                     {"name": "lint", "status": "completed", "conclusion": "failure"}], []),
            "bbb": ([{"name": "test", "status": "completed", "conclusion": "success"}],
                    [{"context": "deploy/preview", "state": "error"}]),
            "ccc": ([{"name": "test", "status": "in_progress", "conclusion": None}], []),
            "ddd": ([{"name": "test", "status": "completed", "conclusion": "success"}], []),
            "eee": ([], []),
        }

        def http(method, path, body):
            sha = path.split("/commits/")[1].split("/")[0]
            runs, statuses = answers[sha]
            return {"check_runs": runs} if "check-runs" in path else {"statuses": statuses}
        reader = m.GitHubChecks(http, "o/r", [])
        self.assertEqual([reader.result(s) for s in "aaa bbb ccc ddd eee".split()],
                         ["failed", "failed", None, "passed", None])
        only_test = m.GitHubChecks(http, "o/r", ["test"])
        self.assertEqual(only_test.result("aaa"), "passed")

    def test_no_check_source_means_no_reading(self):
        # SPEC: AC-CHK-03
        events = [deploy(f"v{i}", f"2026-12-{i:02d}T00:00:00Z") for i in range(1, 7)]
        readings, quality = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        self.assertEqual(reading(readings, "releases-past-failed-check", "rolling-30d")["status"], "no_source")
        self.assertIsNone(quality["deployments_without_check_result"])


class ObligationsDischarged(unittest.TestCase):
    def test_rate_from_the_handover_lines(self):
        # SPEC: AC-OB-01
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "handovers").mkdir(parents=True)
            (root / "docs" / "handovers" / "a.md").write_text(
                '<!-- sloop-obligations: {"release": "2026.12.1", "discharged": ["OB-01", "OB-02", "OB-03"], '
                '"outstanding": ["OB-04"]} -->\n'
                '<!-- sloop-obligations: {"release": "<version>", "discharged": ["<OB-NN>"], "outstanding": []} -->\n',
                encoding="utf-8")
            (root / "docs" / "handovers" / "b.md").write_text(
                '<!-- sloop-obligations: {"release": "2026.12.2", "at": "2026-12-05T00:00:00Z", '
                '"discharged": ["OB-01", "OB-02"], "outstanding": []} -->\n', encoding="utf-8")
            found = m.obligations_from_handovers(
                root, "docs/handovers/*.md", {"2026.12.1": m.parse_time("2026-12-01T00:00:00Z")})
        self.assertEqual(len(found), 6)
        readings, _ = m.compute(as_map(found), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        r = reading(readings, "obligations-discharged", "rolling-30d")
        self.assertEqual((r["numerator"], r["denominator"], r["value"], r["status"]), (5, 6, 83.3, "ok"))

    def test_a_repository_without_obligations_has_no_source(self):
        # SPEC: AC-OB-02
        events = [deploy(f"v{i}", f"2026-12-{i:02d}T00:00:00Z") for i in range(1, 7)]
        readings, _ = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        self.assertEqual(reading(readings, "obligations-discharged", "rolling-30d")["status"], "no_source")


ONTOLOGY = Path(__file__).resolve().parents[2] / "ontology" / "ontology.ttl"


class Ontology(unittest.TestCase):
    def test_every_definition_matches_its_term_in_the_ontology(self):
        # SPEC: AC-ONT-01
        text = ONTOLOGY.read_text(encoding="utf-8")
        self.assertIn(f'owl:versionInfo "{m.ONTOLOGY_VERSION}"', text)
        self.assertIn(f"<{m.ONTOLOGY_IRI}> a owl:Ontology", text)
        skill = (ONTOLOGY.parents[1] / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f'ontology: "{m.ONTOLOGY_IRI}"', skill)
        self.assertIn(f'ontology-version: "{m.ONTOLOGY_VERSION}"', skill)
        self.assertEqual(set(m.MEASURE_TERMS), {d["id"] for d in m.DEFINITIONS})
        for definition in m.DEFINITIONS:
            term = m.MEASURE_TERMS[definition["id"]]
            block = text.split(f"sloop:{term} a sloop:Measure ;", 1)[1].split("\n\n", 1)[0]
            self.assertIn(f'sloop:measureId "{definition["id"]}"', block)
            self.assertIn(f'sloop:definitionVersion "{definition["version"]}"', block)
            self.assertIn(f'sloop:unit "{definition["unit"]}"', block)
            self.assertIn(f'sloop:measureKind sloop:{definition["measure_kind"].capitalize()}', block)
            self.assertIn(f'sloop:minimumEvidence {definition["quality"]["min_evidence"]} ', block)
            self.assertIn(f'sloop:maximumAgeSeconds {definition["quality"]["max_age_seconds"]} ', block)
            for move in definition["proves"]:
                self.assertIn(f"sloop:{move}", block)

    def test_readings_are_written_in_the_ontology_terms(self):
        # SPEC: AC-RDF-01
        events = [deploy(f"v{i}", f"2026-12-{i:02d}T00:00:00Z") for i in range(1, 7)]
        readings, quality = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        document = {"as_of": "2026-12-16", "readings": readings}
        text = m.turtle(document)
        self.assertIn(f"@prefix sloop: <{m.ONTOLOGY_IRI}> .", text)
        cfr = text.split("<urn:sloop-measures:2026-12-16:change-failure-rate/rolling-30d>", 1)[1].split(" .\n", 1)[0]
        self.assertIn("sloop:ofMeasure sloop:ChangeFailureRate", cfr)
        self.assertIn("sloop:readingStatus sloop:Readable", cfr)
        self.assertIn('sloop:value "0.0"^^xsd:decimal', cfr)
        cycle = text.split("<urn:sloop-measures:2026-12-16:cycle-time/rolling-30d>", 1)[1].split(" .\n", 1)[0]
        self.assertIn("sloop:readingStatus sloop:NoSource", cycle)
        self.assertNotIn("sloop:value", cycle)


class Percentile(unittest.TestCase):
    def test_linear_interpolation(self):
        # SPEC: AC-CT-01
        self.assertEqual(m.percentile([1, 2, 4, 5, 10], 0.5), 4)
        self.assertAlmostEqual(m.percentile([1, 2, 3, 4], 0.85), 3.55)


if __name__ == "__main__":
    unittest.main()
