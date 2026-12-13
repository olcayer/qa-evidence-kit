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
