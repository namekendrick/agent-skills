---
name: implement
description: "Build one Linear ticket on its spec's branch and worktree: claim, build test-first, verify, review, then land it the way the repo's workflow contract says."
argument-hint: "<ticket id or URL>"
disable-model-invocation: true
---

# Implement

Build one ticket by running the shared ticket procedure in this session.

Read `${CLAUDE_PLUGIN_ROOT}/reference/ticket-procedure.md` now, and run every step in its `/implement` column, in order. `/implement-spec` runs the same procedure, so follow it as written rather than from memory.

The procedure reads the repo's workflow contract (`docs/agents/workflow.md`) before anything else, and stops before claiming the ticket if the contract is missing or a version this plugin doesn't read.

Done when the ticket has landed the way the contract's handoff mode says and its comment is posted, or when you've handed back.
