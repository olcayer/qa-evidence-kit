# Security policy

Report issues against the current preview with the exact version and platform. The v0.2.0 work on this branch is pending publication. Use GitHub private vulnerability reporting if enabled. Otherwise request a private contact channel without posting sensitive details. Never attach private test data, credentials or generated reports to public issues.

## Trust boundaries

- Use synthetic data for development. Treat reports, baseline files and model responses as untrusted. The tool reads local files in memory and ignores attachment paths. It rejects XML DTDs and entity declarations. [Resource limits](docs/architecture.md) are safeguards, not a sandbox.
- Prefer an isolated non-root process, read-only input mount and disabled networking for untrusted input. Use trusted output directories. Restrict access to report files and console logs.
- Redaction is best-effort. Paths, identifiers and confidential text may remain in names and messages. Hashes can be correlated. Review local JSON and HTML before sharing. The HTML renderer escapes dynamic text, uses embedded CSS and contains no scripts or external assets.
- AI is off by default. Only explicit `--ai` requests advice from OpenAI. Counts can expose test volume and failure distribution. Use authorized credentials and a trusted model setting. The API key is used for HTTP authentication. Test names, raw logs, fingerprints, source paths and baseline data are excluded from the model payload.
- Advice is unverified and never executed. Do not follow recommendations without independent review. Transport errors produce a generic warning and leave the deterministic result available.

No independent security audit has been performed.
