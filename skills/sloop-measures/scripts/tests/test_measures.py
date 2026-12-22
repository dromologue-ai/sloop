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
import re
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

    def test_a_pull_request_number_in_a_subject_is_not_a_story_without_a_start(self):
        # SPEC: AC-GH-05
        # Found in the lab: every squash merge ends its subject with its pull request's number, and each
        # was counted as a story that shipped with no start.
        done = m.GitHubIssuesAdapter.event("GH-13", "work_item.done", m.parse_time("2026-12-03T00:00:00Z"))
        events = [deploy("v1", "2026-12-04T00:00:00Z", ["GH-40", "GH-41", "GH-13"]), done]
        _, quality = m.compute(as_map(events), GITHUB_CONFIG, OK_SOURCES, AS_OF)
        self.assertEqual(quality["work_items_without_start"], 1)  # the issue, and neither pull request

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
                code = m.main(["--root", str(repo.path), "--local", "init", "--work-items", "jira", "--jira-project", "PAY",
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


class Security(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Repo(Path(self.tmp.name))
        os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"
        self.addCleanup(os.environ.pop, "SLOOP_MEASURES_NOW", None)

    def test_a_branch_collects_without_the_trackers_secret_and_keeps_its_state(self):
        # SPEC: AC-SEC-01
        r = self.repo
        r.commit("PAY-1 change", "2026-12-01T10:00:00Z")
        r.tag("v1", "2026-12-01T12:00:00Z")
        r.config(work_items={"source": "jira", "project_keys": ["PAY"]})
        state = {"id": "work_items", "adapter": "jira-cloud", "status": "ok",
                 "last_sync": "2026-12-10T00:00:00Z", "cursor": "2026-12-10T00:00:00Z"}
        (r.path / "measures" / "measures.json").write_text(json.dumps({"sources": [state]}), encoding="utf-8")

        def asked(method, path, body):
            raise AssertionError("the tracker was asked")
        result = m.collect(r.path, http=asked, no_secrets=True)
        self.assertEqual(next(s for s in result["document"]["sources"] if s["id"] == "work_items"), state)

    def test_a_credential_goes_only_to_an_https_address_and_never_follows_a_redirect(self):
        # SPEC: AC-SEC-02
        for address in ("http://jira.example.com", "ftp://jira.example.com", "jira.example.com",
                        "https://user:pass@jira.example.com", "https://jira.example.com/?next=x", "https://"):
            with self.assertRaises(m.SourceError, msg=address):
                m.http_client(address, "Basic x")
        m.http_client("https://jira.example.com/", "Basic x")
        import http.server
        import threading
        seen = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append((self.path, self.headers.get("Authorization")))
                if self.path == "/go":
                    self.send_response(302)
                    self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/elsewhere")
                    self.end_headers()
                else:
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b"{}")

            def log_message(self, *args):
                pass
        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        call = m.http_client(f"http://127.0.0.1:{server.server_port}", "Basic s3cret")
        self.assertEqual(call("GET", "/fine", None), {})
        with self.assertRaises(m.SourceError) as refused:
            call("GET", "/go", None)
        self.assertIn("redirected", refused.exception.detail)
        self.assertEqual([path for path, _ in seen], ["/fine", "/go"])  # the credential went no further

    def test_a_token_handed_to_a_branch_is_put_down_unused(self):
        # SPEC: AC-SEC-04
        import contextlib
        import io
        from unittest import mock
        store = mock.Mock(local=False, default="main")
        handed = {"GITHUB_ACTIONS": "true", "JIRA_API_TOKEN": "jira-s3cret", "JIRA_EMAIL": "a@example.com"}
        with mock.patch.dict(os.environ, {**handed, "GITHUB_REF": "refs/heads/main"}):
            self.assertFalse(m.secrets_out_of_place(store))
            self.assertEqual(os.environ["JIRA_API_TOKEN"], "jira-s3cret")
        with mock.patch.dict(os.environ, {**handed, "GITHUB_REF": "refs/heads/feature"}):
            said = io.StringIO()
            with contextlib.redirect_stderr(said):
                self.assertTrue(m.secrets_out_of_place(store))
            self.assertNotIn("JIRA_API_TOKEN", os.environ)
            self.assertNotIn("JIRA_EMAIL", os.environ)
            self.assertIn("::warning", said.getvalue())
            self.assertNotIn("jira-s3cret", said.getvalue())
        with mock.patch.dict(os.environ, {"JIRA_API_TOKEN": "jira-s3cret", "GITHUB_REF": "refs/heads/feature"}):
            os.environ.pop("GITHUB_ACTIONS", None)
            self.assertFalse(m.secrets_out_of_place(store))  # a person's own machine is left alone

    def test_both_jobs_are_the_measures_own_checks(self):
        # SPEC: AC-SEC-05
        example = (Path(m.__file__).resolve().parent.parent / "references" / "workflow-example.yml").read_text()
        jobs = set(re.findall(r"^  ([\w-]+):\n    if: ", example, re.M))
        self.assertEqual(jobs, {"sloop-measures", "sloop-measures-branch"})
        self.assertEqual(m.OWN_CHECKS, jobs)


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


class StoreCase(unittest.TestCase):
    """A bare remote with six tagged releases, and two clones of it, Alice's and Bob's."""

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


class SharedStore(StoreCase):
    """The measures live once, on the remote, and every clone updates that copy."""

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

    def test_the_dashboard_is_drawn_from_the_shared_store(self):
        # SPEC: AC-DASH-06
        self.cli(self.alice.path, "collect")
        with tempfile.TemporaryDirectory() as out:
            page = Path(out) / "site" / "measures.html"
            self.assertIn("Wrote", self.cli(self.bob, "dashboard", "--out", str(page), "--title", "Shop"))
            text = page.read_text(encoding="utf-8")
        self.assertIn("<title>Shop</title>", text)
        self.assertIn("Change failure rate", text)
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
            args = ["record-step", "--change", "069", "--step", step, "--at", at, "--reason", "recorded-after-the-run"]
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
                 "--link", "F-02", "--reason", "recorded-after-the-run")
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


class StopPointsCase(unittest.TestCase):
    """A history of tagged versions and general releases."""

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


class StopPoints(StopPointsCase):
    """Time to version and time to customer, either side of production."""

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
    def test_per_sprint_over_a_covered_period(self):
        # SPEC: AC-DF-01
        events = [deploy("v0", "2026-10-01T00:00:00Z")]
        events += [deploy(f"v{i}", f"2026-12-{i:02d}T00:00:00Z") for i in range(1, 7)]
        readings, _ = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        r = reading(readings, "deployment-frequency", "rolling-30d")
        self.assertEqual((r["status"], r["n"], r["value"]), ("ok", 6, 2.8))
        config = m.merge(m.DEFAULT_CONFIG, {"sprints": {"start": "2026-01-05", "length_days": 7}})
        readings, _ = m.compute(as_map(events), config, OK_SOURCES[:1], AS_OF)
        self.assertEqual(reading(readings, "deployment-frequency", "rolling-30d")["value"], 1.4)

    def test_quiet_month_reads_zero_and_a_period_is_read_over_the_days_the_record_covers(self):
        # SPEC: AC-DF-02
        events = [deploy("v1", "2026-10-15T00:00:00Z"), deploy("v2", "2026-12-01T00:00:00Z")]
        readings, _ = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        november = reading(readings, "deployment-frequency", "2026-11")
        self.assertEqual((november["status"], november["value"]), ("ok", 0.0))
        october = reading(readings, "deployment-frequency", "2026-10")  # 17 days covered, one deployment
        self.assertEqual((october["status"], october["value"]), ("ok", round(1 / (17 / 14), 2)))
        self.assertEqual(reading(readings, "deployment-frequency", "rolling-90d")["status"], "ok")

        young = [deploy("v1", "2026-12-12T00:00:00Z"), deploy("v2", "2026-12-14T00:00:00Z")]
        readings, _ = m.compute(as_map(young), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        for period in ("rolling-30d", "2026-12"):  # four days covered: read over them, marked to date
            r = reading(readings, "deployment-frequency", period)
            self.assertEqual((r["status"], r["value"], r["complete"]), ("ok", 7.0, False))
            self.assertNotIn("to_date", r)
        sprint = reading(readings, "deployment-frequency", "sprint-2026-12-14")
        self.assertEqual(sprint["status"], "ok")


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


class ReworkFromFixes(unittest.TestCase):
    """History shaped like a young product's: fixes named "Fix ..." or
    "fix(scope): ...", and incidents resolved by the deployment that fixed them."""

    def test_a_deployment_shipping_a_fix_is_unplanned_but_does_not_fail_the_one_before(self):
        # SPEC: AC-RW-03
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            subjects = ["Add the export", "Fix the export button on Safari", "fix(api): handle an empty list",
                        "Prefix the cache keys", "Fixes the overflow in the table", "Add the import",
                        "Bugfix: guard the upload", "Fixed the date format", "Document the export"]
            for day, subject in enumerate(subjects, 1):
                repo.commit(subject, f"2026-12-{day:02d}T10:00:00Z")
                repo.tag(f"v{day}", f"2026-12-{day:02d}T12:00:00Z")
            repo.config()
            os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"
            try:
                result = m.collect(repo.path)
            finally:
                os.environ.pop("SLOOP_MEASURES_NOW", None)
        unplanned = sorted(e["ref"] for e in result["events"].values() if e["type"] == "deployment.unplanned")
        self.assertEqual(unplanned, ["v2", "v3", "v5", "v7", "v8"])
        r = reading(result["document"]["readings"], "rework-rate", "rolling-30d")
        self.assertEqual((r["status"], r["numerator"], r["denominator"], r["value"]), ("ok", 5, 9, 55.6))
        cfr = reading(result["document"]["readings"], "change-failure-rate", "rolling-30d")
        self.assertEqual(cfr["numerator"], 0)  # a fix is rework, not proof the deployment before it failed

    def test_the_deployment_that_recovered_a_failure_is_unplanned(self):
        # SPEC: AC-RW-04
        events = [deploy(f"v{i}", f"2026-12-0{i}T12:00:00Z") for i in range(1, 7)]
        events += [
            failure("incident", "GH-51", "2026-12-01T14:00:00Z", "v1"),
            simple("failure.recovered", "recovered:GH-51", "2026-12-03T15:00:00Z", ["v1"], "github"),
            failure("incident", "GH-52", "2026-12-04T13:00:00Z", "v4"),
            simple("failure.recovered", "recovered:GH-52", "2026-12-05T12:00:00Z", ["v4"], "github"),
            failure("incident", "GH-54", "2026-12-06T13:00:00Z", "v6"),
            simple("failure.recovered", "recovered:GH-54", "2026-12-06T18:00:00Z", ["v6"], "github"),
        ]
        readings, _ = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        r = reading(readings, "rework-rate", "rolling-30d")
        # v3, the last deployment before GH-51 was resolved, and v5, which shipped as GH-52 was resolved;
        # GH-54 was resolved with no deployment after v6, so nothing more is counted.
        self.assertEqual((r["numerator"], r["denominator"]), (2, 6))
        self.assertEqual(m.config_errors(m.merge(m.DEFAULT_CONFIG, {"rework": {"fix_pattern": "(fix"}})),
                         ["rework.fix_pattern '(fix' is not a regular expression"])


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

    def test_the_measures_job_is_not_one_of_the_checks_a_release_must_pass(self):
        # SPEC: AC-CHK-04
        runs = [{"name": "test", "status": "completed", "conclusion": "success"},
                {"name": "sloop-measures", "status": "completed", "conclusion": "failure"}]

        def http(method, path, body):
            return {"check_runs": runs} if "check-runs" in path else {"statuses": []}
        self.assertEqual(m.GitHubChecks(http, "o/r", []).result("aaa"), "passed")
        self.assertEqual(m.GitHubChecks(http, "o/r", ["sloop-measures"]).result("aaa"), "failed")

    def test_the_results_are_read_again_when_the_named_checks_change(self):
        # SPEC: AC-CHK-05
        # Found in the lab: a release held back by an advisory scan stayed held after the team named the
        # checks that count, because a result once recorded was never asked for again.
        runs = [{"name": "test", "status": "completed", "conclusion": "success"},
                {"name": "scan", "status": "completed", "conclusion": "failure"}]
        asked = []

        def http(method, path, body):
            asked.append(path)
            return {"check_runs": runs} if "check-runs" in path else {"statuses": []} if "/status" in path else []

        def results(repo):
            result = m.collect(repo.path, checks_http=http)
            m.write_events(repo.path, result["events"])
            m.write_document(repo.path, result["document"])
            checked = {e["ref"]: e["kind"] for e in result["events"].values()
                       if e["type"] == "deployment.checked" and not e.get("withdrawn")}
            source = next(s for s in result["document"]["sources"] if s["id"] == "checks")
            return checked, source

        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            repo.commit("change", "2026-12-01T08:00:00Z")
            repo.tag("v1", "2026-12-01T09:00:00Z")
            repo.config(checks={"source": "github", "repository": "o/r"})
            os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"
            try:
                checked, source = results(repo)
                self.assertEqual((checked, source["counting"]), ({"v1": "failed"}, []))
                before = len(asked)
                results(repo)
                self.assertEqual(len(asked), before)  # the same checks count, so nothing is asked again
                repo.config(checks={"source": "github", "repository": "o/r", "names": ["test"]})
                checked, source = results(repo)
                self.assertEqual((checked, source["counting"]), ({"v1": "passed"}, ["test"]))
                self.assertEqual(m.validate_all(repo.path), [])
            finally:
                os.environ.pop("SLOOP_MEASURES_NOW", None)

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


class SprintReadings(unittest.TestCase):
    def test_every_measure_is_read_for_each_sprint_of_the_record(self):
        # SPEC: AC-PER-01
        events = [deploy(f"v{i}", f"2026-11-{i:02d}T09:00:00Z") for i in range(10, 31)]
        events += [deploy(f"w{i}", f"2026-12-{i:02d}T09:00:00Z") for i in range(1, 16)]
        readings, _ = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        sprints = sorted({r["period"] for r in readings if r["period"].startswith("sprint-")})
        self.assertEqual(sprints, ["sprint-2026-11-02", "sprint-2026-11-16", "sprint-2026-11-30", "sprint-2026-12-14"])
        for definition in m.DEFINITIONS:
            self.assertEqual(len([r for r in readings if r["measure"] == definition["id"] and r["period"].startswith("sprint-")]), 4)
        s = reading(readings, "deployment-frequency", "sprint-2026-11-16")  # Monday 16 to Sunday 29 November
        self.assertEqual((s["status"], s["n"], s["value"]), ("ok", 14, 14.0))
        self.assertNotIn("evidence", s)
        schema = m.load_schema()
        for r in readings:
            self.assertEqual(m.validate(r, {"$ref": "#/$defs/reading"}, schema), [])

    def test_sprints_follow_the_configured_start_and_length(self):
        # SPEC: AC-PER-01
        events = [deploy(f"v{i}", f"2026-12-{i:02d}T09:00:00Z") for i in range(1, 16)]
        config = m.merge(m.DEFAULT_CONFIG, {"sprints": {"start": "2026-12-03", "length_days": 7}})
        readings, _ = m.compute(as_map(events), config, OK_SOURCES[:1], AS_OF)
        sprints = sorted({r["period"] for r in readings if r["period"].startswith("sprint-")})
        self.assertEqual(sprints, ["sprint-2026-11-26", "sprint-2026-12-03", "sprint-2026-12-10"])

    def test_init_sets_the_sprints(self):
        # SPEC: AC-PER-01
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = m.main(["--root", str(repo.path), "init", "--sprint-start", "2026-01-07", "--sprint-days", "21"])
            config = json.loads((repo.path / "measures" / "config.json").read_text(encoding="utf-8"))
            self.assertEqual(code, 0)
            self.assertEqual(config["sprints"], {"start": "2026-01-07", "length_days": 21})
            with redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit):
                m.main(["--root", str(repo.path), "init", "--force", "--sprint-start", "7 January"])


class FailedChecksAsFailures(unittest.TestCase):
    def test_a_release_past_a_failed_check_failed_and_recovered_at_the_next_passing_one(self):
        # SPEC: AC-CFR-05, AC-RT-04
        deployments = [{"ref": f"v{i}", "at": m.parse_time(f"2026-12-0{i}T12:00:00Z")} for i in range(1, 6)]
        events = as_map([deploy(d["ref"], m.fmt_time(d["at"])) for d in deployments])
        for ref, kind in (("v1", "passed"), ("v2", "failed"), ("v3", "failed"), ("v4", "passed"), ("v5", "failed")):
            check = m.check_event(ref, m.parse_time(events[f"deploy:{ref}"]["at"]), kind, "github")
            events[check["id"]] = check
        found = m.failures_from_checks(events, deployments)
        failed = sorted(e["links"][0] for e in found if e["type"] == "failure.attributed")
        self.assertEqual(failed, ["v2", "v3", "v5"])
        recovered = {e["links"][0]: e["at"] for e in found if e["type"] == "failure.recovered"}
        self.assertEqual(recovered, {"v2": "2026-12-04T12:00:00Z", "v3": "2026-12-04T12:00:00Z"})
        events.update(as_map(found))
        readings, quality = m.compute(events, m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        cfr = reading(readings, "change-failure-rate", "rolling-30d")
        self.assertEqual((cfr["numerator"], cfr["denominator"], cfr["value"]), (3, 5, 60.0))
        self.assertEqual(quality["failures_unrecovered"], 1)
        rt = reading(readings, "failed-deployment-recovery-time", "rolling-30d")
        self.assertEqual((rt["n"], rt["status"]), (2, "insufficient_evidence"))
        schema = m.load_schema()
        for event in found:
            self.assertEqual(m.validate(event, {"$ref": "#/$defs/event"}, schema), [])


class PullRequestsAsWorkItems(unittest.TestCase):
    def test_each_pull_request_is_a_work_item_started_at_its_first_commit_and_done_at_merge(self):
        # SPEC: AC-PR-01
        pulls = [
            {"number": 41, "title": "Client name here", "body": "Private notes", "created_at": "2026-12-02T10:00:00Z",
             "updated_at": "2026-12-03T10:00:00Z", "merged_at": "2026-12-03T09:00:00Z"},
            {"number": 42, "created_at": "2026-12-04T10:00:00Z", "updated_at": "2026-12-05T10:00:00Z",
             "merged_at": None, "closed_at": "2026-12-05T10:00:00Z"},
            {"number": 7, "created_at": "2025-01-01T10:00:00Z", "updated_at": "2025-01-02T10:00:00Z",
             "merged_at": "2025-01-02T10:00:00Z"},
        ]
        firsts = {41: "2026-12-01T15:00:00Z", 42: "2026-12-04T11:00:00Z"}
        calls = []

        def http(method, path, body):
            calls.append(path)
            if "/commits" in path:
                number = int(path.split("/pulls/")[1].split("/")[0])
                return [{"commit": {"author": {"date": firsts[number]}, "message": "secret"}}]
            return pulls if "page=1" in path else []
        config = m.merge(m.DEFAULT_CONFIG, {"work_items": {"source": "pull_requests", "repository": "example/shop"}})
        os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"
        try:
            found = {(e["ref"], e["type"]): e for e in m.GitHubPullsAdapter(http, config, "example/shop").work_item_events(None)}
        finally:
            os.environ.pop("SLOOP_MEASURES_NOW", None)
        self.assertEqual(found[("GH-41", "work_item.started")]["at"], "2026-12-01T15:00:00Z")
        self.assertEqual(found[("GH-41", "work_item.done")]["at"], "2026-12-03T09:00:00Z")
        self.assertEqual(found[("GH-42", "work_item.started")]["at"], "2026-12-04T10:00:00Z")
        self.assertNotIn(("GH-42", "work_item.done"), found)  # closed without merging
        self.assertFalse(any(ref == "GH-7" for ref, _ in found))  # outside the lookback
        text = json.dumps(list(found.values()))
        self.assertNotIn("Client name here", text)
        self.assertNotIn("secret", text)
        # A squash merge's subject names the pull request, which carries the work item.
        self.assertEqual(m.key_reader(config)("Add the export (#41)"), {"GH-41"})


class PublishedReleases(unittest.TestCase):
    def test_published_releases_mark_a_stop_point_and_drafts_do_not(self):
        # SPEC: AC-SRC-04
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            repo.commit("start", "2026-12-01T08:00:00Z")
            repo.tag("v1", "2026-12-01T09:00:00Z")
            sha = repo.commit("add the export", "2026-12-02T08:00:00Z")
            repo.tag("v2", "2026-12-02T09:00:00Z")
            repo.tag("v3", "2026-12-02T09:30:00Z")
            releases = [
                {"tag_name": "v2", "published_at": "2026-12-03T09:00:00Z", "draft": False, "prerelease": False},
                {"tag_name": "v3", "published_at": "2026-12-03T10:00:00Z", "draft": False, "prerelease": True},
                {"tag_name": "v4", "published_at": None, "draft": True, "prerelease": False},
                {"tag_name": "v1", "published_at": "2026-12-01T10:00:00Z", "draft": False, "prerelease": False},
            ]
            found = m.published_releases(repo.path, lambda method, path, body: releases if "page=1" in path else [],
                                         "example/shop", "v*")
        self.assertEqual(sorted((r["ref"], m.fmt_time(r["at"])) for r in found),
                         [("v1", "2026-12-01T10:00:00Z"), ("v2", "2026-12-03T09:00:00Z")])
        self.assertEqual(next(r["sha"] for r in found if r["ref"] == "v2"), sha)

    def test_a_collection_from_published_releases_writes_valid_events(self):
        # SPEC: AC-SRC-04
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            for day in range(1, 4):
                repo.commit(f"change {day}", f"2026-12-0{day}T08:00:00Z")
                repo.tag(f"v{day}", f"2026-12-0{day}T09:00:00Z")
            repo.config(stages={"customer": {"source": "releases", "tag_pattern": "v*", "repository": "o/r"}})
            releases = [{"tag_name": f"v{day}", "published_at": f"2026-12-0{day}T10:00:00Z",
                         "draft": False, "prerelease": False} for day in range(1, 4)]
            os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"
            try:
                result = m.collect(repo.path, checks_http=lambda method, path, body:
                                   releases if "/releases" in path and "page=1" in path else [])
            finally:
                os.environ.pop("SLOOP_MEASURES_NOW", None)
            m.write_events(repo.path, result["events"])
            m.write_document(repo.path, result["document"])
            self.assertEqual(m.validate_all(repo.path), [])
        customer = [e for e in result["events"].values() if e["type"] == "customer.released"]
        self.assertEqual((len(customer), {e["source"] for e in customer}), (3, {"github"}))


class ObligationsFromChecks(unittest.TestCase):
    def test_each_named_check_is_an_obligation_discharged_when_it_passed(self):
        # SPEC: AC-OB-03
        outcomes = {"specs": "passed", "test": "failed", "analyse (python)": "passed"}
        deployment = {"ref": "v1", "at": m.parse_time("2026-12-01T12:00:00Z")}
        names = ["specs", "test", "analyse (python)", "licences"]
        found = {e["ref"]: e["type"] for e in m.obligations_from_outcomes(deployment, names, outcomes)}
        self.assertEqual(found, {"specs": "obligation.discharged", "test": "obligation.outstanding",
                                 "analyse-python": "obligation.discharged", "licences": "obligation.outstanding"})
        self.assertEqual(m.obligations_from_outcomes(deployment, names, {"specs": "pending"}), [])
        events = as_map(m.obligations_from_outcomes(deployment, names, outcomes))
        events.update(as_map([deploy("v1", "2026-12-01T12:00:00Z")]))
        readings, _ = m.compute(events, m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        r = reading(readings, "obligations-discharged", "sprint-2026-11-30")
        self.assertEqual((r["numerator"], r["denominator"]), (2, 4))

    def test_obligation_checks_need_a_check_source(self):
        # SPEC: AC-OB-03
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            repo.commit("start", "2026-12-01T08:00:00Z")
            repo.tag("v1", "2026-12-01T09:00:00Z")
            repo.config(obligations={"source": "checks", "names": ["specs"]})
            result = m.collect(repo.path)
        state = next(s for s in result["document"]["sources"] if s["id"] == "obligations")
        self.assertEqual(state["status"], "not_configured")


sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dashboard as dash  # noqa: E402


def dashboard_document(months: list[str], sprints: list[str]) -> dict:
    readings = []
    for definition in m.DEFINITIONS:
        for period in ["rolling-30d", "rolling-90d", *months, *sprints]:
            r = {"measure": definition["id"], "definition_version": definition["version"], "period": period,
                 "value": 2.0, "n": 6, "status": "ok"}
            if definition["measure_kind"] == "time":
                r["aggregates"] = {"median": 2.0, "p85": 3.0}
            readings.append(r)
    return {"schema_version": m.SCHEMA_VERSION, "generated_at": "2026-12-16T00:00:00Z", "as_of": "2026-12-16",
            "generator": {"name": "sloop-measures", "version": m.GENERATOR_VERSION},
            "sources": [{"id": "deployments", "adapter": "tags", "status": "ok", "last_sync": "2026-12-16T00:00:00Z"}],
            "definitions": [{k: v for k, v in d.items() if k != "requires"} for d in m.DEFINITIONS],
            "readings": readings, "quality": {"deployments": 6, "deployments_without_work_items": 0.0,
                                              "work_items_without_start": None, "failures_attributed": 0}}


class TicketAddress(unittest.TestCase):
    """measures.json says where a ticket is opened, as the team set it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Repo(Path(self.tmp.name))
        self.repo.commit("PAY-1 change", "2026-12-01T10:00:00Z")
        self.repo.tag("v1", "2026-12-01T12:00:00Z")
        self.saved = {k: os.environ.pop(k, None) for k in ("GITHUB_SERVER_URL", "GITHUB_REPOSITORY", "JIRA_BASE_URL")}
        os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"

    def tearDown(self):
        os.environ.pop("SLOOP_MEASURES_NOW", None)
        for key, value in self.saved.items():
            os.environ.pop(key, None)
            if value is not None:
                os.environ[key] = value
        self.tmp.cleanup()

    @staticmethod
    def offline(method, path, body):
        raise m.SourceError("failed", "offline in tests")

    def document(self, **work_items):
        self.repo.config(work_items=work_items)
        return m.collect(self.repo.path, http=self.offline)["document"]

    def test_a_set_address_is_written_as_given(self):
        # SPEC: AC-TRACK-01
        url = "https://acme.atlassian.net/browse/{key}"
        document = self.document(source="jira", project_keys=["PAY"], browse_url=url)
        self.assertEqual(document["tracker"], {"source": "jira", "browse_url": url})
        self.assertEqual(document["schema_version"], m.SCHEMA_VERSION)
        self.assertEqual(list(document).index("tracker"), list(document).index("sources") + 1)

    def test_no_address_is_taken_from_the_environment(self):
        # SPEC: AC-TRACK-02
        os.environ["JIRA_BASE_URL"] = "https://internal.example.net"
        document = self.document(source="jira", project_keys=["PAY"])
        self.assertEqual(document["tracker"], {"source": "jira"})
        self.assertNotIn("internal.example.net", json.dumps(document))
        self.assertEqual(self.document(source="linear-like")["tracker"], {"source": "linear-like"})

    def test_github_sources_derive_their_address(self):
        # SPEC: AC-TRACK-03
        run(self.repo.path, "git", "remote", "add", "origin", "https://github.com/acme/app.git")
        self.assertEqual(self.document(source="github")["tracker"],
                         {"source": "github", "browse_url": "https://github.com/acme/app/issues/{number}"})
        self.assertEqual(self.document(source="pull_requests")["tracker"],
                         {"source": "pull_requests", "browse_url": "https://github.com/acme/app/pull/{number}"})
        self.assertEqual(self.document(source="github", repository="acme/stories")["tracker"]["browse_url"],
                         "https://github.com/acme/stories/issues/{number}")
        os.environ["GITHUB_SERVER_URL"] = "https://git.acme.example/"
        self.assertEqual(self.document(source="pull_requests")["tracker"]["browse_url"],
                         "https://git.acme.example/acme/app/pull/{number}")
        # A team's own setting wins over the derived address.
        override = "https://issues.acme.example/{number}"
        self.assertEqual(self.document(source="github", browse_url=override)["tracker"]["browse_url"], override)

    def test_a_malformed_address_fails_configuration_validation(self):
        # SPEC: AC-TRACK-04
        for bad in ("http://acme.atlassian.net/browse/{key}", "https://acme.atlassian.net/browse/",
                    "https://acme.atlassian.net/{key}/{number}", "https://acme.example/browse /{key}"):
            errors = m.config_errors(m.merge(m.DEFAULT_CONFIG, {"work_items": {"browse_url": bad}}))
            self.assertEqual(len(errors), 1, bad)
            self.assertIn("work_items.browse_url", errors[0])
        good = m.merge(m.DEFAULT_CONFIG, {"work_items": {"browse_url": "https://acme.example/i/{number}"}})
        self.assertEqual(m.config_errors(good), [])
        with self.assertRaises(SystemExit) as refused:
            with redirect_stdout(io.StringIO()):
                m.main(["--root", str(self.repo.path), "--local", "init", "--work-items", "jira",
                        "--jira-project", "PAY", "--browse-url", "https://acme.example/browse/"])
        self.assertIn("work_items.browse_url", str(refused.exception))
        # A malformed setting already in the file is reported by validate and never written out.
        with redirect_stderr(io.StringIO()):
            document = self.document(source="jira", browse_url="acme.example/{key}")
        self.assertEqual(document["tracker"], {"source": "jira"})
        m.write_document(self.repo.path, document)
        errors = m.validate_all(self.repo.path)
        self.assertTrue(any("work_items.browse_url" in e for e in errors), errors)

    def test_no_tracker_means_no_block(self):
        # SPEC: AC-TRACK-05
        self.assertNotIn("tracker", self.document(source="none"))

    def test_validate_reads_old_and_new_documents(self):
        # SPEC: AC-TRACK-06
        schema = m.load_schema()
        document = self.document(source="jira", browse_url="https://acme.atlassian.net/browse/{key}")
        self.assertEqual(m.validate(document, schema, schema), [])
        bare = dict(document, tracker={"source": "jira"})
        self.assertEqual(m.validate(bare, schema, schema), [])
        old = {k: v for k, v in document.items() if k != "tracker"}
        old["schema_version"] = "1.5.0"
        self.assertEqual(m.validate(old, schema, schema), [])
        for bad in ("http://acme.example/{key}", "https://acme.example/browse/", "https://a b/{key}"):
            self.assertTrue(m.validate(dict(document, tracker={"source": "jira", "browse_url": bad}), schema, schema), bad)
        extra = dict(document, tracker={"source": "jira", "title": "Client"})
        self.assertTrue(m.validate(extra, schema, schema))
        # The command applies the same rule, a second placeholder included.
        twice = dict(document, tracker={"source": "jira", "browse_url": "https://a.example/{key}/{number}"})
        m.write_document(self.repo.path, twice)
        self.assertTrue(any("tracker.browse_url" in e for e in m.validate_all(self.repo.path)))
        m.write_document(self.repo.path, document)
        self.assertEqual(m.validate_all(self.repo.path), [])

    def test_no_event_holds_an_address(self):
        # SPEC: AC-TRACK-07
        url = "https://acme.atlassian.net/browse/{key}"
        http, _ = JiraAdapterClock().fake([{"created": "2026-12-02T09:00:00.000+0000",
                                            "items": [{"field": "status", "to": "3"}]}])
        jira = m.merge(JIRA_CONFIG, {"work_items": {"browse_url": url}})
        events = m.JiraAdapter(http, jira).work_item_events(None)
        issues, _ = GitHubIssuesClock().fake(
            [{"number": 12, "state": "closed", "state_reason": "completed", "labels": [],
              "html_url": "https://github.com/example/shop/issues/12"}],
            {12: [{"event": "closed", "state_reason": "completed", "created_at": "2026-12-05T09:00:00Z"}]})
        events += m.GitHubIssuesAdapter(issues, GITHUB_CONFIG, "example/shop", {}).work_item_events(None)

        def pulls(method, path, body):
            if "/commits" in path:
                return [{"commit": {"author": {"date": "2026-12-01T09:00:00Z"}}}]
            return [{"number": 41, "created_at": "2026-12-02T10:00:00Z", "updated_at": "2026-12-03T10:00:00Z",
                     "merged_at": "2026-12-03T09:00:00Z", "html_url": "https://github.com/example/shop/pull/41"}
                    ] if "page=1" in path else []
        pr_config = m.merge(m.DEFAULT_CONFIG, {"work_items": {"source": "pull_requests"}})
        events += m.GitHubPullsAdapter(pulls, pr_config, "example/shop").work_item_events(None)
        self.assertTrue(events)
        self.assertNotIn("://", json.dumps(events))
        self.repo.config(work_items={"source": "jira", "project_keys": ["PAY"], "browse_url": url})
        result = m.collect(self.repo.path, http=self.offline)
        self.assertNotIn("://", json.dumps(list(result["events"].values())))


class Dashboard(unittest.TestCase):
    EVENTS = [deploy(f"v{i}", f"2026-12-{i:02d}T12:00:00Z") for i in range(1, 7)] + [
        {"id": "step:1", "type": "loop.step", "at": "2026-12-02T09:00:00Z", "source": "recorded",
         "ref": "<b>042</b>", "kind": "scope", "links": []},
        {"id": "step:2", "type": "loop.step", "at": "2026-12-02T15:00:00Z", "source": "recorded",
         "ref": "<b>042</b>", "kind": "release", "links": []},
    ]

    def test_every_item_is_drawn_and_nothing_is_loaded_from_elsewhere(self):
        # SPEC: AC-DASH-01
        page = dash.render(dashboard_document(["2026-12"], ["sprint-2026-11-16", "sprint-2026-11-30", "sprint-2026-12-14"]), self.EVENTS)
        for definition in m.DEFINITIONS:
            self.assertIn(f'id="m-{definition["id"]}"', page)
        for heading in ("Stories", "Development", "Production", "Version", "Customer", "Where a change waits",
                        "S Loop runs", "Sources", "Data quality"):
            self.assertIn(heading, page)
        for outside in ("<script", "<link", "@import", "src=", "url("):
            self.assertNotIn(outside, page)

    def test_trends_are_by_sprint_with_units_and_axes_that_suit_the_values(self):
        # SPEC: AC-DASH-02
        document = dashboard_document(["2026-10", "2026-11", "2026-12"], ["sprint-2026-11-30", "sprint-2026-12-14"])
        for r in document["readings"]:
            if r["measure"] == "change-lead-time":  # a quarter of an hour: shown in minutes
                r.update(value=0.25, aggregates={"median": 0.25, "p85": 0.5})
            if r["measure"] == "cycle-time":  # three days
                r.update(value=3.0, aggregates={"median": 3.0, "p85": 3.5})
            if r["measure"] == "change-failure-rate":
                r.update(value=90.0)
        page = dash.render(document, self.EVENTS)
        self.assertIn("Cycle time by sprint", page)
        self.assertNotIn("by month", page)
        self.assertNotIn("by week", page)
        lead = page[page.index('id="m-change-lead-time"'):page.index('id="m-time-to-version"')]
        self.assertIn(">15 min<", lead)
        self.assertIn('class="axis">minutes, median</text>', lead)
        self.assertIn(">20</text>", lead)  # the readings are 15 minutes, so the axis tops at 20
        cycle = page[page.index('id="m-cycle-time"'):page.index('id="m-change-lead-time"')]
        self.assertIn(">3 d<", cycle)
        self.assertIn('class="axis">days, median</text>', cycle)
        self.assertIn(">3</text>", cycle)  # readings of 3 days make an axis of 3, the 85th percentile drawn along its top
        cfr = page[page.index('id="m-change-failure-rate"'):page.index('id="m-rework-rate"')]
        self.assertIn('class="axis">% of deployments</text>', cfr)
        self.assertIn(">100</text>", cfr)  # 90% rounds up to 100, never past it
        self.assertEqual([dash.nice_top(v) for v in (0.3, 7, 12, 2.4, 0, 34)], [0.3, 8, 20, 3, 1.0, 40])
        self.assertEqual(dash.sprint_of("2026-12-20T00:00:00Z", ["sprint-2026-11-30", "sprint-2026-12-14"]), "sprint-2026-12-14")
        self.assertIsNone(dash.sprint_of("2026-11-20T00:00:00Z", ["sprint-2026-11-30", "sprint-2026-12-14"]))

    def test_too_little_evidence_is_an_open_marker_and_no_source_draws_no_trend(self):
        # SPEC: AC-DASH-03
        document = dashboard_document([], ["sprint-2026-11-30", "sprint-2026-12-14"])
        for r in document["readings"]:
            if r["measure"] == "rework-rate" and r["period"] == "sprint-2026-11-30":
                r.update(value=None, n=2, status="insufficient_evidence")
            if r["measure"] == "obligations-discharged":
                r.update(value=None, n=0, status="no_source")
        page = dash.render(document, self.EVENTS)
        card = page[page.index('id="m-rework-rate"'):page.index('id="m-releases-past-failed-check"')]
        self.assertEqual(card.count('class="gap"'), 1)
        self.assertIn("<td>insufficient evidence</td>", card)
        self.assertNotIn("<td>0</td><td>2</td>", card)
        none = page[page.index('id="m-obligations-discharged"'):]
        self.assertIn("No source set up", none)
        self.assertNotIn("<svg", none[:none.index("</article>")])

    def test_every_chart_has_a_label_and_a_table(self):
        # SPEC: AC-DASH-04
        page = dash.render(dashboard_document([], ["sprint-2026-11-30", "sprint-2026-12-14"]), self.EVENTS)
        charts = page.count("<svg ")
        self.assertEqual(charts, page.count('role="img" aria-label="'))
        # One table each, except that the three stop points share one and the runs chart sits beside the runs table.
        self.assertEqual(page.count("<details>"), charts - 3)
        self.assertIn("Median time to each stop point by sprint, as a table", page)

    def test_markup_in_a_record_is_shown_as_text(self):
        # SPEC: AC-DASH-05
        page = dash.render(dashboard_document([], ["sprint-2026-12-14"]), self.EVENTS)
        self.assertNotIn("<b>042</b>", page)
        self.assertIn("&lt;b&gt;042&lt;/b&gt;", page)


# --------------------------------------------------------------------------
# The record of each run: claims, live steps, withdrawals, the data's age and
# the store on a branch of its own (S Loop 2.10.0)


def attempt(where: Path, *args: str) -> tuple[int, str]:
    """Run a command that may be refused, and return its exit code and output."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = m.main(["--root", str(where), *args])
        except SystemExit as exit_:
            code = exit_.code if isinstance(exit_.code, int) else 2
    return code, out.getvalue() + err.getvalue()


def remote_events(remote: Path, branch: str = "main") -> list[dict]:
    names = run(remote, "git", "ls-tree", "--name-only", f"{branch}:measures/events").split()
    lines = "".join(run(remote, "git", "show", f"{branch}:measures/events/{n}") for n in names if n.endswith(".jsonl"))
    return [json.loads(line) for line in lines.splitlines() if line.strip()]


class RunRecord(StoreCase):
    def test_identifiers_are_claimed_at_scope_and_a_clash_names_the_run_holding_them(self):
        # SPEC: AC-CLAIM-01
        self.cli(self.alice.path, "record-step", "--change", "070", "--step", "scope", "--from-branch", "run-a",
                 "--claim", "REQ-045", "--claim", "T-12", "--claim", "v2.10.0")
        scope = next(e for e in remote_events(self.remote) if e["type"] == "loop.step")
        self.assertEqual((scope["claims"], scope["branch"]), (["REQ-045", "T-12", "v2.10.0"], "run-a"))

        code, output = attempt(self.bob, "record-step", "--change", "070", "--step", "scope", "--from-branch", "run-b")
        self.assertEqual(code, 1, output)
        self.assertIn("run-a", output)
        code, output = attempt(self.bob, "record-step", "--change", "071", "--step", "scope", "--from-branch", "run-b",
                               "--claim", "REQ-045")
        self.assertEqual(code, 1, output)
        self.assertIn("REQ-045", output)
        self.assertIn("change 070", output)
        self.assertIn("run-a", output)
        self.assertEqual(len([e for e in remote_events(self.remote) if e["type"] == "loop.step"]), 1)

        # The same run may record its scope again; once its verdict is in, its claims are free.
        self.cli(self.alice.path, "record-step", "--change", "070", "--step", "verdict", "--from-branch", "run-a")
        code, output = attempt(self.bob, "record-step", "--change", "071", "--step", "scope", "--from-branch", "run-b",
                               "--claim", "REQ-045")
        self.assertEqual(code, 0, output)

    def test_steps_are_recorded_live_and_a_backfill_is_marked_with_its_reason(self):
        # SPEC: AC-LIVE-01
        self.cli(self.bob, "record-step", "--change", "072", "--step", "scope")
        live = next(e for e in remote_events(self.remote) if e["kind"] == "scope")
        self.assertEqual((live["at"], live["recorded_at"]), ("2026-12-16T00:00:00Z", "2026-12-16T00:00:00Z"))
        self.assertNotIn("backfilled", live)

        for refused in (["--at", "2026-12-15T09:00:00Z"],
                        ["--at", "2026-12-15T09:00:00Z", "--reason", "late after the merge"],
                        ["--at", "2026-12-16T01:00:00Z"]):
            code, output = attempt(self.bob, "record-step", "--change", "072", "--step", "build", *refused)
            self.assertNotEqual(code, 0, output)
        # Within five minutes of the recording is live, not a backfill.
        self.cli(self.bob, "record-step", "--change", "072", "--step", "specify", "--at", "2026-12-15T23:57:00Z")
        self.cli(self.bob, "record-step", "--change", "072", "--step", "build", "--at", "2026-12-15T09:00:00Z",
                 "--reason", "missed-at-merge")
        steps = {e["kind"]: e for e in remote_events(self.remote) if e["type"] == "loop.step"}
        self.assertNotIn("backfilled", steps["specify"])
        build = steps["build"]
        self.assertEqual((build["at"], build["recorded_at"], build["backfilled"], build["reason"]),
                         ("2026-12-15T09:00:00Z", "2026-12-16T00:00:00Z", True, "missed-at-merge"))
        self.cli(self.alice.path, "collect")
        self.assertIn("S Loop run 072: 3 steps, 0 fixes, last step scope", self.cli(self.bob, "status"))
        self.assertIn("1 backfilled", self.cli(self.bob, "status"))
        self.assertEqual(self.cli(self.alice.path, "validate").strip().splitlines()[-1], "Valid.")

    def test_a_wrong_event_is_withdrawn_and_no_reading_counts_it(self):
        # SPEC: AC-WD-01
        self.cli(self.bob, "record-failure", "--deployment", "v6", "--kind", "rollback", "--ref", "OPS-9",
                 "--at", "2026-12-06T13:00:00Z")
        self.cli(self.alice.path, "collect")
        cfr = reading(json.loads(self.remote_file("measures/measures.json"))["readings"], "change-failure-rate", "rolling-30d")
        self.assertEqual(cfr["numerator"], 1)
        for step in ("scope", "build", "review"):
            self.cli(self.bob, "record-step", "--change", "073", "--step", step)
        build = next(e for e in remote_events(self.remote) if e.get("kind") == "build")

        self.cli(self.bob, "record-step", "--withdraw", build["id"], "--reason", "wrong-change-number")
        self.cli(self.bob, "record-step", "--withdraw", "failure:rollback:OPS-9", "--reason", "not-a-failure")
        self.cli(self.alice.path, "collect")
        events = remote_events(self.remote)
        ids = [e["id"] for e in events]
        self.assertIn(build["id"], ids)  # kept in the record
        withdrawal = next(e for e in events if e["type"] == "event.withdrawn" and e["ref"] == build["id"])
        self.assertEqual(withdrawal["reason"], "wrong-change-number")
        cfr = reading(json.loads(self.remote_file("measures/measures.json"))["readings"], "change-failure-rate", "rolling-30d")
        self.assertEqual(cfr["numerator"], 0)
        self.assertIn("S Loop run 073: 2 steps", self.cli(self.bob, "status"))

        for unknown in ("step:999:scope:2026-12-16T00:00:00Z", withdrawal["id"], "deploy:v1"):
            code, output = attempt(self.bob, "record-step", "--withdraw", unknown, "--reason", "test")
            self.assertEqual(code, 1, (unknown, output))
        self.assertEqual(self.cli(self.alice.path, "validate").strip().splitlines()[-1], "Valid.")

    def test_status_says_how_old_the_readings_are_and_which_runs_wait_for_a_verdict(self):
        # SPEC: AC-AGE-01
        self.cli(self.alice.path, "collect")
        self.cli(self.bob, "record-step", "--change", "074", "--step", "scope")
        self.cli(self.bob, "record-step", "--change", "074", "--step", "release", "--link", "v6")
        today = self.cli(self.bob, "status")
        self.assertIn("Last collected 2026-12-16T00:00:00Z", today)
        self.assertNotIn("Stale:", today)
        os.environ["SLOOP_MEASURES_NOW"] = "2026-12-19T06:00:00Z"
        later = self.cli(self.bob, "status")
        self.assertIn("Stale: the readings were last collected 3 days ago", later)
        self.assertIn("Released with no verdict: run 074, released 2026-12-16T00:00:00Z, waiting 3 days", later)
        # A collection on a new day rewrites the file, so its time is the last collection's.
        self.cli(self.alice.path, "collect")
        self.assertNotIn("Stale:", self.cli(self.bob, "status"))

    def test_a_released_run_has_a_verdict_due_and_verdicts_fails_once_it_is_overdue(self):
        # SPEC: AC-VERDICT-01
        self.cli(self.alice.path, "collect")
        self.assertIn("No run is waiting for a verdict.", self.cli(self.bob, "verdicts"))
        self.cli(self.bob, "record-step", "--change", "076", "--step", "scope")
        released = self.cli(self.bob, "record-step", "--change", "076", "--step", "release", "--link", "v6")
        self.assertIn("record its verdict by 2026-12-17T00:00:00Z", released)
        # A run whose signal is read later names the day; it may not be before the release or on another step.
        self.cli(self.bob, "record-step", "--change", "077", "--step", "scope")
        self.cli(self.bob, "record-step", "--change", "077", "--step", "release", "--link", "v6",
                 "--verdict-due", "2026-12-23")
        for refused in (["--step", "release", "--verdict-due", "2026-12-15"],
                        ["--step", "release", "--verdict-due", "next-week"],
                        ["--step", "build", "--verdict-due", "2026-12-23"]):
            code, output = attempt(self.bob, "record-step", "--change", "078", *refused)
            self.assertEqual(code, 2, (refused, output))

        code, output = attempt(self.bob, "verdicts")
        self.assertEqual(code, 0, output)
        self.assertIn("Run 076: released 2026-12-16T00:00:00Z with no verdict; due by 2026-12-17T00:00:00Z.", output)
        self.assertIn("Run 077: released 2026-12-16T00:00:00Z with no verdict; due by 2026-12-24T00:00:00Z.", output)

        # Planted: two days on, run 076 has no verdict, so the check fails and status says so.
        os.environ["SLOOP_MEASURES_NOW"] = "2026-12-18T00:00:00Z"
        code, output = attempt(self.bob, "verdicts")
        self.assertEqual(code, 1, output)
        self.assertIn("Run 076: released 2026-12-16T00:00:00Z with no verdict; overdue since 2026-12-17T00:00:00Z.",
                      output)
        self.assertIn("Run 077: released 2026-12-16T00:00:00Z with no verdict; due by", output)
        self.assertIn("run 076, released 2026-12-16T00:00:00Z, waiting 2 days; overdue since", self.cli(self.bob, "status"))

        self.cli(self.bob, "record-step", "--change", "076", "--step", "verdict")
        code, output = attempt(self.bob, "verdicts")
        self.assertEqual(code, 0, output)
        self.assertNotIn("Run 076", output)
        self.assertEqual(self.cli(self.alice.path, "validate").strip().splitlines()[-1], "Valid.")

    def land(self, path: str, at: str) -> None:
        """Merge a branch that adds one change record, as a pull request does."""
        run(self.alice.path, "git", "checkout", "--quiet", "-b", "work")
        (self.alice.path / path).parent.mkdir(parents=True, exist_ok=True)
        (self.alice.path / path).write_text("# A change\n", encoding="utf-8")
        run(self.alice.path, "git", "add", path)
        self.alice.commit("a change", "2026-12-10T08:00:00Z")
        run(self.alice.path, "git", "checkout", "--quiet", "main")
        run(self.alice.path, "git", "merge", "--quiet", "--no-ff", "-m", "Merge pull request", "work", when=at)
        run(self.alice.path, "git", "branch", "--quiet", "-D", "work")
        run(self.alice.path, "git", "push", "--quiet", "origin", "main")

    def test_a_change_that_landed_and_recorded_no_step_is_overdue_too(self):
        # SPEC: AC-VERDICT-02
        self.cli(self.alice.path, "init", "--run-records", "changes/{change}-*.md")
        self.cli(self.alice.path, "collect")
        self.land("changes/080-silent.md", "2026-12-15T12:00:00Z")
        self.land("changes/README.md", "2026-12-10T12:00:00Z")
        self.land("changes/081-recorded.md", "2026-12-15T12:00:00Z")
        self.land("changes/082-under-way.md", "2026-12-10T12:00:00Z")
        for step in ("scope", "release"):
            self.cli(self.bob, "record-step", "--change", "081", "--step", step)
        self.cli(self.bob, "record-step", "--change", "082", "--step", "scope")

        # Within its day the change is listed and nothing fails.
        code, output = attempt(self.bob, "verdicts")
        self.assertEqual(code, 0, output)
        self.assertIn("Change 080: its record landed 2026-12-15T12:00:00Z and no step of its run was recorded; "
                      "its verdict is due by 2026-12-16T12:00:00Z.", output)
        # A change whose steps are recorded is followed by them; its missing release is named, never called late.
        self.assertNotIn("Change 081", output)
        self.assertIn("Change 082: its record landed 2026-12-10T12:00:00Z and its run has no release step", output)
        self.assertNotIn("README", output)

        # Planted: the day passes, and the change nobody recorded fails the check and shows in status.
        os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T13:00:00Z"
        code, output = attempt(self.bob, "verdicts")
        self.assertEqual(code, 1, output)
        self.assertIn("Change 080: its record landed 2026-12-15T12:00:00Z and no step of its run was recorded; "
                      "its verdict is overdue since 2026-12-16T12:00:00Z.", output)
        self.assertIn("Change 080: its record landed", self.cli(self.bob, "status"))
        self.assertEqual(json.loads(self.cli(self.bob, "status", "--json"))["unrecorded_changes"]["080"]["landed"],
                         "2026-12-15T12:00:00Z")

        # Its release and verdict, recorded late and marked so, close it.
        for step in ("release", "verdict"):
            self.cli(self.bob, "record-step", "--change", "080", "--step", step, "--at", "2026-12-16T12:30:00Z",
                     "--reason", "never-recorded")
        code, output = attempt(self.bob, "verdicts")
        self.assertEqual(code, 0, output)
        self.assertNotIn("Change 080", output)

    def test_only_records_landed_since_the_day_named_are_looked_at(self):
        # SPEC: AC-VERDICT-03
        self.land("changes/010-old/proposal.md", "2026-12-08T12:00:00Z")
        self.land("changes/011-new/proposal.md", "2026-12-12T12:00:00Z")
        # A record renamed later keeps the day it landed; a file added to its folder does not land it again.
        self.land("changes/010-old/tasks.md", "2026-12-14T12:00:00Z")
        history, repo = "HEAD", self.alice.path

        def landed(runs: dict, **settings) -> dict:
            return m.landed_changes(repo, history, m.merge(m.DEFAULT_CONFIG, {"runs": runs, **settings}))
        records = {"records": "changes/{change}/"}
        both = {"010-old": "2026-12-08T12:00:00Z", "011-new": "2026-12-12T12:00:00Z"}
        self.assertEqual(landed({}), {})  # off until the team says where its records are
        self.assertEqual(landed(records), both)
        self.assertEqual(list(landed(records, measured_from="2026-12-10")), ["011-new"])
        self.assertEqual(landed({**records, "from": "2026-12-01"}, measured_from="2026-12-10"), both)
        for bad in ("changes/*.md", "/changes/{change}.md", "../{change}.md", "{change}/{change}.md", 7):
            errors = m.config_errors(m.merge(m.DEFAULT_CONFIG, {"runs": {"records": bad}}))
            self.assertEqual(len(errors), 1, bad)
            self.assertIn("runs.records", errors[0])
        errors = m.config_errors(m.merge(m.DEFAULT_CONFIG, {"runs": {"from": "last week"}}))
        self.assertEqual(len(errors), 1)
        self.assertIn("runs.from", errors[0])

    def test_init_keeps_the_store_on_a_branch_of_its_own_and_every_command_finds_it(self):
        # SPEC: AC-STORE-05
        main_before = run(self.remote, "git", "rev-parse", "main").strip()
        self.assertIn("Pushed to origin/measures", self.cli(self.alice.path, "init", "--tag-pattern", "v*"))
        self.assertIn("Pushed to origin/measures", self.cli(self.alice.path, "collect"))
        self.assertIn("Pushed to origin/measures", self.cli(self.bob, "record-step", "--change", "075", "--step", "scope"))
        self.assertIn("Read from origin/measures", self.cli(self.bob, "status"))
        self.assertEqual(run(self.remote, "git", "rev-parse", "main").strip(), main_before)
        config = json.loads(run(self.remote, "git", "show", "measures:measures/config.json"))
        self.assertEqual(config["store"]["branch"], "measures")
        # Asked for in so many words, the configuration is written for the default branch.
        self.assertIn("Wrote measures/config.json", self.cli(self.bob, "init", "--store-on-default-branch", "--force"))
        written = json.loads((self.bob / "measures" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(written["store"]["branch"], "")

    def test_in_a_pipeline_the_token_is_handed_to_git_and_stored_nowhere(self):
        # SPEC: AC-STORE-09
        # Found in the lab: a hardened checkout leaves no token on disk, so the job could not push the store.
        from unittest import mock
        self.assertEqual(m.git_credentials(), {})  # on a person's machine git is left as it is
        pipeline = {"GITHUB_ACTIONS": "true", "GITHUB_TOKEN": "s3cret-token", "JIRA_API_TOKEN": "jira-s3cret"}
        key = "http.https://github.com/.extraheader"
        with mock.patch.dict(os.environ, pipeline):
            header = m.git_credentials()
            n = int(os.environ.get("GIT_CONFIG_COUNT", "0") or 0)  # configuration already held there is kept
            self.assertEqual(header["GIT_CONFIG_COUNT"], str(n + 2))
            self.assertEqual((header[f"GIT_CONFIG_KEY_{n}"], header[f"GIT_CONFIG_VALUE_{n}"]), (key, ""))  # an older one is cleared
            self.assertEqual(header[f"GIT_CONFIG_KEY_{n + 1}"], key)
            secret = header[f"GIT_CONFIG_VALUE_{n + 1}"]
            self.assertTrue(secret.startswith("AUTHORIZATION: basic "))
            self.assertNotIn("s3cret-token", " ".join(header.values()))
            with mock.patch.dict(os.environ, {"GITHUB_SERVER_URL": "http://git.example"}):
                self.assertEqual(m.git_credentials(), {})  # never over a connection that is not encrypted
            calls = []
            real = subprocess.run

            def watched(command, *args, **kwargs):
                calls.append((command, kwargs.get("env")))
                return real(command, *args, **kwargs)
            with mock.patch.object(m.subprocess, "run", watched):
                output = self.cli(self.alice.path, "collect")
        self.assertIn("Pushed to origin/", output)
        started = [(c, env) for c, env in calls if c[0] == "git"]
        remote = [c for c, _ in started if {"fetch", "push", "ls-remote"} & set(c)]
        self.assertTrue(any("push" in c for c in remote) and any("fetch" in c for c in remote))
        for command, env in started:
            # SPEC: AC-SEC-03
            self.assertNotIn("extraheader", " ".join(command))  # nothing of the token on a command line
            self.assertNotIn(secret, command)
            self.assertIsNotNone(env, command)
            self.assertEqual(secret in env.values(), command in remote, command)
            self.assertFalse({"JIRA_API_TOKEN", "GITHUB_TOKEN"} & set(env), command)
        config = run(self.alice.path, "git", "config", "--list") + (self.alice.path / ".git" / "config").read_text()
        self.assertNotIn("extraheader", config.lower())

    def test_a_change_to_the_configuration_on_the_default_branch_reaches_the_store(self):
        # SPEC: AC-STORE-08
        # Found in the lab: the checks a release must pass were named in a reviewed change to the default
        # branch, and the store went on reading the copy it took on its first day.
        self.cli(self.alice.path, "--local", "init", "--tag-pattern", "v*")
        run(self.alice.path, "git", "add", "measures/config.json", ".gitignore")
        run(self.alice.path, "git", "commit", "--quiet", "-m", "measures configuration")
        run(self.alice.path, "git", "push", "--quiet", "origin", "main")
        self.cli(self.alice.path, "collect")
        stored = json.loads(run(self.remote, "git", "show", "measures:measures/config.json"))
        self.assertEqual(stored["checks"]["names"], [])
        path = self.alice.path / "measures" / "config.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        config["checks"]["names"] = ["test"]
        path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        run(self.alice.path, "git", "commit", "--quiet", "-am", "name the checks")
        run(self.alice.path, "git", "push", "--quiet", "origin", "main")
        self.cli(self.bob, "collect")  # from another clone, as the pipeline runs it
        stored = json.loads(run(self.remote, "git", "show", "measures:measures/config.json"))
        self.assertEqual(stored["checks"]["names"], ["test"])

    def test_the_nightly_page_is_written_into_the_store(self):
        # SPEC: AC-STORE-06
        self.cli(self.alice.path, "init", "--tag-pattern", "v*")
        self.cli(self.alice.path, "collect")
        self.assertIn("Pushed to origin/measures", self.cli(self.alice.path, "dashboard", "--store"))
        page = run(self.remote, "git", "show", "measures:measures/dashboard.html")
        self.assertIn("The ten measures", page)
        self.assertIn("Last collected", page)

    def test_a_store_on_the_default_branch_moves_to_a_branch_of_its_own(self):
        # SPEC: AC-STORE-07
        self.cli(self.alice.path, "collect")
        main_before = run(self.remote, "git", "rev-parse", "main").strip()
        self.assertIn("Pushed to origin/measures", self.cli(self.bob, "move-store"))
        self.assertEqual(run(self.remote, "git", "rev-parse", "main").strip(), main_before)
        moved = json.loads(run(self.remote, "git", "show", "measures:measures/measures.json"))
        self.assertEqual(moved["quality"]["deployments"], 6)
        config = json.loads(run(self.remote, "git", "show", "measures:measures/config.json"))
        self.assertEqual(config["store"]["branch"], "measures")
        self.assertIn("Read from origin/measures", self.cli(self.alice.path, "status"))
        code, output = attempt(self.bob, "move-store")
        self.assertEqual(code, 1, output)


class ValidateClashes(unittest.TestCase):
    def store(self, root: Path, *events: dict) -> None:
        folder = root / "measures" / "events"
        folder.mkdir(parents=True)
        (folder / "2026-12.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")

    def step(self, change: str, kind: str, at: str, branch: str, claims=()) -> dict:
        event = m.step_event(change, kind, m.parse_time(at), branch=branch, claims=list(claims))
        event["recorded_at"] = at
        return event

    def test_validate_fails_on_duplicates_and_clashing_runs(self):
        # SPEC: AC-FILE-04
        os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"
        self.addCleanup(os.environ.pop, "SLOOP_MEASURES_NOW", None)
        clean = [self.step("080", "scope", "2026-12-10T09:00:00Z", "run-a", ["REQ-1"]),
                 self.step("080", "build", "2026-12-10T12:00:00Z", "run-a"),
                 self.step("081", "scope", "2026-12-10T10:00:00Z", "run-b", ["REQ-2"])]
        planted = {
            "duplicate": clean + [clean[1]],
            "080": clean + [self.step("080", "build", "2026-12-10T13:00:00Z", "run-b")],
            "REQ-1": clean + [self.step("082", "scope", "2026-12-10T11:00:00Z", "run-c", ["REQ-1"])],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "clean"
            self.store(root, *clean)
            self.assertEqual(m.event_clashes(root), [])
            for word, events in planted.items():
                root = Path(tmp) / word
                self.store(root, *events)
                clashes = m.event_clashes(root)
                self.assertTrue(clashes and word in " ".join(clashes), (word, clashes))


class ReleaseWithoutVersion(StopPointsCase):
    def test_a_change_with_no_version_counts_towards_the_next_one(self):
        # SPEC: AC-TV-03
        stages = {"version": {"source": "tags", "tag_pattern": "v*"}}
        readings = []
        for record_the_release in (False, True):
            with tempfile.TemporaryDirectory() as tmp:
                repo = Repo(Path(tmp))
                self.history(repo)
                repo.commit("PAY-7 a small follow-up", "2026-12-07T10:00:00Z")  # merged with no version of its own
                if record_the_release:
                    folder = repo.path / "measures" / "events"
                    folder.mkdir(parents=True)
                    step = m.step_event("077", "release", m.parse_time("2026-12-07T10:00:00Z"), links=["PR-77"])
                    (folder / "2026-12.jsonl").write_text(json.dumps(step) + "\n", encoding="utf-8")
                repo.commit("PAY-8 the next change", "2026-12-08T08:00:00Z")
                repo.tag("v1.0.7", "2026-12-08T10:00:00Z")
                result = self.collect(repo, deployments={"tag_pattern": "v*"}, stages=stages)
            readings.append(reading(result["document"]["readings"], "time-to-version", "rolling-30d"))
            self.assertEqual(result["document"]["quality"]["versions"], 8)
        self.assertEqual(readings[0], readings[1])
        self.assertEqual(readings[1]["n"], 8)
        self.assertEqual(readings[1]["aggregates"]["p85"], m.percentile([2.0] * 6 + [2.0, 24.0], 0.85))


class DashboardAge(unittest.TestCase):
    def events(self) -> list[dict]:
        step = lambda change, kind, at, **extra: {"id": f"step:{change}:{kind}:{at}", "type": "loop.step", "at": at,
                                                  "source": "recorded", "ref": change, "kind": kind, "links": [], **extra}
        withdrawn = step("076", "scope", "2026-12-10T09:00:00Z")
        return [
            step("075", "scope", "2026-12-14T09:00:00Z"),
            step("075", "build", "2026-12-14T12:00:00Z", backfilled=True, reason="missed-at-merge",
                 recorded_at="2026-12-15T09:00:00Z"),
            step("075", "release", "2026-12-16T00:00:00Z"),
            withdrawn,
            {"id": f"withdrawn:{withdrawn['id']}", "type": "event.withdrawn", "at": "2026-12-11T09:00:00Z",
             "source": "recorded", "ref": withdrawn["id"], "reason": "wrong-change-number", "links": []},
        ]

    def test_the_page_says_its_age_and_shows_open_runs_backfills_and_no_withdrawn_step(self):
        # SPEC: AC-DASH-07
        document = dashboard_document([], ["sprint-2026-11-30", "sprint-2026-12-14"])
        fresh = dash.render(document, self.events(), now=datetime(2026, 12, 16, 6, tzinfo=timezone.utc))
        self.assertIn("Last collected 2026-12-16T00:00:00Z", fresh)
        self.assertNotIn('class="stale"', fresh)
        stale = dash.render(document, self.events(), now=datetime(2026, 12, 19, 6, tzinfo=timezone.utc))
        self.assertIn('class="stale"', stale)
        self.assertLess(stale.index('class="stale"'), stale.index("The stages a change passes through"))
        self.assertIn("3 days old", stale)
        runs = stale[stale.index("S Loop runs"):]
        self.assertIn("Released with no verdict", runs)
        self.assertIn("<td>075</td><td>12-16 00:00</td><td>3 days</td>", runs)
        self.assertIn("12-14 12:00 (backfilled)", runs)
        self.assertNotIn("076", stale)


class MeasuredFrom(unittest.TestCase):
    def events(self):
        commit = {"id": "commit:abc", "type": "change.committed", "at": "2026-12-08T09:00:00Z",
                  "source": "git", "ref": "abc", "links": ["v3"]}
        return [deploy("v1", "2026-12-02T09:00:00Z"), deploy("v2", "2026-12-05T09:00:00Z"),
                failure("incident", "#7", "2026-12-06T09:00:00Z", "v1"),
                commit, deploy("v3", "2026-12-10T09:00:00Z"), deploy("v4", "2026-12-12T09:00:00Z")]

    def test_nothing_before_the_day_is_read_except_clocks_that_stop_after_it(self):
        # SPEC: AC-PER-02
        config = m.merge(m.DEFAULT_CONFIG, {"measured_from": "2026-12-09"})
        readings, quality = m.compute(as_map(self.events()), config, OK_SOURCES[:1], AS_OF)
        whole, _ = m.compute(as_map(self.events()), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        self.assertEqual(reading(whole, "deployment-frequency", "rolling-30d")["n"], 4)
        self.assertEqual(reading(readings, "deployment-frequency", "rolling-30d")["n"], 2)
        self.assertEqual(reading(readings, "change-failure-rate", "rolling-30d")["numerator"], 0)
        self.assertEqual(quality["deployments"], 2)
        self.assertEqual(reading(readings, "change-lead-time", "rolling-30d")["n"], 1)
        sprints = sorted({r["period"] for r in readings if r["period"].startswith("sprint-")})
        self.assertEqual(sprints, ["sprint-2026-11-30", "sprint-2026-12-14"])
        later = m.merge(m.DEFAULT_CONFIG, {"measured_from": "2026-12-15"})
        readings, _ = m.compute(as_map(self.events()), later, OK_SOURCES[:1], AS_OF)
        self.assertEqual({r["period"] for r in readings if r["period"].startswith("sprint-")}, set())

    def test_a_day_not_written_as_a_date_is_named(self):
        # SPEC: AC-PER-02
        self.assertEqual(m.config_errors(m.merge(m.DEFAULT_CONFIG, {"measured_from": ""})), [])
        errors = m.config_errors(m.merge(m.DEFAULT_CONFIG, {"measured_from": "17 December"}))
        self.assertEqual(len(errors), 1)
        self.assertIn("measured_from", errors[0])

    def test_the_dashboard_counts_nothing_before_the_day(self):
        # SPEC: AC-PER-02, AC-DASH-08
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "events").mkdir()
            (folder / "measures.json").write_text("{}", encoding="utf-8")
            (folder / "events" / "2026-12.jsonl").write_text(
                "\n".join(json.dumps(e) for e in self.events()) + "\n", encoding="utf-8")
            _, events = dash.load(folder)
            self.assertEqual(len(events), 6)
            (folder / "config.json").write_text(json.dumps({"measured_from": "2026-12-09"}), encoding="utf-8")
            _, events = dash.load(folder)
            self.assertEqual([e["ref"] for e in events], ["v3", "v4"])


class ToDateReadings(unittest.TestCase):
    """A reading says how much of its period it covers, and one with too
    little evidence carries what is known so far, marked as to date."""

    NOW = datetime(2026, 12, 20, 18, tzinfo=timezone.utc)
    FROM = m.merge(m.DEFAULT_CONFIG, {"measured_from": "2026-12-17",
                                      "sprints": {"start": "2026-12-17", "length_days": 14}})

    def young(self):
        """22 deployments over the four days from 17 December."""
        return [deploy(f"v{i}", f"2026-12-{17 + i % 4:02d}T{8 + i // 4:02d}:00:00Z") for i in range(22)]

    def test_a_reading_says_what_part_of_its_period_it_covers(self):
        # SPEC: AC-TODATE-01
        readings, _ = m.compute(as_map(self.young()), self.FROM, OK_SOURCES[:1], self.NOW)
        sprint = reading(readings, "deployment-frequency", "sprint-2026-12-17")
        self.assertEqual(sprint["covered"], {"from": "2026-12-17", "to": "2026-12-20", "days": 4})
        self.assertIs(sprint["complete"], False)
        self.assertIs(reading(readings, "change-failure-rate", "rolling-30d")["complete"], False)
        later, _ = m.compute(as_map(self.young()), self.FROM, OK_SOURCES[:1], self.NOW.replace(hour=23))
        self.assertEqual(reading(later, "deployment-frequency", "sprint-2026-12-17")["covered"]["days"], 4)

    def test_an_ended_month_measured_from_its_start_is_complete(self):
        # SPEC: AC-TODATE-02
        events = [deploy("v0", "2026-10-20T00:00:00Z"), deploy("v1", "2026-11-10T00:00:00Z")]
        readings, _ = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        november = reading(readings, "deployment-frequency", "2026-11")
        self.assertIs(november["complete"], True)
        self.assertEqual(november["covered"], {"from": "2026-11-01", "to": "2026-11-30", "days": 30})
        self.assertIs(reading(readings, "deployment-frequency", "2026-10")["complete"], False)
        self.assertIs(reading(readings, "deployment-frequency", "2026-12")["complete"], False)

    def failing(self):
        """The young record with two failed deployments still open."""
        return self.young() + [failure("check", "v0", "2026-12-17T08:00:00Z", "v0"),
                               failure("check", "v1", "2026-12-18T08:00:00Z", "v1")]

    def test_deployment_frequency_is_read_from_the_first_day_and_marked_to_date(self):
        # SPEC: AC-TODATE-03, AC-DF-02
        readings, _ = m.compute(as_map(self.young()), self.FROM, OK_SOURCES[:1], self.NOW)
        r = reading(readings, "deployment-frequency", "rolling-30d")
        self.assertEqual((r["status"], r["n"], r["value"], r["complete"]), ("ok", 22, 77.0, False))
        self.assertEqual(r["covered"]["days"], 4)
        self.assertNotIn("to_date", r)

    def test_recovery_time_with_only_open_failures_carries_their_median_age(self):
        # SPEC: AC-TODATE-04
        as_of = datetime(2026, 12, 20, tzinfo=timezone.utc)
        events = [deploy("v1", "2026-12-18T18:00:00Z"), deploy("v2", "2026-12-19T14:00:00Z"),
                  failure("check", "v1", "2026-12-18T18:00:00Z", "v1"),
                  failure("check", "v2", "2026-12-19T14:00:00Z", "v2")]
        readings, _ = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], as_of)
        r = reading(readings, "failed-deployment-recovery-time", "rolling-30d")
        self.assertEqual((r["value"], r["status"], r["n"]), (None, "insufficient_evidence", 0))
        self.assertEqual(r["to_date"], {"value": 20.0, "n": 2, "open": 2, "basis": "median age of 2 still open"})
        with with_minimum("failed-deployment-recovery-time", 5):
            events.append(simple("failure.recovered", "recovered:v1", "2026-12-19T00:00:00Z", ["v1"], "recorded"))
            readings, _ = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], as_of)
        r = reading(readings, "failed-deployment-recovery-time", "rolling-30d")
        self.assertEqual(r["to_date"], {"value": 6.0, "n": 1, "basis": "median of 1 so far"})

    def test_a_rate_below_its_minimum_carries_the_percentage_so_far(self):
        # SPEC: AC-TODATE-05
        events = [deploy("v1", "2026-12-10T00:00:00Z"), deploy("v2", "2026-12-11T00:00:00Z"),
                  deploy("v3", "2026-12-12T00:00:00Z"),
                  failure("rollback", "a1", "2026-12-10T01:00:00Z", "v1"),
                  failure("rollback", "a2", "2026-12-11T01:00:00Z", "v2")]
        with with_minimum("change-failure-rate", 5):
            readings, _ = m.compute(as_map(events), m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        r = reading(readings, "change-failure-rate", "rolling-30d")
        self.assertEqual((r["value"], r["status"]), (None, "insufficient_evidence"))
        self.assertEqual(r["to_date"], {"value": 66.7, "n": 3, "numerator": 2, "denominator": 3,
                                        "basis": "2 of 3 so far"})

    def test_only_a_reading_with_too_little_evidence_carries_a_to_date_value(self):
        # SPEC: AC-TODATE-06
        readings, _ = m.compute(as_map(self.young()), self.FROM, OK_SOURCES[:1], self.NOW)
        for r in readings:
            if r["status"] != "insufficient_evidence":
                self.assertNotIn("to_date", r, (r["measure"], r["period"]))
        cycle = reading(readings, "cycle-time", "rolling-30d")
        self.assertEqual(cycle["status"], "no_source")
        quiet, _ = m.compute({}, m.DEFAULT_CONFIG, OK_SOURCES[:1], AS_OF)
        self.assertNotIn("to_date", reading(quiet, "failed-deployment-recovery-time", "rolling-30d"))

    def test_no_comparison_reads_a_to_date_value(self):
        # SPEC: AC-TODATE-07, AC-DASH-09
        readings, _ = m.compute(as_map(self.failing()), self.FROM, OK_SOURCES[:1], self.NOW)
        document = dashboard_document([], [])
        document["readings"] = readings
        page = dash.render(document, self.failing())
        at = page.index('id="m-failed-deployment-recovery-time"')
        card = page[at:page.index("<article", at)]
        self.assertIn('class="value todate">', card)
        self.assertIn("to date", card)
        self.assertIn("median age of 2 still open", card)
        self.assertNotIn("over 90 days", card)
        self.assertNotIn('class="dot"', card)  # nothing drawn on the trend from it
        at = page.index('id="m-change-failure-rate"')
        self.assertIn("Too soon to compare", page[at:page.index("<article", at)])
        quiet, _ = m.compute(as_map(self.young()), self.FROM, OK_SOURCES[:1], self.NOW)
        document["readings"] = quiet
        page = dash.render(document, self.young())
        at = page.index('id="m-failed-deployment-recovery-time"')
        self.assertIn("No failed deployment to recover from", page[at:page.index("<article", at)])
        for r in readings:
            if "to_date" in r:
                self.assertIsNone(r["value"])

    def test_validate_reads_old_and_new_files_and_refuses_a_misplaced_to_date(self):
        # SPEC: AC-TODATE-08
        schema = m.load_schema()
        readings, _ = m.compute(as_map(self.failing()), self.FROM, OK_SOURCES[:1], self.NOW)
        document = dashboard_document([], [])
        document["readings"] = readings
        self.assertEqual(m.validate(document, schema, schema), [])
        old = dashboard_document([], [])
        old["schema_version"] = "1.7.0"
        self.assertEqual(m.validate(old, schema, schema), [])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "measures").mkdir()
            bad = json.loads(json.dumps(document))
            ok = next(r for r in bad["readings"] if r["status"] == "ok")
            ok["to_date"] = {"value": 1, "n": 1, "basis": "1 of 1 so far"}
            (root / "measures" / "measures.json").write_text(json.dumps(bad), encoding="utf-8")
            errors = m.validate_all(root)
        self.assertTrue(any("to_date" in e for e in errors), errors)
        text = m.turtle({"as_of": "2026-12-20", "readings": readings})
        self.assertIn("sloop:toDateValue", text)
        self.assertIn('sloop:coveredFrom "2026-12-17"^^xsd:date', text)


class EveryCommit(unittest.TestCase):
    """The measures are updated after every commit, with no credentials."""

    def test_the_light_collection_keeps_the_outside_sources_as_the_full_one_left_them(self):
        # SPEC: AC-COMMIT-01
        with tempfile.TemporaryDirectory() as tmp:
            repo = Repo(Path(tmp))
            for day in range(1, 4):
                repo.commit(f"PAY-{day} change", f"2026-12-{day:02d}T10:00:00Z")
                repo.tag(f"v{day}", f"2026-12-{day:02d}T12:00:00Z")
            repo.config(work_items={"source": "jira", "project_keys": ["PAY"]},
                        checks={"source": "github", "repository": "o/r"})
            item = started("PAY-1", "2026-11-30T09:00:00Z")
            m.write_events(repo.path, {item["id"]: item})
            prior = [{"id": "work_items", "adapter": "jira-cloud", "status": "ok",
                      "last_sync": "2026-12-15T02:17:00Z", "cursor": "2026-12-15T02:17:00Z"},
                     {"id": "checks", "adapter": "github", "status": "ok", "last_sync": "2026-12-15T02:17:00Z"}]
            (repo.path / "measures" / "measures.json").write_text(json.dumps({"sources": prior}), encoding="utf-8")
            saved = {k: os.environ.pop(k) for k in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "GITHUB_TOKEN")
                     if k in os.environ}
            os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"
            try:
                light = m.collect(repo.path, on_commit=True)
                full = m.collect(repo.path)
            finally:
                os.environ.pop("SLOOP_MEASURES_NOW", None)
                os.environ.update(saved)
        sources = {s["id"]: s for s in light["document"]["sources"]}
        self.assertEqual(sources["work_items"], prior[0])
        self.assertEqual(sources["checks"], prior[1])
        self.assertEqual(sources["deployments"]["status"], "ok")
        self.assertIn(item["id"], light["events"])
        self.assertEqual(reading(light["document"]["readings"], "deployment-frequency", "rolling-30d")["n"], 3)
        self.assertFalse(any(r["status"] == "source_failed" for r in light["document"]["readings"]))
        full_sources = {s["id"]: s["status"] for s in full["document"]["sources"]}
        self.assertEqual(full_sources["work_items"], "not_configured")

    def test_the_job_runs_on_every_push_and_every_skill_updates_after_each_commit(self):
        # SPEC: AC-COMMIT-02
        skills = Path(m.__file__).resolve().parents[2]
        job = (skills / "sloop-measures" / "references" / "workflow-example.yml").read_text(encoding="utf-8")
        self.assertIn("  push:\n    branches-ignore: [measures]", job)
        self.assertIn("  schedule:", job)
        for name in ("sloop-method", "sloop-scope", "sloop-scaffold", "sloop-specify", "sloop-ship",
                     "sloop-practices", "sloop-measures"):
            text = (skills / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("collect --on-commit", " ".join(text.split()), name)
        out = io.StringIO()
        with redirect_stdout(out):
            with self.assertRaises(SystemExit):
                m.main(["collect", "--help"])
        self.assertIn("--on-commit", out.getvalue())


def pull(number, merged, sha="", title="", labels=(), branch="", body="", login="dana", created=None,
         base="main", bot=False):
    return {"number": number, "created_at": created or merged, "updated_at": merged or "2026-12-10T00:00:00Z",
            "merged_at": merged, "merge_commit_sha": sha, "title": title, "body": body,
            "labels": [{"name": name} for name in labels], "head": {"ref": branch},
            "base": {"ref": base, "repo": {"default_branch": "main"}},
            "user": {"login": login, "type": "Bot" if bot else "User"}}


def serving(pulls, files=None):
    def http(method, path, body):
        if "/files" in path:
            return (files or {}).get(int(path.split("/pulls/")[1].split("/")[0]), [])
        return pulls if "page=1" in path else []
    return http


class Ledger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Repo(Path(self.tmp.name))
        run(self.repo.path, "git", "remote", "add", "origin", "https://github.com/example/shop.git")
        os.environ["SLOOP_MEASURES_NOW"] = "2026-12-16T00:00:00Z"

    def tearDown(self):
        os.environ.pop("SLOOP_MEASURES_NOW", None)
        self.tmp.cleanup()

    def config(self, **ledger):
        return m.merge(m.DEFAULT_CONFIG, {"work_items": {"project_keys": ["PAY", "SRCH"]},
                                          "ledger": {"source": "github", **ledger}})

    def read(self, pulls, files=None, **ledger):
        config = self.config(**ledger)
        reader = m.GitHubLedger(serving(pulls, files), config, "example/shop", self.repo.path, m.key_reader(config))
        return {e["ref"]: e for e in reader.events(None)}

    def test_a_merged_pull_request_is_recorded_by_team_story_and_feature(self):
        # SPEC: AC-LEDGER-01
        found = self.read([
            pull(41, "2026-12-03T09:00:00Z", "a" * 40, "PAY-7 export totals", ["team:Payments", "feature:Month End"],
                 body="Also closes PAY-8. Acme Ltd asked for this.", created="2026-12-01T09:00:00Z"),
            pull(42, None, title="PAY-9 abandoned", labels=["team:payments"]),
        ])
        self.assertEqual(list(found), ["PR-41"])  # closed without merging is not in the ledger
        event = found["PR-41"]
        self.assertEqual((event["team"], event["feature"], event["links"]), ("payments", "month-end", ["PAY-7", "PAY-8"]))
        self.assertEqual((event["at"], event["started"]), ("2026-12-03T09:00:00Z", "2026-12-01T09:00:00Z"))
        self.assertNotIn("author", event)
        self.assertNotIn("Acme", json.dumps(event))  # keys and times only
        self.assertEqual(m.validate(event, {"$ref": "#/$defs/event"}, m.load_schema()), [])

    def test_the_team_is_read_from_the_marker_the_team_chose(self):
        # SPEC: AC-LEDGER-02
        one = [pull(50, "2026-12-03T09:00:00Z", title="search: SRCH-1 ranking", branch="search/srch-1-ranking")]
        self.assertEqual(self.read(one, team={"marked_by": "branch"})["PR-50"]["team"], "search")
        self.assertEqual(self.read(one, team={"marked_by": "title"})["PR-50"]["team"], "search")
        self.assertNotIn("team", self.read(one, team={"marked_by": "label"})["PR-50"])
        self.assertNotIn("team", self.read(one, team={"marked_by": "title", "names": ["payments"]})["PR-50"])
        (self.repo.path / "CODEOWNERS").write_text("*  @example/platform\n/services/pay/  @example/payments\n*.sql @example/data\n")
        files = {50: [{"filename": "services/pay/export.py"}, {"filename": "services/pay/totals.py"},
                      {"filename": "db/001.sql"}]}
        self.assertEqual(self.read(one, files, team={"marked_by": "codeowners"})["PR-50"]["team"], "payments")

    def test_the_author_is_kept_only_where_the_team_asked(self):
        # SPEC: AC-LEDGER-03
        one = [pull(51, "2026-12-03T09:00:00Z", login="Dana-K")]
        self.assertEqual(self.read(one, authors=True)["PR-51"]["author"], "dana-k")
        self.assertNotIn("author", self.read(one)["PR-51"])

    def collected(self, pulls, **ledger):
        self.repo.config(**{k: v for k, v in self.config(**ledger).items() if k in ("work_items", "ledger")})
        return m.collect(self.repo.path, ledger_http=serving(pulls))

    def test_each_pull_request_is_reconciled_with_the_release_that_carried_it(self):
        # SPEC: AC-LEDGER-04, AC-LEDGER-05
        r = self.repo
        r.commit("start", "2026-11-30T10:00:00Z")
        r.tag("v1", "2026-11-30T12:00:00Z")
        a = r.commit("PAY-7 export totals (#41)", "2026-12-02T10:00:00Z")
        b = r.commit("SRCH-1 ranking (#43)", "2026-12-03T10:00:00Z")
        r.tag("v2", "2026-12-04T10:00:00Z")
        c = r.commit("PAY-8 totals by month (#44)", "2026-12-05T10:00:00Z")
        ledger = self.collected([
            pull(41, "2026-12-02T10:00:00Z", a, "PAY-7 export", ["team:payments", "feature:month-end"],
                 created="2026-12-01T10:00:00Z"),
            pull(43, "2026-12-03T10:00:00Z", b, "SRCH-1 ranking", ["team:search"]),
            pull(44, "2026-12-05T10:00:00Z", c, "PAY-8 totals", ["team:payments", "feature:month-end"]),
        ])["document"]["ledger"]
        rows = {p["number"]: p for p in ledger["pull_requests"]}
        self.assertEqual(rows[41]["production"], {"ref": "v2", "at": "2026-12-04T10:00:00Z"})
        self.assertEqual((rows[41]["hours_merge_to_production"], rows[41]["hours_start_to_production"]), (48.0, 72.0))
        self.assertNotIn("production", rows[44])  # merged, and no release has carried it yet
        self.assertEqual(ledger["releases"], [{
            "ref": "v2", "stage": "production", "at": "2026-12-04T10:00:00Z", "pull_requests": [41, 43],
            "teams": ["payments", "search"], "stories": ["PAY-7", "SRCH-1"], "features": ["month-end"]}])
        teams = {t["team"]: t for t in ledger["teams"]}
        self.assertEqual((teams["payments"]["merged"], teams["payments"]["released"],
                          teams["payments"]["awaiting_release"]), (2, 1, 1))
        self.assertEqual(teams["search"]["median_hours_merge_to_production"], 24.0)
        self.assertEqual(ledger["features"][0]["feature"], "month-end")
        self.assertEqual(ledger["features"][0]["awaiting_release"], 1)
        stories = {s["story"]: s for s in ledger["stories"]}
        self.assertEqual((stories["PAY-7"]["pull_requests"], stories["PAY-7"]["teams"]), ([41], ["payments"]))
        self.assertEqual(ledger["unassigned"], {"without_team": 0, "without_story": 0, "without_feature": 1,
                                                "automated": 0, "team_not_listed": 0, "unlisted_teams": []})

    def test_a_pull_request_merged_into_anothers_branch_ships_when_that_one_does(self):
        # SPEC: AC-LEDGER-08
        # Found in the lab: the outer pull request was squashed, so the inner one's merge commit never reached
        # the default branch and it waited for a release for ever.
        r = self.repo
        r.commit("start", "2026-11-30T10:00:00Z")
        r.tag("v1", "2026-11-30T12:00:00Z")
        outer = r.commit("PAY-7 export, squashed (#61)", "2026-12-03T10:00:00Z")
        r.tag("v2", "2026-12-04T10:00:00Z")
        ledger = self.collected([
            pull(60, "2026-12-02T10:00:00Z", "d" * 40, "PAY-7 search's part", ["team:search"],
                 branch="search/part", base="payments/export"),
            pull(61, "2026-12-03T10:00:00Z", outer, "PAY-7 export", ["team:payments"], branch="payments/export"),
            pull(62, "2026-12-03T11:00:00Z", "e" * 40, "PAY-9 backport", ["team:payments"],
                 branch="payments/backport", base="release/1.x"),
        ])["document"]["ledger"]
        rows = {p["number"]: p for p in ledger["pull_requests"]}
        self.assertEqual((rows[60]["into"], rows[60]["via"]), ("payments/export", 61))
        self.assertEqual(rows[60]["production"], rows[61]["production"])
        self.assertEqual(rows[60]["hours_merge_to_production"], 48.0)
        self.assertEqual(ledger["releases"][0]["pull_requests"], [60, 61])
        self.assertEqual(rows[62]["into"], "release/1.x")  # a release branch: carried only by a release of its own
        self.assertNotIn("via", rows[62])
        self.assertNotIn("production", rows[62])
        self.assertNotIn("into", rows[61])

    def test_a_pull_request_that_names_several_teams_counts_for_each(self):
        # SPEC: AC-LEDGER-09
        r = self.repo
        r.commit("start", "2026-11-30T10:00:00Z")
        r.tag("v1", "2026-11-30T12:00:00Z")
        a = r.commit("PAY-7 shared configuration (#70)", "2026-12-02T10:00:00Z")
        r.tag("v2", "2026-12-04T10:00:00Z")
        ledger = self.collected([pull(70, "2026-12-02T10:00:00Z", a, "PAY-7 shared", ["team:search", "team:payments"])],
                                team={"marked_by": "label", "names": ["payments", "search"]})["document"]["ledger"]
        row = ledger["pull_requests"][0]
        self.assertEqual((row["team"], row["teams"]), ("payments", ["payments", "search"]))
        self.assertEqual([(t["team"], t["merged"]) for t in ledger["teams"]], [("payments", 1), ("search", 1)])
        self.assertEqual(ledger["releases"][0]["teams"], ["payments", "search"])

    def test_a_team_the_configuration_does_not_list_is_named_as_the_hole_it_is(self):
        # SPEC: AC-LEDGER-10
        r = self.repo
        r.commit("start", "2026-11-30T10:00:00Z")
        ledger = self.collected([pull(71, "2026-12-02T10:00:00Z", "a" * 40, "PAY-7 import", ["team:data"])],
                                team={"marked_by": "label", "names": ["payments"]})["document"]["ledger"]
        self.assertEqual(ledger["pull_requests"][0]["team"], "")
        self.assertEqual(ledger["pull_requests"][0]["unlisted_teams"], ["data"])
        self.assertEqual((ledger["unassigned"]["without_team"], ledger["unassigned"]["team_not_listed"],
                          ledger["unassigned"]["unlisted_teams"]), (1, 1, ["data"]))

    def test_a_bots_pull_request_is_counted_apart_and_its_release_notes_are_not_stories(self):
        # SPEC: AC-LEDGER-11
        # Found in the lab: a dependency update's body quoted its upstream changelog, and twelve of that
        # project's issue numbers were recorded as this repository's stories.
        self.repo.config(work_items={"source": "github"}, ledger={"source": "github"})
        notes = ("Bumps playwright.\n<details><summary>Release notes</summary>fixes #44630 and #44635</details>\n"
                 "> quoted #44672\nhttps://github.com/example/shop/issues/44692#issuecomment-1\n")
        result = m.collect(self.repo.path, ledger_http=serving([
            pull(80, "2026-12-02T10:00:00Z", "a" * 40, "Bump playwright", body=notes + "also #44707",
                 login="dependabot[bot]", bot=True),
            pull(81, "2026-12-02T11:00:00Z", "b" * 40, "Export totals", ["team:payments"],
                 body=notes + "Closes #12", branch="payments/export"),
        ]))
        ledger = result["document"]["ledger"]
        rows = {p["number"]: p for p in ledger["pull_requests"]}
        self.assertEqual((rows[80]["stories"], rows[80]["automated"]), ([], True))
        self.assertEqual(rows[81]["stories"], ["GH-12"])  # its own words are read; what it quotes is not
        self.assertEqual(ledger["unassigned"], {"without_team": 0, "without_story": 0, "without_feature": 1,
                                                "automated": 1, "team_not_listed": 0, "unlisted_teams": []})
        self.assertEqual(m.validate(result["document"], m.load_schema(), m.load_schema()), [])

    def test_the_file_with_a_ledger_validates_and_a_commit_run_keeps_it(self):
        # SPEC: AC-LEDGER-06
        r = self.repo
        r.commit("start", "2026-11-30T10:00:00Z")
        r.tag("v1", "2026-11-30T12:00:00Z")
        a = r.commit("PAY-7 export totals (#41)", "2026-12-02T10:00:00Z")
        r.tag("v2", "2026-12-04T10:00:00Z")
        result = self.collected([pull(41, "2026-12-02T10:00:00Z", a, "PAY-7 export", ["team:payments"])])
        m.write_events(r.path, result["events"])
        m.write_document(r.path, result["document"])
        self.assertEqual(m.validate_all(r.path), [])
        again = m.collect(r.path, on_commit=True)  # no credentials, no outside service
        self.assertEqual(again["document"]["ledger"], result["document"]["ledger"])
        self.assertIn("ledger", [s["id"] for s in again["document"]["sources"]])

    def test_without_a_ledger_source_the_file_has_no_ledger(self):
        # SPEC: AC-LEDGER-07
        self.repo.commit("start", "2026-11-30T10:00:00Z")
        self.repo.config()
        self.assertNotIn("ledger", m.collect(self.repo.path)["document"])

    def page_ledger(self):
        r = self.repo
        r.commit("start", "2026-11-30T10:00:00Z")
        r.tag("v1", "2026-11-30T12:00:00Z")
        a = r.commit("PAY-7 export totals (#41)", "2026-12-02T10:00:00Z")
        b = r.commit("SRCH-1 ranking (#43)", "2026-12-03T10:00:00Z")
        r.tag("v2", "2026-12-04T10:00:00Z")
        c = r.commit("PAY-8 totals by month (#44)", "2026-12-05T10:00:00Z")
        return self.collected([
            pull(41, "2026-12-02T10:00:00Z", a, "PAY-7 export", ["team:payments", "feature:month-end"], login="dana"),
            pull(43, "2026-12-03T10:00:00Z", b, "SRCH-1 ranking", ["team:search"], login="sam"),
            pull(44, "2026-12-05T10:00:00Z", c, "PAY-8 totals", ["team:payments"], login="dana"),
        ], authors=True)

    def test_the_page_shows_the_ledger_for_every_team_one_team_or_one_author(self):
        # SPEC: AC-DASH-10
        result = self.page_ledger()
        events = list(result["events"].values())
        everyone = dash.render(result["document"], events)
        self.assertIn("Showing every team: 3 merged pull requests", everyone)
        self.assertIn("<h4>By team</h4>", everyone)
        self.assertIn("#41, #43", everyone)  # what v2 carried
        self.assertIn("Merged and awaiting release", everyone)
        self.assertNotIn("dana", everyone)  # no names on the shared page
        search = dash.render(result["document"], events, team="search")
        self.assertIn("Showing team search: 1 merged pull requests", search)
        self.assertNotIn("PAY-7", search.split("by team, story and feature")[1].split("S Loop runs")[0])
        mine = dash.render(result["document"], events, author="dana")
        self.assertIn("Showing author dana: 2 merged pull requests", mine)
        self.assertNotIn("<script", everyone)
        plain = dict(result["document"])
        plain.pop("ledger")
        self.assertIn("No source set up. Set <code>ledger.source</code>", dash.render(plain, events))

    def test_the_store_keeps_a_page_for_each_team_and_none_for_a_person(self):
        # SPEC: AC-DASH-11
        result = self.page_ledger()
        r = self.repo
        m.write_events(r.path, result["events"])
        m.write_document(r.path, result["document"])
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(m.main(["--root", str(r.path), "--local", "dashboard", "--store"]), 0, err.getvalue())
            mine = r.path / "mine.html"
            self.assertEqual(m.main(["--root", str(r.path), "--local", "dashboard", "--author", "dana",
                                     "--out", str(mine)]), 0, err.getvalue())
            with self.assertRaises(SystemExit):  # a person's page is never kept in the shared store
                m.main(["--root", str(r.path), "--local", "dashboard", "--store", "--author", "dana"])
        self.assertEqual(sorted(p.name for p in (r.path / "measures" / "teams").glob("*.html")),
                         ["payments.html", "search.html"])
        self.assertIn("Showing team payments", (r.path / "measures" / "teams" / "payments.html").read_text())
        self.assertIn("Showing author dana", mine.read_text())
