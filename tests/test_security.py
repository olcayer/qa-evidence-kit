import unittest

from qa_evidence.core import record, redact


class Security(unittest.TestCase):
    def test_private_fields(self):
        for sample in ["Bearer PRIVATE", "Basic PRIVATE", "api-key: PRIVATE",
                       '{"password": "a PRIVATE value"}', "session_id=PRIVATE",
                       "https://user:PRIVATE@example.org/path?token=PRIVATE",
                       "sk-PRIVATE", "secret='PRIVATE value'", "PRIVATE@test.invalid"]:
            with self.subTest(sample=sample):
                self.assertNotIn("PRIVATE", str(record(sample, "failed", sample)))

    def test_limit(self):
        self.assertEqual(len(redact("x" * 5000)), 2000)

    def test_redacted_fingerprint(self):
        a, b = [record("x", "failed", "token=" + t) for t in ["first", "second"]]
        self.assertEqual(a["fingerprint"], b["fingerprint"])

    def test_priority(self):
        self.assertEqual(record("x", "failed", "assert timeout ECONN")["category"], "network")
        self.assertEqual(record("x", "failed", "expected timeout")["category"], "timeout")
