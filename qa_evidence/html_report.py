"""Static, offline report with no active content or remote resources."""
from html import escape

from . import __version__

STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#f1f5f7;color:#172f43;font:15px/1.55 system-ui,sans-serif}
main{max-width:1150px;margin:auto;padding:32px 4vw}
header{background:#123047;color:white;border-radius:16px;padding:26px 30px}
header small{color:#86e0cd;font-weight:700;letter-spacing:.14em}
h1{font-size:clamp(26px,4vw,40px);margin:8px 0 18px;line-height:1.2}
h2{font-size:20px;margin:0 0 14px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(105px,1fr));gap:10px}
.stat{border-left:2px solid #7495a7;padding-left:12px;color:#dce9ef}
.stat strong{display:block;font-size:28px;color:white}
.stat.passed{border-color:#61e5bc}.stat.failed{border-color:#ff9687}
section{background:white;border:1px solid #dbe3ea;border-radius:14px;padding:22px;margin:18px 0}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;text-align:left}
th,td{padding:11px 10px;border-bottom:1px solid #e5ebef;vertical-align:top}
th{color:#456071;font-size:13px;background:#f5f8fa}
td{overflow-wrap:anywhere}tr:last-child td{border:0}
.tag{display:inline-block;background:#e6eef7;color:#224569;padding:2px 9px;
border-radius:8px;font-size:13px;font-weight:650;white-space:nowrap}
.passed,.recovered{background:#dbf6ec;color:#095841}
.failed,.regression,.persistent_failure{background:#ffe6e0;color:#982f21}
.unknown,.inconclusive,.ambiguous,.notice{background:#fff2cc;color:#704300}
.stat{background:none;color:#dce9ef}
code,pre{font:13px/1.6 ui-monospace,monospace}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f5f8fa;padding:12px}
summary{color:#086957;cursor:pointer;font-weight:600}
details{min-width:110px;max-width:420px}details[open]{min-width:180px}
.bar{display:grid;grid-template-columns:145px 1fr 52px;align-items:center;gap:12px;margin:8px 0}
meter{width:100%;height:20px;accent-color:#087769}meter::-webkit-meter-optimum-value{background:#087769}
.bar b{text-align:right}
footer,p{font-size:14px;color:#496274}
@media(max-width:600px){main{padding:12px}section,header{padding:14px}.bar{grid-template-columns:120px 1fr 38px}}
@media print{body,header,.stat,.stat strong,header small{background:white;color:#111}
main,section,header{padding:0}section{border:0}.scroll{overflow:visible}
tr,pre{break-inside:avoid}table,code{font-size:10px}details{min-width:0}h2{break-after:avoid}}
"""


def text(value):
    return escape(str(value), quote=True)


def label(value):
    return text(value.replace("_", " ").capitalize())


def tag(value):
    if value is None:
        return "&mdash;"
    return f'<span class="tag {text(value)}">{label(value)}</span>'


def table(columns, rows):
    headings = "".join(f'<th scope="col">{col}</th>' for col in columns)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>"
                   for row in rows)
    return (f'<div class="scroll"><table><thead><tr>{headings}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def test_cells(row):
    evidence = text(row["evidence"])
    details = (f"<details open><summary>Evidence</summary><pre>{evidence}</pre></details>"
               if evidence else "&mdash;")
    return (tag(row["status"]), text(row["name"]), text(row.get("source", "1")),
            label(row["category"]), details, f'<code>{text(row["fingerprint"])}</code>')


def comparison_block(diff):
    match = "legacy test names" if diff["matching"] == "name" else "stable test IDs"
    counts = " &middot; ".join(
        f"{label(key)} <b>{text(value)}</b>" for key, value in diff.items()
        if key not in ("matching", "changes", "baseline_total", "current_total")
        and (value or key in ("regressions", "recovered", "persistent_failures")))
    rows = ((tag(c["change"]), text(c["name"]), tag(c["previous_status"]),
             tag(c["current_status"])) for c in diff["changes"])
    changes = table(["Change", "Test", "Baseline", "Current"], rows) if diff["changes"] else ""
    return (f'<section><h2>Regression comparison</h2><p>Baseline of {text(diff["baseline_total"])} '
            f'tests matched by {match}.</p><p>{counts}</p>{changes}</section>')


def render(summary):
    total = summary["total"]
    parts = [f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Test evidence | QA Evidence Kit</title><style>{STYLE}</style></head>
<body><main><header><small>QA EVIDENCE KIT &nbsp; / &nbsp; v{__version__}</small>
<h1>Test execution summary</h1><div class="grid">"""]
    for key in ("total", "passed", "failed", "skipped", "unknown"):
        count = total if key == "total" else summary["statuses"].get(key, 0)
        parts.append(f'<div class="stat {key}">{label(key)}<strong>{text(count)}</strong></div>')
    parts.append("</div></header>")
    for warning in summary.get("warnings", []):
        parts.append(f'<section class="notice">{text(warning)}</section>')
    if "comparison" in summary:
        parts.append(comparison_block(summary["comparison"]))
    if "sources" in summary:
        rows = ((text(s["id"]), text(s["format"]), text(s["total"]),
                 text(", ".join(s.get("warnings", [])))) for s in summary["sources"])
        parts.extend(["<section><h2>Input reports</h2>",
                      table(["Source", "Format", "Tests", "Warnings"], rows), "</section>"])
    parts.append("<section><h2>Evidence categories</h2>")
    for key, count in sorted(summary["categories"].items(), key=lambda item: -item[1]):
        parts.append(f'<div class="bar"><span>{label(key)}</span>'
                     f'<meter aria-label="{text(key)}" max="{text(total)}" value="{text(count)}"></meter>'
                     f'<b>{text(count)}</b></div>')
    parts.append("<p>Patterns describe observed evidence. They do not establish root cause.</p></section>")
    if total:
        parts.append("<section><h2>Test evidence</h2>")
        parts.append(table(["Status", "Test", "Source", "Category", "Details", "Fingerprint"],
                           map(test_cells, summary["tests"])))
        parts.append("</section>")
    for field in ("ai_advice_unverified", "ai_warning"):
        if field in summary:
            parts.append(f'<section><h2>Unverified AI advice</h2><pre>{text(summary[field])}</pre></section>')
    parts.append("<footer>Local report. Evidence may contain confidential information. "
                 "Review before sharing.</footer></main></body></html>")
    return "\n".join(parts) + "\n"
