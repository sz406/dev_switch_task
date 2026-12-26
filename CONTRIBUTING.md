# Contributing

Thanks for helping improve Dev Switch Task.

## Before opening a pull request

- Open an issue first for new coding-agent engines, provider routing behavior, or changes to quota classification.
- Keep provider credentials, API keys, local logs, private project files, and personal data out of commits.
- Add or update deterministic tests for every behavior change.
- Do not weaken conservative fallback behavior to make a test pass.
- Update `README.md` and `docs/KNOWN_LIMITATIONS.md` when user-visible behavior or support claims change.
- Run all commands in the README test section.

## Development setup

Python 3.11+ is required. The current prototype has no third-party runtime dependencies.

```bash
python -m unittest discover -s tests -v
python -m py_compile src/*.py
```

## Pull requests

Describe the problem, the behavior change, tests run, platform(s) tested, and any compatibility or security implications. Do not include real provider credentials or private agent transcripts in test fixtures.
