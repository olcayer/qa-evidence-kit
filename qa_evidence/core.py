"""Normalize test reports and derive conservative evidence labels."""
import json
import re
import hashlib
from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as ET

LIMIT = 10_000_000

def redact(value):
    value = str(value)
    value = re.sub(r'(?i)(bearer\s+|(?:api[_-]?key|password|token|secret)\s*[:=]\s*)[^\s,;]+', r'\1[REDACTED]', value)
    value = re.sub(r'\b(?:sk-|eur-)[\w-]+', '[REDACTED]', value)
    value = re.sub(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', '[EMAIL]', value)
    return value[:2000]

def record(name, status, message='', retry=False):
    message = redact(message)
    category = 'none'
    if retry:
        category = 'retry_recovery'
    elif status == 'failed':
        category = 'unknown'
        for label, pattern in [('network', r'ECONN|ENOTFOUND|network error'), ('timeout', r'timeout|timed out'), ('assertion', r'assert|expected|expect\(')]:
            if re.search(pattern, message, re.I):
                category = label
                break
    return dict(name=redact(name), status=status, evidence=message, category=category,
                fingerprint=hashlib.sha256((category+'\n'+message).encode()).hexdigest()[:16])

def load(path, kind):
    path = Path(path)
    with path.open('rb') as f:
        raw = f.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError('Report exceeds 10 MB limit')
    rows=[]
    if kind=='junit':
        if re.search(rb'<!\s*(DOCTYPE|ENTITY)', raw.replace(b'\x00',b''), re.I):
            raise ValueError('XML declarations for entities and DTDs are forbidden')
        root=ET.fromstring(raw)
        if root.tag not in ('testsuite','testsuites'):
            raise ValueError('Expected JUnit testsuite or testsuites')
        for case in root.iter('testcase'):
            failure=case.find('failure')
            if failure is None: failure=case.find('error')
            status='failed' if failure is not None else 'skipped' if case.find('skipped') is not None else 'passed'
            message=(failure.get('message','')+' '+(failure.text or '')) if failure is not None else ''
            rows.append(record(case.get('classname','')+'::'+case.get('name','unnamed'),status,message))
    elif kind=='playwright':
        data=json.loads(raw)
        if not isinstance(data,dict) or not isinstance(data.get('suites'),list):
            raise ValueError('Expected Playwright JSON suites')
        def visit(suite, prefix=''):
            prefix=prefix+'/'+suite.get('title','')
            for spec in suite.get('specs',[]):
                for test in spec.get('tests',[]):
                    results=test.get('results',[])
                    outcome=test.get('status')
                    status={'expected':'passed','unexpected':'failed','flaky':'passed','skipped':'skipped'}.get(outcome,'unknown')
                    errors=[]
                    for result in results:
                        for error in result.get('errors',[]) or ([result['error']] if result.get('error') else []):
                            errors.append(error.get('message',''))
                    rows.append(record(prefix+'/'+spec.get('title','')+' ['+test.get('projectName','')+']',status,' '.join(errors),outcome=='flaky'))
            for child in suite.get('suites',[]): visit(child,prefix)
        for suite in data['suites']: visit(suite)
    else: raise ValueError('Unsupported format')
    return rows

def summarize(rows):
    return {'total':len(rows),'statuses':dict(Counter(r['status'] for r in rows)), 'categories':dict(Counter(r['category'] for r in rows)), 'tests':rows}
