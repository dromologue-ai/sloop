"""Tests for tools/ontology_skills.py, run against a made-up published set."""

import hashlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ontology_skills as tool  # noqa: E402


def site(skills: dict[str, dict[str, bytes]], tamper: str | None = None):
    """A fake fetch serving skills.json and the bundle for these skills."""
    manifest = {"bundle": "/downloads/bundle.zip", "skills": {
        name: {"version": files.get("_version", b"1.0.0").decode(),
               "files": {p: hashlib.sha256(d).hexdigest() for p, d in files.items() if p != "_version"}}
        for name, files in skills.items()}}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, files in skills.items():
            for path, data in files.items():
                if path != "_version":
                    archive.writestr(f"{name}/{path}", b"tampered" if f"{name}/{path}" == tamper else data)

    def fetch(url: str) -> bytes:
        return json.dumps(manifest).encode() if url.endswith("skills.json") else buffer.getvalue()
    return fetch


class OntologySkillsTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()) / "ontology-skills"
        self.dir.mkdir()
        (self.dir / "README.md").write_text("ours\n")
        self.patches = [mock.patch.object(tool, "TARGET", self.dir), mock.patch.object(tool, "LOCK", self.dir / "skills.lock.json")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def run_tool(self, fetch, *args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(tool, "fetch", fetch), mock.patch.object(tool.time, "sleep"), redirect_stdout(out), redirect_stderr(err):
            code = tool.main(list(args))
        return code, out.getvalue() + err.getvalue()

    def test_sync_writes_every_file_and_a_lock_that_checks(self):
        fetch = site({"a": {"SKILL.md": b"a", "references/x.md": b"x"}, "b": {"SKILL.md": b"b"}})
        self.assertEqual(self.run_tool(fetch)[0], 0)
        self.assertEqual((self.dir / "a/references/x.md").read_bytes(), b"x")
        self.assertEqual(self.run_tool(fetch, "--check")[0], 0)
        self.assertEqual(self.run_tool(fetch, "--latest")[0], 0)
        self.assertEqual((self.dir / "README.md").read_text(), "ours\n")

    def test_a_newer_publication_fails_latest_and_sync_takes_it(self):
        self.run_tool(site({"a": {"SKILL.md": b"a"}, "gone": {"SKILL.md": b"g"}}))
        newer = site({"a": {"SKILL.md": b"a2", "_version": b"1.1.0"}, "new": {"SKILL.md": b"n"}})
        code, said = self.run_tool(newer, "--latest")
        self.assertEqual(code, 1)
        self.assertIn("a: 1.0.0 -> 1.1.0", said)
        code, said = self.run_tool(newer)
        self.assertEqual(code, 0)
        self.assertIn("gone: removed", said)
        self.assertFalse((self.dir / "gone").exists())
        self.assertEqual((self.dir / "a/SKILL.md").read_bytes(), b"a2")
        self.assertEqual(self.run_tool(newer, "--check")[0], 0)

    def test_a_hand_edit_fails_the_check(self):
        fetch = site({"a": {"SKILL.md": b"a"}})
        self.run_tool(fetch)
        (self.dir / "a/SKILL.md").write_bytes(b"edited")
        (self.dir / "a/extra.md").write_bytes(b"extra")
        code, said = self.run_tool(fetch, "--check")
        self.assertEqual(code, 1)
        self.assertIn("a/SKILL.md: changed", said)
        self.assertIn("a/extra.md: not in the lock", said)

    def test_a_download_that_does_not_match_writes_nothing(self):
        with self.assertRaises(SystemExit):
            self.run_tool(site({"a": {"SKILL.md": b"a"}}, tamper="a/SKILL.md"))
        self.assertFalse((self.dir / "a").exists())
        self.assertFalse((self.dir / "skills.lock.json").exists())

    def test_offline_fails_unless_asked_to_carry_on(self):
        def offline(url):
            raise tool.urllib.error.URLError("no network")
        self.assertEqual(self.run_tool(offline)[0], 1)
        self.assertEqual(self.run_tool(offline, "--if-online")[0], 0)

    def test_a_server_error_is_tried_again(self):
        calls = []

        def flaky(request, timeout):
            calls.append(request.full_url)
            if len(calls) < 3:
                raise tool.urllib.error.HTTPError(request.full_url, 500, "error", {}, None)
            return io.BytesIO(b"ok")
        with mock.patch.object(tool.urllib.request, "urlopen", flaky), mock.patch.object(tool.time, "sleep"):
            self.assertEqual(tool.fetch("https://example.invalid/x"), b"ok")
        self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main()
