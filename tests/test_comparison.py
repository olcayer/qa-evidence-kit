import json
import tempfile
import unittest
from pathlib import Path

from qa_evidence.comparison import compare, transition
from test_cli import EX, run

BASE = EX / "sample-output.json"
J = EX / "junit.xml"


class Comparison(unittest.TestCase):
    def test_transitions(self):
        for a, b, expected in [
            ("passed", "failed", "regression"), ("failed", "passed", "recovered"),
            ("failed", "failed", "persistent_failure"), ("passed", "passed", "unchanged"),
            ("skipped", "passed", "resumed"), ("passed", "skipped", "newly_skipped"),
            ("skipped", "failed", "newly_observed_failure"), ("unknown", "failed", "inconclusive"),
            ("failed", "unknown", "inconclusive")]:
            self.assertEqual(transition(a, b), expected)

    def test_legacy(self):
        code, out, _ = run(J, "--format", "junit", "--baseline", BASE)
        self.assertEqual(code, 0)
        diff = json.loads(out)["comparison"]
        self.assertEqual(diff["matching"], "name")
        self.assertEqual(diff["persistent_failures"], 2)

    def test_ambiguous(self):
        a = dict(name="same", status="passed")
        diff = compare([a, a], [dict(name="same", status="failed")])
        self.assertEqual(diff["ambiguous"], 1)
        self.assertEqual(diff["regressions"], 0)

    def test_reorder_new_missing(self):
        def row(key):
            return dict(test_id=key, name=key, status="failed")
        a, b, c = map(row, "abc")
        diff = compare([a, b], [c, b])
        self.assertEqual(diff, compare([b, a], [b, c]))
        self.assertEqual((diff["new_tests"], diff["missing_tests"]), (1, 1))
        self.assertEqual(diff["regressions"], 0)

    def test_bad_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "baseline"
            for bad in ["{}", "{", "[]", BASE.read_text().replace('"total": 4', '"total": 5'),
                        BASE.read_text().replace('"passed"', '"PRIVATE"')]:
                path.write_text(bad)
                code, out, err = run(J, "--format", "junit", "--baseline", path)
                self.assertEqual((code, out), (2, ""))
                self.assertNotIn("PRIVATE", err)
