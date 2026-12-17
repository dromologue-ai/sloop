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


class Percentile(unittest.TestCase):
    def test_linear_interpolation(self):
        # SPEC: AC-CT-01
        self.assertEqual(m.percentile([1, 2, 4, 5, 10], 0.5), 4)
        self.assertAlmostEqual(m.percentile([1, 2, 3, 4], 0.85), 3.55)


if __name__ == "__main__":
    unittest.main()
