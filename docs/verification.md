# Local verification for v0.2.0

13 December 2026, branch `dev/v0.2.0`, implementation and examples at `01afc68`. Documentation follows in a separate commit.

## Baseline and automated tests

At tag `v0.1.0` (`732472e`), all 10 original tests passed on Windows Python 3.14.8 before implementation. The first sandboxed invocation had four temporary directory permission errors. A rerun with filesystem access passed without changes to the tests.

The final suite contains 57 tests. See [verbose Windows 3.14 output](test-results.txt). The other five runs used the same suite.

| Local platform | Interpreter | Result |
| --- | --- | --- |
| Windows | CPython 3.10.22 | 57 passed |
| Windows | CPython 3.12.12 | 57 passed |
| Windows | CPython 3.14.8 | 57 passed |
| Linux container | CPython 3.10.22 | 57 passed |
| Linux container | CPython 3.12.16 | 57 passed |
| Linux container | CPython 3.14.11 | 57 passed |

Run `python -m unittest discover -s tests -v` from the repository root. Linux checks used Python slim images running as 65534:65534, with read-only source, tests and example mounts, a temporary writable test directory and disabled container networking. Docker image acquisition and temporary Windows interpreter provisioning used network access.

## End-to-end checks passed

- Original JUnit JSON matched the v0.1.0 sample. The CLI reproduced baseline.json, comparison.json and comparison.html under a temporary directory. Normal completion returned 0, the confirmed regression returned 1 and invalid input returned 2 without producing an output file.
- Six baseline tests and seven current tests produced three passes, three failures and one skip. Comparison showed one regression, one recovery, two persistent failures, one new test and two unchanged tests.
- Built the wheel without fetching build dependencies, installed into a temporary environment and ran the installed command outside the checkout. Metadata and package version agreed. Output matched the legacy sample.
- Built the application image locally with Docker Engine 29.10.1. Verified configured user 65534:65534. Ran with networking disabled, read-only root and input mount and a separate writable output mount. Mixed input produced six rows, three failures and two persistent failures against the legacy sample.
- Opened the generated synthetic HTML in offline Chrome using local Playwright automation at widths 1,280 and 375 pixels. Checked summary counters, seven evidence rows, expandable details and absence of page-level overflow. Wide tables scroll horizontally on narrow screens. Only the local file was requested.
- Tested synthetic redaction, escaped HTML, input limits, malformed data, output collisions, exact aggregate request content, redirect rejection, timeouts, malformed responses and AI gate independence. AI HTTP transport was mocked. No real credentials or live model calls were needed.

## Final pre-push review

The final review added a malformed Unicode case to the mocked AI fallback test. Advice that cannot be encoded as UTF-8 now produces a warning before rendering. All 57 tests passed again on Windows Python 3.14 and Linux Python 3.10, 3.12 and 3.14. The CLI, Docker and offline browser checks passed again.

See the pull request checks for hosted GitHub Actions results. No live AI service, production reporter fixture, external audit or large-scale performance benchmark was used. These results do not establish compatibility with all reporter dialects.
