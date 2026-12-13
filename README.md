# QA Evidence Kit

Local-first test evidence analysis for JUnit XML and Playwright JSON, with optional aggregate-only AI investigation advice. Independent, MIT-licensed, and free to run offline. Initial preview (0.1.0).

## Why

Teams using multiple test frameworks need consistent evidence without sending raw logs to a model. This CLI normalizes outcomes, identifies observable error patterns, and produces machine-readable JSON. Unlike AI-first triage, the optional model receives only counts, never test names or error messages. This is a deliberate privacy/utility trade-off, not a claim of unique functionality.

## Quick start

Python 3.10+; no runtime dependencies. From the extracted repository root:

```sh
python -m qa_evidence examples/junit.xml --format junit
python -m qa_evidence examples/playwright.json --format playwright --output report.json
python -m unittest discover -s tests -v
```

Optional installation: `python -m pip install .` (build dependencies may require network access). Then use `qa-evidence` instead of `python -m qa_evidence`.

## Real reports

Generate Playwright JSON using its JSON reporter, then pass the report path with `--format playwright`. For Cypress or other runners, configure a JUnit reporter and pass one XML report with `--format junit`. The bundled reports are synthetic examples, not captured production runs. JUnit namespaces and nonstandard retry extensions are not supported. Playwright outcomes follow the report's expected/unexpected/flaky/skipped semantics; expected failures may therefore count as passed.

Output contains status counts, evidence category counts and individual test records. Categories are observed patterns, not confirmed root causes. Retry recovery is not proof of intermittent product behavior. Fingerprints group identical redacted messages and categories, not proven shared defects.

Use `--fail-on-failure` to return exit code 1 for failed or unknown outcomes. Exit code 2 indicates an input/output error. Default exit code 0 means analysis completed, not that tests passed. Preserve the original test runner exit status in CI.

## Optional AI

Set `OPENAI_API_KEY` and `OPENAI_MODEL` in your shell environment (choose a model available to your account that supports Chat Completions). The `.env.example` file is documentation only; it is not automatically loaded.

```sh
python -m qa_evidence examples/junit.xml --format junit --ai
```

AI is disabled by default. The opt-in request goes to OpenAI over HTTPS and includes aggregate counts only. API usage may cost money. Advice is unverified, never executed, and does not affect the gate. A failed API request leaves the local result intact. Do not use sensitive reports without authorization. Local output can still contain confidential information: redaction is best-effort, not a data-loss-prevention system.

## Docker (optional)

```sh
docker build -t qa-evidence-kit .
docker run --rm -v "$(pwd)/examples:/reports:ro" qa-evidence-kit /reports/junit.xml --format junit
```

The mount example uses a POSIX shell; adjust the path for your platform.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [architecture](docs/architecture.md), and [verification](docs/verification.md). This is an initial release candidate, not a mature or independently audited product. No adoption or external contributor claims are made.
