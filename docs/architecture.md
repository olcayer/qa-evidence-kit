# Architecture and output contract

The CLI validates paths, aggregates normalized records, optionally compares a baseline, optionally requests advice and writes JSON and HTML from the same summary. Local counts and comparisons alone determine the exit code. No database, server, stored history or automatic upload is involved.

| Module | Responsibility |
| --- | --- |
| core | Bounded input, JUnit and Playwright parsing, redaction, classification and hashing |
| aggregation | Resolve explicit inputs, enforce combined limits and track sources |
| comparison | Validate previous JSON, match identities and classify transitions |
| ai | Validate a fresh aggregate-only payload and return bounded, untrusted advice |
| html_report | Escape dynamic text and render static HTML with embedded CSS |
| __main__ | CLI syntax, file handling, warnings and gates |

## JSON fields

The [original sample](../examples/sample-output.json) shows the single-report contract. The [comparison](../examples/comparison.json) shows the extended contract.

- `total`, `statuses`, `categories` and `tests` always describe the current execution. Absent counter keys mean zero.
- Test records carry `name`, `status`, `category`, `evidence` and `fingerprint`. Names and messages are redacted and truncated to 2,000 characters. A fingerprint is the first 16 hex characters of SHA-256 over the category, a newline and the displayed message. A redaction change can change the fingerprint.
- Retry recovery takes precedence. Failed evidence is classified in network, timeout, assertion order, falling back to unknown. Other outcomes use none.
- `test_id` is SHA-256 over a compact JSON array containing framework, ordered suite titles, and either JUnit class and case name or Playwright spec title and project. The raw identity is hashed before display redaction. Hashes are linkable and do not anonymize data.
- Multiple inputs add `sources` with opaque IDs, formats, counts and optional warnings. Each test references its `source`. IDs indicate input order and never determine matching.
- Optional fields include `warnings`, `comparison`, `ai_warning` and `ai_advice_unverified`.

## Comparison

Baseline rows require a name, supported status and category. All IDs must be present and valid or all absent. Totals and both counters must match the records. Baseline advice and evidence messages are ignored. The comparison uses sorted identity groups. With legacy baselines it uses matching display names and treats masked or potentially truncated names as ambiguous. Legacy matches can be less reliable across suites.

| Previous | Current | Classification |
| --- | --- | --- |
| Passed | Failed | Regression |
| Failed | Passed | Recovered |
| Failed | Failed | Persistent failure |
| Passed or failed | Skipped | Newly skipped |
| Skipped | Passed | Resumed |
| Skipped | Failed | Newly observed failure |
| Same pass or skip | Same | Unchanged |
| Either matched outcome unknown | Any | Inconclusive |
| Absent | Present | New |
| Present | Absent | Missing |
| Duplicate on either side | Any | Ambiguous group |

The comparison contains both totals, matching mode, counters and a changes list excluding unchanged tests. Null status denotes no unique record on that side. Counts of ambiguous groups refer to identities, not individual executions. A retry recovery remains a pass for comparison.

## Boundaries

- At most 100 current files, 10,000,000 bytes each, 50,000,000 bytes combined and 100,000 current tests.
- A separate baseline allows 50,000,000 bytes and 100,000 tests. Expanded output can exceed the baseline limit. Split very large runs into comparable subsets.
- Suite nesting is limited to 100 levels. Shared suite paths and Playwright specification titles have an 8,192-character bound.
- Reports are parsed in memory. Bounds reduce resource use but do not guarantee a fixed memory footprint. Isolate untrusted reports.
- Outputs are replaced atomically per file. Multiple destinations do not form a single transaction. An error can leave an earlier output in place. Always check the exit status.
- AI receives a validated projection with no per-test records, comparison or sources. Redirects are blocked. The request timeout is 30 seconds, response size is limited to 1,000,000 bytes and advice to 4,000 characters.
