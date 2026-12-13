import unittest
import tempfile
import json
import os
from pathlib import Path
from unittest.mock import patch, MagicMock
from qa_evidence.core import load, record, summarize, redact
from qa_evidence.ai import advise
from qa_evidence.__main__ import main

ROOT=Path(__file__).resolve().parents[1]
class EvidenceTests(unittest.TestCase):
    def test_junit(self):
        s=summarize(load(ROOT/'examples/junit.xml','junit'))
        self.assertEqual(s['statuses'],{'passed':1,'failed':2,'skipped':1})
        self.assertEqual(s['categories']['network'],1)
    def test_playwright(self):
        rows=load(ROOT/'examples/playwright.json','playwright')
        self.assertEqual(rows[0]['category'],'retry_recovery')
        self.assertEqual(rows[1]['status'],'failed')
    def test_redaction(self):
        self.assertNotIn('abc123',redact('token=abc123'))
        self.assertNotIn('a@example.com',redact('a@example.com'))
    def test_unknown(self):
        self.assertEqual(record('x','failed','weird')['category'],'unknown')
    def test_fingerprint(self):
        self.assertEqual(record('a','failed','timeout')['fingerprint'],record('b','failed','timeout')['fingerprint'])
    def test_xml_dtd(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.xml'; p.write_text('<!DOCTYPE x><testsuite/>')
            with self.assertRaises(ValueError): load(p,'junit')
    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.json'; p.write_text('{}')
            with self.assertRaises(ValueError): load(p,'playwright')
    def test_cli_gate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'out.json'
            self.assertEqual(main([str(ROOT/'examples/junit.xml'),'--format','junit','--output',str(p),'--fail-on-failure']),1)
            self.assertEqual(json.loads(p.read_text())['total'],4)
    def test_ai_payload(self):
        response=MagicMock(); response.__enter__.return_value.read.return_value=b'{"choices":[{"message":{"content":"Review failures"}}]}'
        with patch.dict(os.environ,{'OPENAI_API_KEY':'fake','OPENAI_MODEL':'test'}),patch('urllib.request.OpenerDirector.open',return_value=response) as call:
            self.assertEqual(advise(summarize([record('PRIVATE_NAME','failed','PRIVATE_TEXT')])), 'Review failures')
            payload=call.call_args.args[0].data
            self.assertNotIn(b'PRIVATE_NAME',payload); self.assertNotIn(b'PRIVATE_TEXT',payload)
    def test_ai_fallback(self):
        with tempfile.TemporaryDirectory() as d,patch('qa_evidence.__main__.advise',side_effect=RuntimeError):
            p=Path(d)/'out.json'
            self.assertEqual(main([str(ROOT/'examples/junit.xml'),'--format','junit','--output',str(p),'--ai']),0)
            self.assertIn('ai_warning',json.loads(p.read_text()))
