import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from qa_evidence.__main__ import main

EX = Path(__file__).resolve().parents[1] / "examples"


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(list(map(str, args)))
    return code, out.getvalue(), err.getvalue()


class Compatibility(unittest.TestCase):
    def test_exact_output(self):
        expected = (EX / "sample-output.json").read_text()
        for gate, code in [([], 0), (["--fail-on-failure"], 1)]:
            self.assertEqual(run(EX / "junit.xml", "--format", "junit", *gate),
                             (code, expected, ""))

    def test_playwright(self):
        code, out, err = run(EX / "playwright.json", "--format", "playwright")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["statuses"], {"passed": 1, "failed": 1})

    def test_missing_file(self):
        code, out, err = run(EX / "missing-private.xml", "--format", "junit")
        self.assertEqual((code, out), (2, ""))
        self.assertNotIn("private", err)
