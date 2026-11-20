---
name: pr
description: "Write or update a pull request body: a summary visual, the Linear issues it closes, their acceptance criteria, evidence, and merge danger. Use when opening or updating a PR."
metadata:
  credits:
    skill: show-me
    author: Dex Horthy
    organization: HumanLayer
    url: "https://github.com/humanlayer/skills/blob/main/plugins/show-me/skills/show-me/SKILL.md"
---

Use this template for the PR body:

```markdown
## Summary

<diagram, diff-sketch, or tree>

Fixes KJ-125, KJ-126
Part of KJ-124

## Acceptance criteria

- [x] <criterion, copied from its ticket> (KJ-125)

## Evidence

- **Before:** <screenshot/output/failing test run>
  **After:** <screenshot/output/passing test run>

## Merge Danger

**Door:** <one-way or two-way>

<optional: description>

**Blast Radius:** <one-word description>

<optional: potential ramifications of merge>
```

Read the workflow contract first, the way `${CLAUDE_PLUGIN_ROOT}/reference/contract-schema.md` says: its `## Branches and pull requests` and `## Evidence` sections say what this repo's PRs carry.

## Sections

Skip all preambles and keep prose brief. Use the user's domain language from `GLOSSARY.md`.

### Summary

Pick the smallest view that makes the key point clear.

- Show logic or an algorithm as pseudocode:

```text
on(save)
  if content is unchanged
    return cached result
  write new content
  return fresh result
```

- Show runtime control flow as a call tree:

```text
submitForm
  createSession
    persistPrompt
    launchAgent
  navigateToSession
```

- Show UI structure as a view tree, including state and module boundaries that matter:

```text
SessionScreen (sessions feature)
  sessionEvents
  SessionToolbar
    RunSkillButton (shared UI package)
```

- Show file responsibility or a broad refactor as a shallow file tree:

```text
src/
├── commands/       # parses user actions
├── sessions/       # owns session state
└── transport/      # sends API requests
```

- Show component interaction, control flow, or data flow with Mermaid:

```mermaid
sequenceDiagram
    participant User
    participant UI
    participant Daemon
    User->>UI: choose command
    UI->>Daemon: send expanded prompt
    Daemon-->>UI: stream result
```

- Use `diff` when the point is what changes and the surrounding shape already exists. Match the diff shape to the topic.

For a view change:

```diff
 SessionScreen
   sessionEvents
   SessionToolbar
+    RunSkillButton
   SessionTimeline
+    SkillResultCard
```

For a file-layout change:

```diff
 src/
 ├── commands/
+│   └── show-me       # expands the slash command
 ├── sessions/
-└── transport
+└── transport/
+    ├── client
+    └── stream
```

For a call-tree or call-stack change:

```diff
 submitForm
   createSession
     persistPrompt
+    expandSkillMention
     launchAgent
-  navigateToSession
+  navigateToSession
+    subscribeToEvents
```

For a state or control-flow change:

```diff
 on(save)
-  write content
+  if content is unchanged
+    return cached result
+  write new content
+  invalidate cache
```

- Show the whole block, in the code's own language, when most of it is new, when omitted context would hide ownership or order, or when the reader needs a copyable target shape.

#### Guidance

Place each visual next to the short text it supports. Keep only the calls, files, props, states, and boundaries needed to answer the reader's question about the change.

You may use one of these, you may use several, it is unlikely you will use all of them. Use your judgment and don't overwhelm the reader.

### Closing line

One line under the summary: Linear's closing keyword, then every ticket that has landed on this branch, as in `Fixes KJ-125, KJ-126`. Linear moves each one when the PR merges, whatever the merge strategy. The parent joins that list only once every one of its tickets has landed; until then it gets a second line, `Part of KJ-124`, which links it without closing it. When updating a body, add the newly landed tickets to the closing line.

### Acceptance criteria

Copy each landed ticket's acceptance criteria, checked off, with the ticket's id. A reviewer in CI has no access to Linear, so this section is the spec it reviews against.

### Evidence

Concrete evidence that the change works, as the contract's **PR evidence** key and each touched stack's **Evidence** key ask for. Show a before and after.

Screenshots are S-tier, when the change is visual. Images committed with the change, such as snapshot references, already show in the PR's file diff: name them rather than pasting them.

Execution-based evidence is A-tier. Test results, console output. Show the exact test that now fails and passes, using pseudocode.

Redact secrets and personal data from anything you paste.

### Merge Danger

Describe whether it's a one-way or two-way door. You can walk back through two-way doors, but not one-way doors. A PR that is cheap to roll back is lower risk. Changes that involve destructive actions or hard-to-reverse decisions are one-way doors.

The blast radius is the potential impact or scope of the changes introduced by this PR. Consider all possibilities. Examples are layout shift, breakages for consumers, breakage for app versions already installed, accessibility regressions, etc.

## Title, draft status and labels

- **Title:** the contract's **Pull request** format; by default the spec's title as `type(scope): subject`.
- **Draft or ready:** the ticket procedure decides when a PR opens as a draft and when it's marked ready. This skill only writes the body.
- **Labels:** only the ones the contract's **Labels** key lists, when it says to.
