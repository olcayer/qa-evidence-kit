# Architecture and roadmap

Report file → bounded parser → normalized records → evidence labels → aggregate summary → optional AI advice → JSON output.

Python standard library minimizes installation and supply-chain complexity. The AI boundary accepts aggregate counts only. The CLI does not execute model output or follow attachment paths. Input size is limited to 10 MB; XML DTDs are rejected. This is not a hardened sandbox. Run untrusted inputs in an isolated environment.

Future work: real-world sanitized fixtures, additional report dialects, longitudinal comparison, evaluation dataset, stronger schema validation and community feedback. These are planned, not implemented.
