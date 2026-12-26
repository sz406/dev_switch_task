# DEVELOPMENT ASSIGNMENT — v0.7 Phase 2

## 1. Approval and scope

The human reviewer has reviewed the Phase 1 approval evidence and recommends accepting Phase 1.

Upon explicit local user approval, implement v0.7 Phase 2: Intelligent Planning, Dependency Validation, Local Model Boundary and Dry-Run Preview.

Implement Phase 2 only. Do not begin Phase 3 or enable autonomous tool execution.

## 2. Required reading

Review all existing project instructions and architecture before modifying source:

- AGENTS.md
- V07_DESIGN.md
- V07_IMPLEMENTATION_PLAN.md
- V07_THREAT_MODEL.md
- V07_TEST_PLAN.md
- DEV_SWITCH_TASK.md
- ROADMAP.md
- PROGRESS.md
- CHANGELOG.md
- TEST_RESULTS.md
- Phase 1 reports and final checkpoint
- AUDIT_REPORT.md

Reconcile this assignment with the approved architecture and actual repository interfaces. Stop and document any conflicts rather than silently weakening requirements.

## 3. Accepted Phase 1 baseline

Preserve:

- 53 regression suites.
- 1,186 verified regression checks.
- All 874 historical verified checks.
- All 312 Phase 1 checks.
- All 31 security mutants, including 19 historical mutants.
- 490/490 applicable authorization outcomes.
- 100% applicable authorization coverage.
- All 130 Phase 1 regression pins.
- All 132 Phase 1 mutation pins.
- All 24 protected user files.
- Existing immutable backups and recovery checkpoints.
- Historical regression and mutation manifests.

Accepted evidence:

- reports/v07/local-ai-v07-8w5xk8hi/v07_report.json
- reports/v07/local-ai-v07-8w5xk8hi/suite-52-coverage.json
- reports/v07/mutation_gate/20261226T022508875010Z/mutation_report.json
- reports/v07/phase_1_final_20261226T023213779604Z/checkpoint.json

Verify the current source against the accepted checkpoint.

Create and verify an exclusive source-only pre-implementation checkpoint before modifying runtime code.

Historical results do not substitute for fresh verification.

## 4. Operating restrictions

- Do not access private database contents.
- Do not transmit private user information.
- Use synthetic fixtures and disposable test state.
- Do not install dependencies.
- Do not use paid APIs or cloud AI services for application testing.
- Do not launch detached background processes.
- Do not modify DEV_SWITCH_TASK.md.
- Do not weaken existing tests, manifests, pins or security gates.
- Do not overwrite historical backups or checkpoints.
- Do not enable autonomous execution.
- Do not implement Phase 3 or subsequent phases.
- Keep the authoritative application version at 0.6.1.

## 5. Structured plan schema

Implement task_plan.py or the equivalent approved architecture.

Support bounded, strictly validated structured plan proposals containing step identities, dependencies, proposed tool identities, arguments and subgoals.

Reject malformed JSON, duplicate keys, duplicate step IDs, missing dependencies, cyclic dependencies, unsupported fields, oversized output, excessive steps, unauthorized tools and forged authorization.

Plans must remain untrusted and must never grant permissions.

Use immutable validated representations where appropriate.

## 6. Intelligent planner

Implement task_planner.py according to the approved design.

Start with a synthetic model adapter.

The planner must:

- Receive an existing authorized task contract.
- Produce bounded structured proposals.
- Validate all dependencies.
- Produce a deterministic valid dependency ordering.
- Validate tool arguments against trusted registry schemas.
- Reject scope expansion.
- Reject model-generated grants or confirmations.
- Preserve the original objective and authorization boundaries.
- Charge generation, repair and replanning against shared trusted budgets.

Subgoals must not acquire independent budgets or expand permissions.

## 7. Local model boundary

Implement the approved local-only model route and trusted usage adapter before allowing real model requests.

Reject remote endpoints, credential-bearing URLs, unauthorized endpoint overrides, unexpected redirects and proxy transport.

Meter every model call, including generation, repair, summary and replanning.

Fail closed on missing, inconsistent or untrustworthy usage information.

Use synthetic transport tests. Do not perform a real local-model smoke test without separate explicit approval.

## 8. Dry-run preview

Integrate a trusted local preview entry into task_manager.py.

Display validated proposed steps, dependencies, required permissions and applicable confirmation requirements.

Preview must not:

- Call the executor or MCP tools.
- Perform proposed filesystem, browser or desktop actions.
- Mutate the authorized task contract.
- Create reusable effect approvals.
- Expand permissions.
- Dispatch proposed operations.

Trusted model-usage accounting remains mandatory when applicable.

Use dispatch canaries to prove zero executor and MCP calls.

## 9. Test-first implementation

Add focused suites for:

- Structured plan validation.
- Dependency ordering and cycle rejection.
- Unauthorized subgoals and scope expansion.
- Malformed and oversized model output.
- Prompt-injection and forged approval rejection.
- Shared planning and replanning budgets.
- Local model endpoint and transport validation.
- Missing or inconsistent usage rejection.
- Dry-run side-effect isolation.
- Preservation of existing authorization boundaries.

Extend authorization coverage instrumentation to all applicable new Phase 2 authorization paths.

Maintain 100% applicable coverage and document exclusions and instrumentation limitations.

## 10. Mutation testing

Preserve all 31 existing mutants.

Add Phase 2 mutants covering at minimum:

- Skipped dependency validation.
- Plan-controlled tool or permission expansion.
- Execution during preview.
- Unmetered summary or repair calls.
- Remote endpoint override.

All mutants must be killed through meaningful named test failures.

Timeouts, infrastructure errors, missing results and malformed reports are indeterminate, never successful kills.

## 11. Final verification

Run fresh historical and successor regression gates, mutation gates, coverage calibration, protected-file verification and backup integrity verification.

Use documented successor manifests and pins where necessary without altering historical evidence.

Require:

- All 53 existing suites and 1,186 existing checks preserved.
- All new suites and checks passing.
- All historical and new mutants killed.
- Zero surviving or indeterminate mutants.
- 100% applicable authorization coverage.
- Zero dry-run dispatch canary violations.
- Protected files unchanged.
- Existing backups intact.
- No unauthorized model transport.
- No autonomous execution enabled.

Stop immediately on any unexpected transport, unmetered model call, preview side effect or failed security gate.

## 12. Documentation and reporting

Update:

- PROGRESS.md
- TEST_RESULTS.md
- CHANGELOG.md
- ROADMAP.md

Create:

- reports/v07/phase_2_report.md
- reports/v07/phase_2_verification_log.md

Preserve permanent machine-generated regression, mutation and coverage reports.

Create a final exclusive source-only checkpoint after successful verification.

Include exact evidence paths, actual counts, failures, limitations, modified files and remaining risks.

Do not claim release approval solely from verifier exit code zero.

## 13. Mandatory stop

Stop after completing Phase 2 implementation and verification.

Report PASS or BLOCKED with supporting evidence.

Do not begin Phase 3.

Wait for human review and explicit approval.