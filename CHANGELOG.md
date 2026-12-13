# Changelog

## 0.2.0 &mdash; Evidence Reporting and Regression Analysis (pending release)

- Combine JUnit XML and Playwright JSON with per-source counts and bounded inputs.
- Generate self-contained offline HTML from the same evidence as JSON.
- Save deterministic test IDs and compare against earlier summaries, including legacy v0.1.0 JSON. Gate confirmed regressions separately.
- Warn on empty inputs and Playwright execution errors. Added `--fail-on-empty`. The existing failure gate now includes Playwright execution errors.
- Expanded redaction can change displayed messages and fingerprints. Added input validation, output collision checks and strict aggregate-only AI validation. Spell out CLI flags in full.
- Added synthetic comparison fixtures, offline transport tests and installed CLI and container checks. No runtime dependencies added.

## 0.1.0 &mdash; Initial preview

- JUnit and Playwright normalization, evidence labels, fingerprints and JSON output.
- Optional aggregate-only AI advice and failure gate.
- Synthetic fixtures, automated tests, CI configuration and Docker recipe.
