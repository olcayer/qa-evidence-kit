import json
import unittest

from qa_evidence.html_report import render
from test_cli import EX, run


class Examples(unittest.TestCase):
    def test_reproducible_release_examples(self):
        common = ["--playwright", EX / "playwright.json"]
        code, previous, _ = run("--junit", EX / "junit.xml", *common)
        self.assertEqual(code, 0)
        self.assertEqual(previous, (EX / "baseline.json").read_text())
        code, current, _ = run("--junit", EX / "current.xml", *common,
                               "--baseline", EX / "baseline.json", "--fail-on-regression")
        self.assertEqual(code, 1)
        self.assertEqual(current, (EX / "comparison.json").read_text())
        summary = json.loads(current)
        self.assertEqual(summary["statuses"], {"passed": 3, "failed": 3, "skipped": 1})
        expected = dict(regressions=1, recovered=1, persistent_failures=2, new_tests=1,
                        missing_tests=0, unchanged=2, baseline_total=6, current_total=7)
        for key, count in expected.items():
            self.assertEqual(summary["comparison"][key], count)
        self.assertEqual(render(summary), (EX / "comparison.html").read_text(encoding="utf8"))
