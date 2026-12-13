import json
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from qa_evidence.core import record, summarize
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

    def test_untrusted_text_and_offline(self):
        raw = '<img src="https://invalid.example" onerror="bad()"></pre><script>bad()</script>&'
        summary = summarize([record(raw, "failed", raw)])
        summary["ai_advice_unverified"] = raw
        summary["comparison"] = dict(baseline_total=1, matching="name", changes=[
            dict(name=raw, previous_status="passed", current_status="failed", change="regression")])
        page = render(summary)
        self.assertEqual(page.count("&lt;img"), 4)
        self.assertIn("Unverified AI advice", page)
        self.assertIn("default-src 'none'", page)
        self.assertNotIn("url(", page)

        class Inspector(HTMLParser):
            def handle_starttag(inner, tag, attrs):
                self.assertNotIn(tag, ("script", "img", "link", "iframe", "object", "form"))
                for attr, _ in attrs:
                    self.assertNotIn(attr, ("src", "href", "onerror", "onclick"))

        Inspector().feed(page)

    def test_empty(self):
        summary = summarize([])
        summary["warnings"] = ["No tests found"]
        self.assertIn("No tests found", render(summary))

    def test_unicode(self):
        data = summarize([record("caf\u00e9", "failed", "line 1\nline 2")])
        self.assertIn("caf\u00e9", render(data))
        self.assertIn("line 1\nline 2", render(data))
