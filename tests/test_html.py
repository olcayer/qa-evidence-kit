import json
import tempfile
import unittest
from pathlib import Path

from qa_evidence.html_report import render
from test_cli import EX, run


class Reporting(unittest.TestCase):
    def test_dual_output(self):
        with tempfile.TemporaryDirectory() as d:
            html, data = Path(d) / "report.html", Path(d) / "report.json"
            code, out, _ = run("--junit", EX / "junit.xml", "--playwright", EX / "playwright.json",
                               "--baseline", EX / "sample-output.json", "--html", html,
                               "--output", data, "--fail-on-failure")
            self.assertEqual((code, out), (1, ""))
            page = html.read_text(encoding="utf8")
            self.assertEqual(page, render(json.loads(data.read_text())))
            for item in ["Total<strong>6", "Failed<strong>3", "Regression comparison",
                         "source-2", "cart::total", "cc684bfcfe158d3f"]:
                self.assertIn(item, page)

    def test_collision(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "same"
            self.assertEqual(run("--junit", EX / "junit.xml", "--output", path, "--html", path)[0], 2)
            self.assertFalse(path.exists())
