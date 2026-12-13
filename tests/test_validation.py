import json
import unittest
from unittest.mock import mock_open, patch

from qa_evidence.core import LIMIT, load, read_bounded
from test_cli import EX, run


class Validation(unittest.TestCase):
    def invoke(self, data, kind="playwright", *flags):
        with patch("pathlib.Path.open", mock_open(read_data=data)):
            return run("memory", "--format", kind, *flags)

    def test_empty(self):
        self.assertEqual(self.invoke(b"<testsuite/>", "junit", "--fail-on-empty")[0], 1)
        code, out, _ = self.invoke(b'{"suites":[]}')
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["warnings"])

    def test_setup(self):
        code, out, _ = self.invoke(b'{"suites":[],"errors":[{"message":"PRIVATE"}]}',
                                   "playwright", "--fail-on-failure")
        self.assertEqual(code, 1)
        self.assertNotIn("PRIVATE", out)

    def test_malformed(self):
        for data, kind in [(b"<testsuite>", "junit"), (b"<wrong/>", "junit"),
                           (b"<!ENTITY x>", "junit"), (b"{", "playwright"),
                           (b'{"suites":[{"specs":{}}]}', "playwright")]:
            with self.subTest(data=data):
                self.assertEqual(self.invoke(data, kind)[0], 2)

    def test_byte_boundary(self):
        for size in (LIMIT, LIMIT + 1):
            with patch("pathlib.Path.open", mock_open(read_data=b"x" * size)):
                if size == LIMIT:
                    self.assertEqual(len(read_bounded("file")), size)
                else:
                    with self.assertRaises(ValueError):
                        load("file", "junit")

    def test_no_overwrite(self):
        path = EX / "junit.xml"
        with patch("qa_evidence.__main__.write_file") as write:
            self.assertEqual(run(path, "--format", "junit", "--output", path)[0], 2)
            write.assert_not_called()

    def test_utf16_dtd(self):
        self.assertEqual(self.invoke("<!DOCTYPE x><testsuite/>".encode("utf-16"), "junit")[0], 2)

    def test_long_shared_path(self):
        raw = b'<testsuite name="' + b'x' * 8193 + b'"><testcase/></testsuite>'
        self.assertEqual(self.invoke(raw, "junit")[0], 2)

    def test_unknown_outcome(self):
        raw = b'{"suites":[{"specs":[{"tests":[{"status":"other"}]}]}]}'
        self.assertEqual(self.invoke(raw, "playwright", "--fail-on-failure")[0], 1)

    def test_nested_junit(self):
        raw = b'<testsuites><testsuite><testcase><error>Timeout</error></testcase></testsuite></testsuites>'
        self.assertEqual(json.loads(self.invoke(raw, "junit")[1])["categories"], {"timeout": 1})

    def test_playwright_outcomes(self):
        raw = b'{"suites":[{"specs":[{"tests":[{"status":"expected"},{"status":"skipped"}]}]}]}'
        self.assertEqual(json.loads(self.invoke(raw)[1])["statuses"], {"passed": 1, "skipped": 1})
