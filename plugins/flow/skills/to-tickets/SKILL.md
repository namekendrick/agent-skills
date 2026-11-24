---
name: to-tickets
description: "Break a spec or the current conversation into tracer-bullet Linear tickets: one stack each, contract first, with native blocking edges and the proof each needs in its acceptance criteria."
disable-model-invocation: true
---

# To Tickets

Break a spec, plan or conversation into **tickets**: tracer-bullet vertical slices, each inside one stack, each declaring the tickets that **block** it.

Read first:

- the workflow contract, the way `${CLAUDE_PLUGIN_ROOT}/reference/contract-schema.md` says: its `## Stacks`, `## API contract` and `## Definition of done` shape every ticket;
- `docs/agents/issue-tracker.md` for how to publish, and `docs/agents/triage-labels.md` for the label strings.

## Process

### 1. Gather context

Tickets are sub-issues of a published spec: the spec's issue owns the branch and worktree they land on. Fetch the spec the user passes (a Linear issue id or URL) and read its full description and comments, or use the spec this conversation just published. When there's only a conversation or a plan, stop and tell the user to run `/to-spec` first.

### 2. Explore the codebase (optional)

If you have not already explored the codebase, do so to understand the current state of the code. Ticket titles and descriptions should use the project's domain glossary vocabulary, and respect ADRs in the area you're touching.

Look for opportunities to prefactor the code to make the implementation easier. "Make the change easy, then make the easy change."

### 3. Draft vertical slices

Break the work into **tracer bullet** tickets.

<vertical-slice-rules>

- Each slice lives in ONE stack and cuts a narrow but COMPLETE path through every layer of that stack (data, logic, UI, tests): vertical, NOT a horizontal slice of one layer
- A completed slice is demoable or verifiable on its own, with the proof the contract's Definition of done asks for this kind of change, and its stack's **Evidence**
- Each slice is sized to fit in a single fresh context window
- Any prefactoring should be done first. A rename or a move across many files is a ticket of its own, ahead of the slices that use it: inside a slice, it takes the context the slice needs

</vertical-slice-rules>

**Contract first.** When the spec changes the shared API contract (the contract has an `## API contract` section, and the spec's API Contract section isn't "None"), the first ticket belongs to the contract's **Stack**: the contract change, the server code behind it, contract tests, and regenerated clients that still build in every **Clients** stack. It blocks every client ticket. Client tickets can then build against fakes before the server deploys.

**One ticket per stack.** A feature that reaches two client stacks becomes a ticket in each, both blocked by the contract ticket, each demoable inside its own stack.

**Breaking API changes go expand–contract.** This spec's tickets are the expand (the contract ticket: the new shape beside the old) and one ticket per client stack moving to the new shape. Removing the old shape can't land in this spec's PR, because installed clients keep calling it until the oldest supported client (the contract's **Oldest client**) moves on. Publish that step as a separate follow-up issue: not a sub-issue of this spec, left in the backlog without `ready-for-agent`, with the gate and this spec's id in its description. It becomes a spec of its own once the gate clears.

**Wide refactors are the exception to vertical slicing.** A **wide refactor** is one mechanical change (rename a column, retype a shared symbol) whose **blast radius** fans across the whole codebase, so a single edit breaks thousands of call sites at once and no vertical slice can land green. Don't force it into a tracer bullet; sequence it as **expand–contract**. First expand: add the new form beside the old so nothing breaks. Then migrate the call sites over in batches sized by blast radius (per package, per directory), each batch its own ticket blocked by the expand, keeping CI green batch to batch because the old form still exists. Finally contract: delete the old form once no caller remains, in a ticket blocked by every migrate batch. When even the batches can't stay green alone, keep the sequence but let them share an integration branch that all block a final integrate-and-verify ticket; green is promised only there. Each such batch names, in its acceptance criteria, the checks expected to fail until the integrate ticket lands; the ticket procedure lets exactly those failures through.

Give each ticket its **blocking edges**: the other tickets that must complete before it can start. A ticket with no blockers can start immediately.

### 4. Quiz the user

Present the proposed breakdown as a numbered list. For each ticket, show:

- **Title**: short descriptive name
- **Stack**: the contract stack it lives in
- **Blocked by**: which other tickets (if any) must complete first
- **What it delivers**: the end-to-end behavior this ticket makes work
- **Proof**: the evidence its acceptance criteria will demand

Ask the user:

- Does the granularity feel right? (too coarse / too fine)
- Are the blocking edges correct: does each ticket only depend on tickets that genuinely gate it?
- Should any tickets be merged or split further?

Iterate until the user approves the breakdown.

### 5. Publish the tickets to Linear

Publish the approved tickets the way the tracker doc says, one issue per ticket in dependency order (blockers first), so each ticket's edges can reference real identifiers:

- **Parent:** each ticket is a sub-issue of the spec's issue.
- **Edges:** Linear's native blocking relation, set from each ticket to its blockers.
- **Labels:** the `ready-for-agent` triage label, plus `stack:<name>` for its stack. Create a missing `stack:` label on first use, the way the tracker doc creates labels.
- **State:** the ready-to-start state (`Todo`), never the backlog, and **unassigned**. An unassigned ticket is unclaimed; `/implement` or `/implement-spec` claims it when work begins.

Don't close or modify the parent issue. Tickets share the parent's branch; none gets a branch of its own.

<issue-template>

## Parent

A reference to the spec's issue.

## What to build

The end-to-end behavior this ticket makes work inside its stack, from the user's perspective, not layer-by-layer implementation.

## Acceptance criteria

- [ ] Criterion 1
- [ ] Criterion 2
- [ ] Proof: the evidence the contract's Definition of done and the stack's **Evidence** ask for, such as the stack's Check passing, snapshots recorded for a changed screen, or a new flow's end-to-end test ending in an accessibility audit

## Blocked by

- A reference to each blocking ticket, or "None (can start immediately)". Omit this section when blockers were set as native edges.

</issue-template>

Leave specific file paths and code snippets out: they go stale fast. The exception: when a prototype produced a snippet that encodes a decision more precisely than prose can (a state machine, reducer, schema or type shape), inline it and note that it came from a prototype. Trim it to the decision-rich parts.
