import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_cli import EX, run

J = EX / "junit.xml"
P = EX / "playwright.json"


class Aggregation(unittest.TestCase):
    def test_mixed(self):
        args = ["--junit", J, "--playwright", P, "--fail-on-failure"]
        code, out, _ = run(*args)
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["statuses"], {"passed": 2, "failed": 3, "skipped": 1})
        self.assertEqual(run(*args)[1], out)

    def test_same_format(self):
        with tempfile.TemporaryDirectory() as d:
            copy = Path(d) / "copy"
            for path, kind, total in [(J, "junit", 8), (P, "playwright", 4)]:
                copy.write_bytes(path.read_bytes())
                self.assertEqual(json.loads(run(path, copy, "--format", kind)[1])["total"], total)
                self.assertEqual(run("--" + kind, path, "--" + kind, copy)[0], 0)

    def test_duplicate_or_conflicting(self):
        for args in [[J, J, "--format", "junit"], [J], [J, "--format", "junit", "--playwright", P], []]:
            self.assertEqual(run(*args)[0], 2)

    def test_no_partial_output(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "result"
            self.assertEqual(run(J, P, "--format", "junit", "--output", out)[0], 2)
            self.assertFalse(out.exists())

    def test_provenance(self):
        out = run("--junit", J, "--playwright", P)[1]
        self.assertNotIn("junit.xml", out)
        data = json.loads(out)
        self.assertEqual([s["total"] for s in data["sources"]], [4, 2])
        self.assertEqual(data["tests"][4]["source"], "source-2")

    def test_limits(self):
        for key, limit in [("MAX_FILES", 2), ("MAX_BYTES", J.stat().st_size + P.stat().st_size),
                           ("MAX_ROWS", 6)]:
            for value, expected in [(limit, 0), (limit - 1, 2)]:
                with patch("qa_evidence.aggregation." + key, value):
                    self.assertEqual(run("--junit", J, "--playwright", P)[0], expected)
