# Dev Switch Task

**A local-first coding-agent continuity controller.**

Dev Switch Task runs approved coding tasks through supported coding-agent CLIs, monitors their structured output, and can move to the next preconfigured route when it identifies a provider/model quota failure. It records local run status and logs, and can pass a handoff instruction to the next agent so it inspects the existing project state before continuing.

> **Status: experimental / developer preview.** This repository is an early CLI prototype, not a production-ready orchestration service. It does not yet expose a stable REST API, MCP server, desktop UI, or universal provider adapter.

## Product direction

Dev Switch Task is intended to be the coding execution and continuity layer that an external AI orchestrator can call. The orchestrator remains responsible for planning and delegating work; Dev Switch Task handles supported coding-agent execution, route fallback, handoff, local run records, and verification hooks.

The long-term goal is to let users configure many provider/model routes and coding-agent adapters. The current implementation is narrower: it supports the OpenCode and Kilo command-line engines and validates a bounded list of routes. Provider compatibility depends on the installed CLI and its configured provider/model IDs.

## Current capabilities

- Ordered OpenCode and Kilo CLI routes.
- Structured JSON event monitoring for recognized quota errors.
- Conservative fallback: ordinary errors, authentication failures, unconfirmed completion, and task-contract changes do not trigger fallback.
- Allowance grouping to avoid retrying routes believed to share an exhausted quota.
- Explicit interactive confirmation before starting a run.
- A task-contract file (`DEV_SWITCH_TASK.md`) and optional project-relative Python verifier.
- Local run status, JSONL event logs, stderr logs, and a read-only live viewer.
- Dry-run configuration checks and built-in self-tests.

## Requirements

- Python 3.11 or newer.
- OpenCode CLI and/or Kilo CLI installed and authenticated.
- At least one model route available through the selected CLI.
- A coding project containing `AGENTS.md` and `PROGRESS.md`.

No third-party Python packages are required by the current CLI prototype.

## Quick start

1. Clone this repository.
2. Install and sign in to the coding CLI(s) you intend to use.
3. From the repository root, run setup against the project you want the agents to edit:

   ```bash
   python src/dev_switch_task.py --project /path/to/your/project setup
   ```

4. Follow the prompts to add exact provider/model IDs from your CLI's model list. Only add routes whose usage and charges you understand and are authorized to use.
5. In the target project, create or review `AGENTS.md` and `PROGRESS.md`, then edit the generated `DEV_SWITCH_TASK.md` with one explicitly approved task and its acceptance criteria.
6. Validate the configuration without launching an agent:

   ```bash
   python src/dev_switch_task.py --project /path/to/your/project dry-run
   ```

7. Start only when ready:

   ```bash
   python src/dev_switch_task.py --project /path/to/your/project run
   ```

8. Inspect status and logs after each run:

   ```bash
   python src/dev_switch_task.py --project /path/to/your/project status
   python src/dev_switch_live.py --project /path/to/your/project
   ```

The controller stores its state under the user's home directory in `.local-mcp-dev-switch/`, separated by project path. Run logs may contain source snippets and agent output; protect this directory accordingly.

## Tests

Run the built-in tests:

```bash
python src/dev_switch_task.py self-test
python src/dev_switch_legacy.py self-test
python src/dev_switch_live.py --self-test
```

Or run the repository test suite:

```bash
python -m unittest discover -s tests -v
```

## Important safety and usage notes

- **Review every route.** The current `approved_no_extra_cost` field is an explicit user assertion, not an API-enforced spending cap or billing guarantee.
- **Quota detection is heuristic.** Providers and CLIs expose different error formats. A missed or misclassified error is possible.
- **No universal quota visibility.** The controller cannot reliably know every account's remaining balance or shared allowance.
- **Agents can edit project files.** The interactive `RUN` confirmation is not a sandbox. Close competing coding sessions and use version control / backups.
- **Handoff is not session cloning.** A fallback agent receives an instruction to inspect the working tree and progress files; it does not inherit the prior agent's full conversation or internal tool state.
- **Verification is not a release guarantee.** A passing configured verifier still requires human review.
- **Interrupted runs retain a lock.** Inspect running processes before manually clearing a stale lock. Never remove it while an agent or verifier may still be active.
- Do not commit API keys, provider credentials, local run logs, project task files, or private source code to a public repository.

See [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) and [docs/ROADMAP.md](docs/ROADMAP.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Please open an issue before adding a new coding-agent adapter or changing quota classification behavior.

## License

Dev Switch Task is released under the [MIT License](LICENSE).
