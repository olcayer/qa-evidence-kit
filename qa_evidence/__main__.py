"""Local evidence CLI."""
import argparse
import json
import os
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from .ai import advise
from .aggregation import aggregate, resolve_inputs
from .comparison import baseline_rows, compare
from .core import EXECUTION_ERROR, ReportError
from .html_report import render


def arguments(argv):
    parser = argparse.ArgumentParser(allow_abbrev=False, description="Analyze test evidence locally")
    parser.add_argument("report", nargs="*")
    parser.add_argument("--junit", action="append", default=[])
    parser.add_argument("--playwright", action="append", default=[])
    parser.add_argument("--format", choices=["junit", "playwright"])
    parser.add_argument("--output", help="Write JSON to a file instead of stdout")
    parser.add_argument("--html", help="Also write standalone offline HTML")
    parser.add_argument("--baseline", help="Compare with QA Evidence Kit JSON")
    parser.add_argument("--fail-on-regression", action="store_true")
    parser.add_argument("--include-ids", action="store_true", help="Save stable IDs for baseline matching")
    parser.add_argument("--ai", action="store_true", help="Send aggregate counts to OpenAI")
    parser.add_argument("--fail-on-failure", action="store_true")
    parser.add_argument("--fail-on-empty", action="store_true")
    return parser.parse_args(argv)


def check_paths(inputs, outputs):
    seen = [Path(path).resolve() for path in inputs]
    for output in filter(None, outputs):
        dest = Path(output).resolve()
        if not dest.parent.is_dir():
            raise ReportError("Output directory must exist")
        if dest in seen or (dest.exists() and any(dest.samefile(p) for p in seen if p.exists())):
            raise ReportError("Use distinct input and output files")
        if dest.exists() and not dest.is_file():
            raise ReportError("Expected a regular output file")
        seen.append(dest)


def write_file(path, content):
    with tempfile.NamedTemporaryFile(dir=Path(path).parent, delete=False) as stream:
        try:
            stream.write(content.encode("utf-8"))
            stream.close()
            os.replace(stream.name, path)
        finally:
            stream.close()
            Path(stream.name).unlink(missing_ok=True)


def execute(args):
    if args.fail_on_regression and not args.baseline:
        raise ReportError("--fail-on-regression requires --baseline")
    reports = resolve_inputs(args)
    inputs = [path for _, path in reports]
    if args.baseline:
        inputs.append(args.baseline)
    check_paths(inputs, [args.output, args.html])
    summary = aggregate(reports, args.include_ids or bool(args.baseline))
    if args.baseline:
        summary["comparison"] = compare(baseline_rows(args.baseline), summary["tests"])
    warnings = summary.get("warnings", [])
    if args.ai:
        try:
            summary["ai_advice_unverified"] = advise(summary)
        except Exception:
            summary["ai_warning"] = "AI request failed; local evidence remains available."
    result = json.dumps(summary, indent=2, ensure_ascii=True) + "\n"
    if args.html:
        page = render(summary)
        write_file(args.html, page)
    if args.output:
        write_file(args.output, result)
    else:
        print(result, end="")
    failed = any(summary["statuses"].get(s) for s in ("failed", "unknown"))
    execution_error = EXECUTION_ERROR in warnings
    return int((args.fail_on_failure and (failed or execution_error))
               or (args.fail_on_empty and not summary["total"])
               or (args.fail_on_regression and summary["comparison"]["regressions"] > 0))


def main(argv=None):
    args = arguments(argv)
    try:
        return execute(args)
    except ReportError as exc:
        print(f"Unable to process report: {exc}", file=sys.stderr)
    except OSError:
        print("Check input files and output directory permissions.", file=sys.stderr)
    except (ValueError, TypeError, AttributeError, LookupError, RecursionError, ET.ParseError):
        print("Malformed report. Check format, encoding and structure.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
