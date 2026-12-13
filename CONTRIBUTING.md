# Contributing

Open an issue describing the problem and expected behavior. Use synthetic or explicitly authorized, sanitized examples only. Create a branch, add regression tests, run `python -m unittest discover -s tests -v`, and submit a focused pull request. Explain limitations and security implications. Do not include credentials, private reports or proprietary code. Contributions are submitted under the MIT license. Maintainers should review changes before merging.

Keep tests offline and use synthetic fixtures only for automated checks. Mock AI transport and verify the complete outgoing data shape. Preserve the v0.1.0 single-report JSON fixture. If intentionally changing report rendering, regenerate the synthetic comparison examples from the repository root using the README commands with output paths under examples. Review the diff and run the complete suite before submitting.
