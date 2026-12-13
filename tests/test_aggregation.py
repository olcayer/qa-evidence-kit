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
