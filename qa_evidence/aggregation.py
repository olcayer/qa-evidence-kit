"""Combine independent executions without deduplicating tests."""
from pathlib import Path

from .core import ReportError, load, summarize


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
    if len({Path(path).resolve() for _, path in reports}) != len(reports):
        raise ReportError("Duplicate input path")
    return reports


def aggregate(reports):
    rows, warnings = [], []
    for kind, path in reports:
        rows.extend(load(path, kind, warnings))
    summary = summarize(rows)
    if warnings:
        summary["warnings"] = warnings
    return summary
