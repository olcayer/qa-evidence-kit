"""Compare two executions without trusting baseline counters or advice."""
import json
import re
from collections import defaultdict

from .core import CATEGORIES, MAX_ROWS, STATUSES, ReportError, read_bounded, redact, summarize

BASELINE_BYTES = 50_000_000


def baseline_rows(path):
    data = json.loads(read_bounded(path, BASELINE_BYTES))
    rows = data.get("tests") if isinstance(data, dict) else None
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise ReportError("Expected a bounded QA Evidence Kit baseline")
    for row in rows:
        if (not isinstance(row, dict) or not isinstance(row.get("name"), str)
                or len(row["name"]) > 2000 or row.get("status") not in STATUSES
                or row.get("category") not in CATEGORIES):
            raise ReportError("Invalid baseline test record")
        if "test_id" in row and not re.fullmatch("[0-9a-f]{64}", row["test_id"]):
            raise ReportError("Invalid baseline identity")
    if len({"test_id" in row for row in rows}) > 1:
        raise ReportError("Inconsistent baseline identities")
    computed = summarize(rows)
    if type(data.get("total")) is not int or data["total"] != len(rows):
        raise ReportError("Invalid baseline total")
    for key in ("statuses", "categories"):
        if data.get(key) != computed[key] or any(type(n) is not int for n in data[key].values()):
            raise ReportError("Baseline counts do not match tests")
    return rows


def transition(before, after):
    if before == "unknown" or after == "unknown":
        return "inconclusive"
    if before == after:
        return "persistent_failure" if before == "failed" else "unchanged"
    if after == "skipped":
        return "newly_skipped"
    if after == "passed":
        return "recovered" if before == "failed" else "resumed"
    return "regression" if before == "passed" else "newly_observed_failure"


def compare(previous, current):
    """Count matched transitions and explicitly separate unmatched groups."""
    key = "name" if previous and "test_id" not in previous[0] else "test_id"

    def index(rows):
        groups = defaultdict(list)
        for row in rows:
            groups[row[key]].append(row)
        return groups

    old, new = index(previous), index(current)
    result = dict(baseline_total=len(previous), current_total=len(current),
                  matching=key, regressions=0, recovered=0, persistent_failures=0,
                  new_tests=0, missing_tests=0, ambiguous=0, inconclusive=0,
                  newly_skipped=0, resumed=0, newly_observed_failure=0, unchanged=0,
                  changes=[])
    counters = {"regression": "regressions", "persistent_failure": "persistent_failures",
                "missing": "missing_tests", "new": "new_tests"}
    for identifier in sorted(old.keys() | new.keys()):
        a, b = old[identifier], new[identifier]
        before = a[0]["status"] if len(a) == 1 else None
        after = b[0]["status"] if len(b) == 1 else None
        masked = key == "name" and (len(identifier) == 2000 or "[REDACTED]" in identifier
                                    or "[EMAIL]" in identifier)
        if len(a) > 1 or len(b) > 1 or masked:
            change = "ambiguous"
        elif not a:
            change = "new"
        elif not b:
            change = "missing"
        else:
            change = transition(before, after)
        result[counters.get(change, change)] += 1
        if change != "unchanged":
            detail = dict(name=redact((b or a)[0]["name"]), previous_status=before,
                          current_status=after, change=change)
            if key == "test_id":
                detail[key] = identifier
            result["changes"].append(detail)
    return result
