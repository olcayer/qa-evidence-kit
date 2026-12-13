"""Bounded parsing and conservative evidence classification."""
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

LIMIT = 10_000_000
MAX_ROWS = 100_000
MAX_NAME = 8192
EXECUTION_ERROR = "Playwright reported execution errors"
OUTCOMES = {"expected": "passed", "unexpected": "failed",
            "flaky": "passed", "skipped": "skipped"}
PATTERNS = {
    "network": r"ECONN|ENOTFOUND|network error",
    "timeout": r"timeout|timed out",
    "assertion": r"assert|expected|expect\(",
}
STATUSES = {"passed", "failed", "skipped", "unknown"}
CATEGORIES = {"none", "retry_recovery", "unknown", *PATTERNS}


class ReportError(ValueError):
    """Only fixed, safe diagnostics belong here."""


def redact(value):
    """Mask common credentials before truncation and fingerprinting."""
    value = str(value)
    value = re.sub(r"(?i)(\b[a-z][a-z0-9+.-]{0,31}://)[^/\s@]+@", r"\1[REDACTED]@", value)
    value = re.sub(r"(?i)(\b(?:bearer|basic)\s+)[^\s,;]+", r"\1[REDACTED]", value)
    value = re.sub(
        r"""(?ix)((?:api[_-]?key|password|passwd|token|secret|session(?:[_-]?id)?|signature)
            ["']?\s*[:=]\s*)(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\s,;&]+)""",
        r"\1[REDACTED]", value)
    value = re.sub(r"(?i)\b(?:sk-|eur-)[\w-]+", "[REDACTED]", value)
    value = re.sub(r"(?<![\w.+-])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[EMAIL]", value)
    return value[:2000]


def record(name, status, message="", retry=False):
    message = redact(message)
    category = "none"
    if retry:
        category = "retry_recovery"
    elif status == "failed":
        category = next((label for label, pattern in PATTERNS.items()
                         if re.search(pattern, message, re.I)), "unknown")
    digest = hashlib.sha256((category + "\n" + message).encode()).hexdigest()
    return dict(name=redact(name), status=status, evidence=message,
                category=category, fingerprint=digest[:16])


def read_bounded(path, limit=LIMIT):
    with Path(path).open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ReportError("Input byte limit exceeded")
    return raw


def identity(*parts):
    """Hash ordered components separately from the evidence fingerprint."""
    canonical = json.dumps(parts, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def cases(root):
    stack = [(root, ())]
    while stack:
        node, suites = stack.pop()
        if node.tag == "testcase":
            yield node, suites
        elif node.tag == "testsuite":
            suites += (node.get("name", ""),)
        if node.tag == "testsuite" and sum(map(len, suites)) > MAX_NAME:
            raise ReportError("Suite path too long")
        if len(suites) > 100:
            raise ReportError("JUnit suite nesting limit exceeded")
        stack.extend((child, suites) for child in reversed(node))


def junit_rows(raw):
    if re.search(rb"<!\s*(DOCTYPE|ENTITY)", raw.replace(b"\x00", b""), re.I):
        raise ReportError("XML entities and DTDs are forbidden")
    root = ET.fromstring(raw)
    if root.tag not in ("testsuite", "testsuites"):
        raise ReportError("Expected JUnit testsuite or testsuites")
    for case, suites in cases(root):
        failure = case.find("failure")
        if failure is None:
            failure = case.find("error")
        status, message = "passed", ""
        if failure is not None:
            status = "failed"
            message = failure.get("message", "") + " " + (failure.text or "")
        elif case.find("skipped") is not None:
            status = "skipped"
        name = case.get("classname", "") + "::" + case.get("name", "unnamed")
        row = record(name, status, message)
        row["test_id"] = identity("junit", suites, case.get("classname", ""), case.get("name", ""))
        yield row


def objects(parent, key):
    items = parent.get(key, [])
    if not isinstance(items, list) or not all(isinstance(x, dict) for x in items):
        raise ReportError("Expected an array of Playwright objects")
    return items


def visit(suite, titles=()):
    titles += (suite.get("title", ""),)
    if len(titles) > 100:
        raise ReportError("Playwright suite nesting limit exceeded")
    prefix = "/" + "/".join(titles)
    if len(prefix) > MAX_NAME:
        raise ReportError("Suite path too long")
    for spec in objects(suite, "specs"):
        if len(spec.get("title", "")) > MAX_NAME:
            raise ReportError("Specification title too long")
        for test in objects(spec, "tests"):
            outcome = test.get("status")
            errors = []
            for result in objects(test, "results"):
                entries = objects(result, "errors")
                if not entries and result.get("error"):
                    entries = [result["error"]]
                errors.extend(error.get("message", "") for error in entries)
            name = prefix + "/" + spec.get("title", "") + " [" + test.get("projectName", "") + "]"
            row = record(name, OUTCOMES.get(outcome, "unknown"),
                         " ".join(errors), outcome == "flaky")
            row["test_id"] = identity("playwright", titles, spec.get("title", ""),
                                      test.get("projectName", ""))
            yield row
    for child in objects(suite, "suites"):
        yield from visit(child, titles)


def parse(raw, kind, warnings):
    if kind == "junit":
        yield from junit_rows(raw)
    elif kind == "playwright":
        data = json.loads(raw)
        if not isinstance(data, dict) or "suites" not in data:
            raise ReportError("Expected Playwright JSON with a suites array")
        if objects(data, "errors"):
            warnings.append(EXECUTION_ERROR)
        for suite in objects(data, "suites"):
            yield from visit(suite)
    else:
        raise ReportError("Unsupported format")


def load(path, kind, warnings=None):
    warnings = [] if warnings is None else warnings
    rows = []
    for row in parse(read_bounded(path), kind, warnings):
        if len(rows) >= MAX_ROWS:
            raise ReportError("Test record limit exceeded")
        row.pop("test_id")
        rows.append(row)
    if not rows:
        warnings.append("No tests found")
    return rows


def summarize(rows):
    return {"total": len(rows),
            "statuses": dict(Counter(r["status"] for r in rows)),
            "categories": dict(Counter(r["category"] for r in rows)),
            "tests": rows}
