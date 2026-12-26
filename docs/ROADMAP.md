# Roadmap

The roadmap follows the product principle: **the external orchestrator plans; Dev Switch Task executes and maintains coding continuity.**

## Release 0.1 — publishable CLI preview

- Document current OpenCode/Kilo behavior and limitations.
- Keep a reproducible local test suite.
- Add repository hygiene, security guidance, and CI.
- Establish a stable command-line entry point.

## Next — execution core

- Extract engine-specific subprocess behavior behind a documented adapter interface.
- Replace hard-coded route assumptions with a provider/model registry and user-defined allowance groups.
- Add structured job IDs, lifecycle states, cancellation, timeout handling, and robust process cleanup.
- Improve recovery and handoff artifacts (task contract, changed-file summary, last verified checkpoint, test results).
- Add deterministic fixtures for provider-specific quota/error classification.

## Integration layer

- Publish a versioned local job API and CLI contract.
- Add an MCP interface after the job lifecycle and permission model are stable.
- Add orchestrator adapters only when their external interfaces can be tested and maintained.

## Later

- Optional desktop dashboard for routes, active jobs, logs, and approvals.
- Stronger execution isolation and policy-based budgets.
- More coding-agent adapters and provider capability metadata.

## Non-goals

- Replacing the user's existing orchestrator.
- Becoming a general-purpose multi-agent planning framework.
- Claiming universal provider compatibility or exact quota visibility without provider-supported evidence.
