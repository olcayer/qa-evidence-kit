import unittest

from qa_evidence.core import parse


class Identity(unittest.TestCase):
    def test_independent_of_evidence(self):
        def row(suite, contents):
            xml = f'<testsuite name="{suite}"><testcase name="case">{contents}</testcase></testsuite>'
            return next(parse(xml.encode(), "junit", []))

        a, b = row("one", ""), row("one", "<failure>timeout</failure>")
        self.assertEqual(a["test_id"], b["test_id"])
        self.assertNotEqual(a["fingerprint"], b["fingerprint"])
        self.assertNotEqual(a["test_id"], row("two", "")["test_id"])

    def test_browser_identity(self):
        raw = b'{"suites":[{"suites":[{"specs":[{"tests":[{"projectName":"a"},{"projectName":"b"}]}]}]}]}'
        a, b = parse(raw, "playwright", [])
        self.assertNotEqual(a["test_id"], b["test_id"])
