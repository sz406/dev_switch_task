# Known limitations

This is an early CLI prototype. These limitations should be understood before using it on important work or describing it as production-ready.

1. **Only two CLI engines:** OpenCode and Kilo. This is not direct, universal support for arbitrary provider APIs.
2. **Bounded routes:** the current controller caps configuration at 32 routes; this does not meet the eventual goal of an effectively expandable provider registry.
3. **No orchestrator interface yet:** no stable REST API, MCP server, webhook contract, or SDK is included.
4. **Quota detection is heuristic:** it relies on structured CLI events and recognized error text. Provider-specific behavior can change.
5. **Allowance grouping is approximate:** route/provider identifiers are used to conservatively group likely shared allowances. The controller cannot query every provider's true account-level quota.
6. **No real spend enforcement:** the no-extra-cost confirmation is a user assertion, not a hard billing limit.
7. **Handoff is file/worktree based:** the next agent is asked to inspect current changes and progress. Conversation context and hidden tool state are not transferred.
8. **No process sandbox:** a coding agent can read and modify files available to its operating-system account.
9. **Recovery is manual after interruption:** a lock is retained if the controller cannot prove it is safe to unlock.
10. **Verification is limited:** an optional Python verifier can run, but a successful run is not equivalent to a complete correctness or security review.
11. **No desktop UI or installer:** current usage is through Python command-line scripts.

These are roadmap items, not implemented capabilities. Do not imply support until an adapter or feature is implemented and tested.
