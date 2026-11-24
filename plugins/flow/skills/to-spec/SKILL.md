---
name: to-spec
description: "Turn the current conversation into a spec and publish it as a Linear parent issue: stories, decisions, the API contract, platforms, verification and accessibility. No interview, just synthesis of what you've already discussed."
disable-model-invocation: true
---

This skill takes the current conversation and your understanding of the codebase and produces a spec. Don't interview the user; synthesize what you already know.

Read first:

- the workflow contract, the way `${CLAUDE_PLUGIN_ROOT}/reference/contract-schema.md` says: its `## Stacks`, `## API contract` and `## Definition of done` shape the spec;
- `docs/agents/issue-tracker.md` for how to publish, and `docs/agents/triage-labels.md` for the label strings.

## Process

1. Explore the repo to understand the current state of the code, if you haven't already. Use the glossary's vocabulary throughout the spec, and respect the ADRs in the area you're touching.

2. Work out which of the contract's stacks the change touches, and whether it changes the shared API contract. When it does, classify the change by the contract's compatibility **Rules**: additive or breaking. A breaking change goes expand–contract across two specs: this one adds the new shape beside the old and moves every client to it, and removing the old shape is its own later spec, because it waits until the oldest supported client no longer uses it.

3. Sketch the seams at which you'll test the feature. Prefer existing seams to new ones, and the highest seam possible: the fewer seams across the codebase, the better, and the ideal number is one. If new seams are needed, propose them at the highest point you can. Give each seam a one-line note on what it catches and what it misses.

   Check with the user that these seams match their expectations.

4. Check the size. One spec lands as one PR, so if the work would clearly blow the contract's **Size budget**, propose splitting it into specs that each land on their own, behind a feature flag where a half-built feature would otherwise reach users. Confirm the split with the user before writing.

5. Write the spec using the template below, then publish it as a Linear issue the way the tracker doc says, with the `ready-for-agent` triage label and no further triage. When the conversation started from an existing issue, publish into that issue the way the tracker doc describes, so it keeps its identifier, edges and branch.

6. In `commit-and-draft-pr` mode, put the glossary and ADR changes the interview left uncommitted on the spec's branch (the contract's **Branch**), so every worktree that builds the spec has them. `git status --short` lists them; with none, you're done. In the checkout that holds them, one command at a time:

   ```sh
   git fetch origin
   git switch --no-track -c <spec branch> origin/<base>
   git add <those files, and nothing else>
   git commit -m "<a subject in the contract's Commits format>"
   git switch -
   ```

   Uncommitted files travel with a switch, so the checkout ends on the branch it started from, holding everything but those documents. Leave the closing line off the message: it would mark the spec landed. If git refuses a command, return to the starting branch with the files as they are, and tell the user.

<spec-template>

## Problem Statement

The problem that the user is facing, from the user's perspective.

## Solution

The solution to the problem, from the user's perspective.

## User Stories

A LONG, numbered list of user stories. Each user story should be in the format of:

1. As an <actor>, I want a <feature>, so that <benefit>

<user-story-example>
1. As a mobile bank customer, I want to see balance on my accounts, so that I can make better informed decisions about my spending
</user-story-example>

This list of user stories should be extremely extensive and cover all aspects of the feature.

## Implementation Decisions

A list of implementation decisions that were made. This can include:

- The modules that will be built/modified
- The interfaces of those modules that will be modified
- Technical clarifications from the developer
- Architectural decisions
- Schema changes
- Specific interactions

## API Contract

Write "None" when the change leaves the shared API contract alone. Otherwise:

- The operations and schemas added or changed, described in contract terms.
- **Compatibility:** additive or breaking, naming the compatibility rule that decides it.
- **For a breaking change, the stages:** this spec expands (adds the new shape beside the old) and moves each client stack to it. Removing the old shape is a later spec, gated on the oldest supported client; say so here.

## Platforms

The stacks this change touches, by their names in the workflow contract, with one line each on what changes there.

## Testing Decisions

A list of testing decisions that were made. Include:

- A description of what makes a good test (only test external behavior, not implementation details)
- The seams under test, each with its one-line note on what it catches and what it misses
- Which modules will be tested
- Prior art for the tests (i.e. similar types of tests in the codebase)

## Verification

For each stack, how a finished change will be proven, from the contract's Definition of done and the stack's Evidence: which checks, which screens get snapshots or screenshots, which flows get end-to-end tests.

## Accessibility

For any user-facing change: what each new or changed control is called for assistive technology, how the layout behaves at the largest text sizes, contrast, reading and focus order, and what the accessibility audit must pass. Write "None" for a change with no user interface.

## Out of Scope

A description of the things that are out of scope for this spec.

## Further Notes

Any further notes about the feature.

</spec-template>

Leave specific file paths and code snippets out of every section: they go stale fast. The exception: when a prototype produced a snippet that encodes a decision more precisely than prose can (a state machine, reducer, schema or type shape), inline it within the relevant decision and note that it came from a prototype. Trim it to the decision-rich parts.
