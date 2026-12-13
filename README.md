# QA Evidence Kit v0.2.0 &mdash; Evidence Reporting and Regression Analysis

Turn JUnit XML and Playwright JSON into local evidence, compare two runs and open a self-contained HTML report. MIT licensed. Python 3.10+ with no runtime dependencies. Analysis works offline. AI advice is optional and disabled by default.

## Try the synthetic example

From the repository root, run these commands in order.

```sh
python -m qa_evidence --junit examples/junit.xml --playwright examples/playwright.json --output baseline.json
python -m qa_evidence --junit examples/current.xml --playwright examples/playwright.json --baseline baseline.json --output report.json --html report.html
```

Open `report.html` locally. The baseline has six tests. Of seven current tests, three passed, three failed and one was skipped. The cart addition regressed and the total recovered. Two failures persisted. The receipt test is new. Compare with the bundled [HTML](examples/comparison.html) and [JSON](examples/comparison.json).

Optional installation with `python -m pip install .` provides `qa-evidence` in place of `python -m qa_evidence`. Installing build requirements may need network access. Running from source needs only Python.

## Inputs and outputs

```sh
python -m qa_evidence examples/junit.xml --format junit
python -m qa_evidence examples/playwright.json --format playwright --output report.json
python -m qa_evidence examples/junit.xml --format junit --include-ids --output baseline.json
python -m qa_evidence examples/current.xml --format junit --baseline baseline.json --fail-on-regression
```

The last example intentionally exits 1. For shards use `qa-evidence a.xml b.xml --format junit`. For mixed executions repeat `--junit PATH` and `--playwright PATH` as needed. Choose one syntax per invocation. JUnit inputs are processed first in named mode, then Playwright, preserving order within each format. Repeated resolved paths are rejected. Distinct reports retain every execution, including repeated test names. An invalid input aborts analysis.

JSON goes to stdout unless you supply `--output PATH`. Add `--html PATH` for an offline, printable HTML copy with expandable evidence. Use different paths for each output, input and baseline. Create output directories first. Existing output files can be replaced. Keep private reports out of version control, for example under the ignored `output/` directory.

The single-report JSON keeps the v0.1.0 fields. Use `--include-ids` when saving a new single-report baseline. Combined and comparison outputs include IDs automatically. See [architecture and output fields](docs/architecture.md).

## Interpreting results

Use Playwright's JSON reporter or a standard JUnit XML reporter. Playwright expected outcomes (including expected failures) count as passes. Flaky outcomes count as passes with retry recovery. Unexpected outcomes fail. Missing or unsupported outcomes are unknown. JUnit failure and error elements fail. Namespaces and custom retry extensions are unsupported.

Choose a baseline from a comparable suite, project and environment. A regression requires a matched pass followed by a failure. A failing new test is listed as new with a failed status. Missing means absent from the supplied reports. Changed suite names or projects can prevent matching. Duplicate identities are ambiguous. Older summaries use conservative name matching. Only the supplied pair of executions is compared.

Categories describe observed patterns. Fingerprints group equivalent redacted evidence. Neither establishes a defect or its cause. A retry recovery alone cannot establish product instability.

## CI gates

| Option | Returns 1 when |
| --- | --- |
| `--fail-on-failure` | A test failed, an outcome is unknown or Playwright reported a top-level execution error |
| `--fail-on-empty` | The combined test count is zero |
| `--fail-on-regression` | At least one matched pass became a failure. Requires `--baseline` |

Gates combine with logical OR. Reports are produced before gate evaluation. Exit 0 means analysis completed without triggering a selected gate. Argument, parsing and I/O errors return 2. Empty inputs and Playwright execution errors generate warnings even without gates. Preserve the test runner's exit status in CI, including setup failures outside the report.

## Privacy and optional AI

Without `--ai`, the tool makes no AI request, even with credentials configured. For authorized use, set `OPENAI_API_KEY` and `OPENAI_MODEL` in the shell and explicitly add `--ai`. Choose a compatible Chat Completions model. The application does not load `.env` files. Usage may cost money.

Only current total, status counts and category counts are included as evidence in the HTTPS request to OpenAI, alongside a fixed instruction and configured model. Counts can still be sensitive. Advice is unverified, never executed and cannot change a gate. Failures leave local results available. Redaction is best-effort. Inspect all local JSON and HTML before sharing. See [security](SECURITY.md).

## Docker

After building the image, the analysis can run with networking disabled. This example uses a POSIX shell and a read-only mount. The container runs as UID and GID 65534. To avoid host write-permission issues, redirect JSON on the host.

```sh
docker build -t qa-evidence-kit .
docker run --rm --network none --read-only -v "$PWD/examples:/in:ro" qa-evidence-kit /in/junit.xml --format junit > report.json
```

For HTML, mount a separate folder writable by UID 65534 using `-v "$PWD/output:/out"` before the image name and add `--html /out/report.html` after the input arguments. Adjust mount syntax for your platform.

## Development

Run `python -m unittest discover -s tests -v`. See [verification](docs/verification.md), [contributing](CONTRIBUTING.md), [release checklist](docs/publishing.md) and [changelog](CHANGELOG.md). The examples are synthetic. No independent security audit is claimed.
