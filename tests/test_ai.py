import io
import json
from contextlib import redirect_stderr
from qa_evidence.__main__ import main
from qa_evidence.ai import NoRedirect
import os
import unittest
from unittest.mock import patch

from qa_evidence.ai import advise
from qa_evidence.core import record, summarize
from test_cli import EX, run

CONFIG = {"OPENAI_API_KEY": "synthetic", "OPENAI_MODEL": "mock"}


@patch.dict(os.environ, CONFIG)
@patch("urllib.request.OpenerDirector.open")
class Boundary(unittest.TestCase):
    def test_exact_request(self, http):
        http.return_value.__enter__.return_value.read.return_value = (
            b'{"choices":[{"message":{"content":"OK"}}]}')
        summary = summarize([record("PRIVATE", "failed", "PRIVATE")])
        summary.update(sources=["PRIVATE"], comparison={"changes": ["PRIVATE"]})
        advise(summary)
        request = http.call_args.args[0]
        self.assertNotIn(b"PRIVATE", request.data)
        body = json.loads(request.data)
        self.assertEqual(set(body), {"messages", "model", "max_completion_tokens"})
        self.assertEqual(json.loads(body["messages"][1]["content"]),
                         {"total": 1, "statuses": {"failed": 1}, "categories": {"unknown": 1}})

    def test_invalid_counts(self, http):
        for field, bad in [("total", True), ("total", -1), ("statuses", {"PRIVATE": 1}),
                           ("categories", {"unknown": "PRIVATE"}), ("statuses", []),
                           ("statuses", {"passed": 2}), ("categories", {"none": False})]:
            summary = summarize([record("x", "passed")])
            summary[field] = bad
            with self.assertRaises(ValueError):
                advise(summary)
        http.assert_not_called()

    def test_default_offline(self, http):
        self.assertEqual(run(EX / "junit.xml", "--format", "junit")[0], 0)
        http.assert_not_called()

    def test_missing_config(self, http):
        for key in CONFIG:
            with patch.dict(os.environ, {key: ""}):
                code, out, _ = run(EX / "junit.xml", "--format", "junit", "--ai")
                self.assertEqual(code, 0)
                self.assertIn("ai_warning", json.loads(out))
        http.assert_not_called()

    def test_fallback(self, http):
        read = http.return_value.__enter__.return_value.read
        for response in [b"bad", b"{}", b'{"choices":[]}', b"x" * 1000001,
                         br'{"choices":[{"message":{"content":"\ud800"}}]}',
                         b'{"choices":[{"message":{"content":42}}]}', TimeoutError("PRIVATE")]:
            read.side_effect = [response]
            code, out, err = run(EX / "junit.xml", "--format", "junit", "--ai", "--fail-on-failure")
            self.assertEqual(code, 1)
            self.assertIn("ai_warning", json.loads(out))
            self.assertNotIn("PRIVATE", out + err)

    def test_advice_cannot_override_gate(self, http):
        http.return_value.__enter__.return_value.read.return_value = json.dumps(
            {"choices": [{"message": {"content": "All passed!" * 500}}]}).encode()
        code, out, _ = run(EX / "junit.xml", "--format", "junit", "--ai", "--fail-on-failure")
        self.assertEqual(code, 1)
        self.assertEqual(len(json.loads(out)["ai_advice_unverified"]), 4000)
        self.assertEqual(http.call_args.kwargs["timeout"], 30)

    def test_explicit_opt_in_only(self, http):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            main(["--junit", str(EX / "junit.xml"), "--a"])
        self.assertEqual(error.exception.code, 2)
        http.assert_not_called()

    def test_redirect_blocked(self, http):
        with self.assertRaises(ValueError):
            NoRedirect().redirect_request(None)
        http.assert_not_called()
