# Dev Switch Task — Roadmap

**Our vision:** Bring your own orchestrator. Bring your own agents. Bring your own API keys. Dev Switch Task handles the coding.

Dev Switch Task is being developed into a coding execution and continuity engine that allows external AI orchestrators to delegate coding work without having to manage the underlying coding agents, provider routes, failover, and task recovery themselves.

This roadmap describes planned development. Features listed below are not necessarily implemented yet.

## Phase 1 — Foundation and Security

**Current release: v0.1.0 — Experimental CLI Preview**

- [x] Initial public GitHub release.
- [x] MIT licensing.
- [x] OpenCode and Kilo CLI support.
- [x] Basic quota detection and route failover.
- [x] Task handoff and local run tracking.
- [x] Initial automated tests and CI.

**Planned improvements:**
- Automated secret scanning and security checks.
- Stronger process permissions and execution safety.
- Better recovery from interrupted jobs.
- Improved logging and error reporting.
- More comprehensive test coverage.

## Phase 2 — Core Execution Engine

Turn the existing prototype into a modular coding execution engine.

- Create a universal coding-job interface.
- Support job submission, status, cancellation, pause and resume.
- Improve agent and provider adapter architecture.
- Replace fixed route assumptions with configurable route management.
- Support user-defined provider accounts and allowance groups.
- Improve failover decisions and task continuity.
- Add verification checkpoints and execution results.

## Phase 3 — API and Orchestrator Integration

Allow external AI orchestrators to use Dev Switch Task as their coding execution backend.

- Build a versioned local REST API.
- Provide structured job submission and status responses.
- Support job lifecycle management.
- Add authentication and permission controls.
- Introduce an MCP server.
- Develop integrations for external orchestrators.
- Allow orchestrators to retrieve results and verified artifacts.

**Goal:** An orchestrator should be able to delegate a coding task to Dev Switch Task and monitor its execution without managing individual coding agents.

## Phase 4 — GUI Dashboard

Build a clean developer operations dashboard without turning Dev Switch Task into another AI chatbot.

Planned sections:

- **Dashboard:** Active jobs, system health, completed work and failures.
- **Jobs:** Submit, inspect, pause, resume and cancel coding jobs.
- **Agents & Routes:** Configure coding agents, provider routes and model choices.
- **Activity:** Live logs, failovers, handoffs and execution history.
- **Settings:** Projects, permissions, verification and integrations.

The GUI, CLI, API and MCP interfaces will all communicate with the same execution engine.

## Phase 5 — Expanded Provider and Agent Ecosystem

Make Dev Switch Task flexible enough to support a broad range of coding environments.

- Expand coding-agent adapters.
- Support configurable provider and model routes.
- Improve account and allowance management.
- Add provider capability detection.
- Improve cost and usage tracking where supported.
- Make integrations easier for developers to extend.

The goal is flexible configuration rather than an arbitrary fixed route limit.

## Long-Term Vision

Dev Switch Task becomes a reliable execution layer for AI-powered software development.

External orchestrators handle planning, reasoning and delegation. Dev Switch Task handles coding-agent execution, provider routing, failover, continuity, verification and results.

Users should be able to run it locally or remotely and connect it to the orchestration systems they already use.

## Project Principles

1. **Bring your own orchestrator.** We are not trying to replace existing orchestration platforms.
2. **Bring your own agents.** Support different coding-agent engines through adapters.
3. **Bring your own provider routes.** Users control their accounts and model choices.
4. **Continuity matters.** A failed route should not automatically mean lost progress.
5. **Verification matters.** Completed work should be checked, not merely reported.
6. **Modularity matters.** The GUI, CLI, API and MCP should share one execution engine.

---

*This roadmap is subject to change as the project develops. Contributions, feedback and ideas are welcome.*
