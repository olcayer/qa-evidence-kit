"""Combine independent executions without deduplicating tests."""
from pathlib import Path

from .core import LIMIT, MAX_ROWS, ReportError, parse, read_bounded, summarize

MAX_FILES = 100
MAX_BYTES = 50_000_000


def resolve_inputs(args):
    if args.report:
        if not args.format or args.junit or args.playwright:
            raise ReportError("Use positional reports with --format or named inputs separately")
        reports = [(args.format, path) for path in args.report]
    else:
        reports = [("junit", path) for path in args.junit]
        reports.extend(("playwright", path) for path in args.playwright)
        if args.format or not reports:
            raise ReportError("Supply reports using --format or --junit / --playwright")
    if len(reports) > MAX_FILES:
        raise ReportError("Too many input reports")
    if len({Path(path).resolve() for _, path in reports}) != len(reports):
        raise ReportError("Duplicate input path")
    return reports


def aggregate(reports, include_ids=False):
    rows, warnings, sources = [], [], []
    remaining = MAX_BYTES
    for index, (kind, path) in enumerate(reports, 1):
        raw = read_bounded(path, min(LIMIT, remaining))
        remaining -= len(raw)
        start = len(rows)
        source = f"source-{index}"
        local = []
        for row in parse(raw, kind, local):
            if len(rows) >= MAX_ROWS:
                raise ReportError("Test record limit exceeded")
            if len(reports) > 1:
                row["source"] = source
            elif not include_ids:
                row.pop("test_id")
            rows.append(row)
        count = len(rows) - start
        if not count:
            local.append("No tests found")
        entry = {"id": source, "format": kind, "total": count}
        if local:
            entry["warnings"] = local
            warnings.extend(local)
        sources.append(entry)
    summary = summarize(rows)
    if len(reports) > 1:
        summary["sources"] = sources
    if warnings:
        summary["warnings"] = warnings
    return summary
