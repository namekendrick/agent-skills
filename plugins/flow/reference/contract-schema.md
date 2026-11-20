# The workflow contract (contract 1)

Every repo that enables `flow` commits `docs/agents/workflow.md`. It is the one place a pipeline skill learns the repo's stacks, commands and policies, which is how the skills stay **stack-neutral**: a skill says "run the stack's **Check**", and the contract says what that command is. This file defines contract version 1.

## Reading the contract

Every skill that reads the contract starts here:

1. Read `docs/agents/workflow.md` at the root of the checkout you're working in.
2. Check its front matter:
   - **No file, or no `contract` key:** stop. Tell the user this repo has no workflow contract, and point them at the examples below.
   - **`contract: 1`:** carry on.
   - **Any other value:** stop. Say which version the repo declares and that this `flow` release reads contract 1. The `CHANGELOG.md` in the `agent-skills` repo says what changed between versions.
3. Read the sections the current step needs. A missing optional section or key takes the default stated below.

Product repos own their contract. A skill that finds the contract wrong or incomplete says what's missing and asks; it doesn't edit `workflow.md` on its own.

## Front matter

```yaml
---
contract: 1
handoff: commit-and-draft-pr
---
```

| Key | Values |
|---|---|
| `contract` | `1` |
| `handoff` | `commit-and-draft-pr` or `uncommitted` |

- **`commit-and-draft-pr`:** agents commit each ticket on the spec's branch, push that branch, and open or update a draft PR. They never push the base branch and never merge.
- **`uncommitted`:** the human gets every change uncommitted in the spec's worktree, to review and commit. Agents never push. (`/implement-spec` commits while it merges tickets, then resets the branch to where it started.)

## Sections

Keys are bold bullet labels (`- **Check:** …`). Values are short: a command, a path, a skill name, or one sentence.

### `## Stacks` (required)

One `### <name>` subsection per stack. The name is the stack's id everywhere: tickets carry the Linear label `stack:<name>`.

| Key | Required | Meaning |
|---|---|---|
| **Paths** | yes | Globs owned by the stack. A changed path touches every stack whose globs match it. |
| **Check** | yes | The command that must pass before a ticket lands: format, lint, build and the fast tests. |
| **Verify** | yes | How to prove a change works beyond Check: a recipe file to read and follow, or a skill to call. |
| **Run** | no | How to start the app so a person or an agent can look at it: a command or a skill. |
| **Prepare** | no | Extra preparation a new worktree needs for this stack, beyond `## Worktrees` **Prepare**. |
| **Concurrency** | no | The class in `## Concurrency` this stack's tickets count against. |
| **Rules** | no | The stack's coding rules, usually its nested `CLAUDE.md`. |
| **Reviewers** | no | Extra review standards and the diffs each applies to, e.g. a skill file to read on UI diffs. `spec-review` runs one axis per match. |
| **Evidence** | no | What proves a change in this stack: screenshots, snapshot images, an accessibility audit, test output. |

### `## API contract` (optional)

Present when several stacks share one API contract. Without it, the contract-first rules in `to-spec` and `to-tickets` don't apply.

| Key | Meaning |
|---|---|
| **Stack** | The stack whose tickets change the contract and the server behind it, e.g. `api`. |
| **Source** | Where the contract is defined, and how clients are regenerated from it. |
| **Clients** | The stacks that consume it. |
| **Rules** | The compatibility rules: what counts as breaking, and how a breaking change is staged. |
| **Oldest client** | Where to find the oldest client version still in use. A breaking change's final "contract" step waits until no supported client uses the old shape. |

### `## Worktrees` (required)

| Key | Meaning | Default |
|---|---|---|
| **Location** | Where spec worktrees live. | `.claude/worktrees/<parent id in lower case>` |
| **Prepare** | Idempotent command run once in a new worktree. | none |
| **Copied files** | The gitignored files a worktree needs, by path. The ticket procedure copies them into the spec worktree it creates with git; list the same files in `.worktreeinclude` for the worktrees Claude Code creates. | none |

### `## Concurrency` (optional)

A table of shared resources that parallel tickets compete for:

```markdown
| Class | Limit | Applies when |
|---|---|---|
| db-migration | 1 | the ticket changes the database schema |
| ios-build | 2 | the ticket carries `stack:ios` |
```

A ticket counts against every class whose "applies when" matches it. Without the section, the only limit is one session per spec.

### `## Definition of done` (required)

Bullets by kind of change: what must be true before a ticket lands. For example: every change passes each touched stack's Check; a UI change also records its snapshots and a screenshot; an API change also commits the regenerated contract and keeps every client building.

### `## Branches and pull requests` (required)

| Key | Meaning | Default |
|---|---|---|
| **Base** | The branch PRs merge into. | `main` |
| **Branch** | How a spec's branch is named. | the Linear parent's `gitBranchName` |
| **Commits** | Subject format and the closing line in the body. | `type(scope): subject`, then `Fixes <ticket id>` |
| **Pull request** | Title format; when the draft opens; whether the agent marks it ready. | the spec title in commit format; a draft once the first ticket lands; the human marks it ready |
| **Size budget** | Changed-line thresholds and what doesn't count. | none |
| **Labels** | PR labels agents apply, and when. | none |

### `## Review` (optional)

| Key | Meaning | Default |
|---|---|---|
| **Rules** | The review rules file reviewers read. | `REVIEW.md`, if present |
| **Rounds** | Rounds of fixes before the agent stops and hands back. | `2` |
| **Level** | The effort level passed to the built-in `/code-review`. | `medium` |

The gate itself is fixed: `spec-review` plus the built-in `/code-review`.

### `## Evidence` (optional)

| Key | Meaning | Default |
|---|---|---|
| **Artifacts** | Gitignored folder where logs, result bundles and screenshots land. | `.agent/` |
| **PR evidence** | What evidence goes in the PR body. | test results and image names, per `evidence.md` |
| **Ticket evidence** | What goes in the Linear comment, and whether images are attached. | checks run with results; artifact paths |

## Other agent docs `flow` reads

| File | Read by | Holds |
|---|---|---|
| `docs/agents/issue-tracker.md` | every skill that touches Linear | how this repo performs each tracker operation: the workspace check, the project, create, read, comment, labels; plus "Implementation operations" and "Wayfinding operations" |
| `docs/agents/triage-labels.md` | `triage`, `to-spec`, `to-tickets` | the triage label strings |
| `docs/agents/domain.md` | ideation and review skills | where `GLOSSARY.md` and `docs/adr/` live |
| `CLAUDE.md`, root and nested | build and review | the standards, including the code-comment rules |
| `REVIEW.md` | `spec-review` | review rules, when the repo has them |

## Example: a web app, an iOS app and a shared API

```markdown
---
contract: 1
handoff: commit-and-draft-pr
---

# Agent workflow

## Stacks

### api
- **Paths:** `packages/api-contract/**`, `apps/web/app/api/**`
- **Check:** `mise run check`
- **Verify:** `apps/web/.claude/skills/verify/SKILL.md`
- **Rules:** `packages/api-contract/CLAUDE.md`
- **Concurrency:** db-migration

### web
- **Paths:** `apps/web/**`, `packages/**`
- **Check:** `mise run check:web`
- **Verify:** `apps/web/.claude/skills/verify/SKILL.md`
- **Run:** the `run-web` skill
- **Rules:** `apps/web/CLAUDE.md`
- **Evidence:** a Playwright screenshot for each changed page

### ios
- **Paths:** `apps/ios/**`
- **Check:** `mise run check:ios`
- **Verify:** `apps/ios/.claude/skills/verify/SKILL.md` (the proof ladder)
- **Run:** the `run-ios` skill
- **Rules:** `apps/ios/CLAUDE.md`
- **Concurrency:** ios-build
- **Reviewers:** `apps/ios/.claude/skills/swiftui-pro/SKILL.md` on diffs that change SwiftUI views
- **Evidence:** the snapshot images the change records, a simulator screenshot, the accessibility audit result

## API contract
- **Stack:** api
- **Source:** the Zod schemas; `mise run api` regenerates `packages/api-contract/openapi.json`
- **Clients:** web, ios
- **Rules:** `packages/api-contract/CLAUDE.md`
- **Oldest client:** `minimumSupportedVersion` from `GET /api/v1/config`

## Worktrees
- **Location:** `.claude/worktrees/<parent id in lower case>`
- **Prepare:** `mise run bootstrap`
- **Copied files:** `apps/web/.env`, `packages/database/.env`, `apps/ios/Config/Local.xcconfig`, `apps/ios/Config/Secrets.xcconfig` (also listed in `.worktreeinclude`)

## Concurrency
| Class | Limit | Applies when |
|---|---|---|
| db-migration | 1 | the ticket changes the database schema |
| ios-build | 2 | the ticket carries `stack:ios` |

## Definition of done
- Every change: `mise run check` passes for each touched stack.
- A UI change also records or updates its snapshots, which the agent opens, and attaches a simulator screenshot.
- A new user flow also adds a UI test that ends in an accessibility audit.
- An API change also commits the regenerated contract, adds contract tests, and leaves both clients compiling.

## Branches and pull requests
- **Base:** `main`
- **Branch:** the Linear parent's `gitBranchName`
- **Commits:** `type(scope): subject`; the body ends with `Fixes <ticket id>`
- **Pull request:** a draft once the first ticket lands; the agent marks it ready when every ticket has landed and the gate passed
- **Size budget:** warn above 500 changed lines, fail above 1,500, not counting snapshots, lockfiles and generated clients
- **Labels:** `ui:none` when a PR changes no UI

## Review
- **Rules:** `REVIEW.md`
- **Rounds:** 2
- **Level:** medium

## Evidence
- **Artifacts:** `.agent/`
- **PR evidence:** snapshot diffs show in the PR's files; list each screenshot by name
- **Ticket evidence:** the checks that ran with their results; attach simulator screenshots
```

## Example: one web stack, work left uncommitted

```markdown
---
contract: 1
handoff: uncommitted
---

# Agent workflow

## Stacks

### web
- **Paths:** `**`
- **Check:** `pnpm lint && pnpm test && pnpm build`
- **Verify:** run the Playwright tests that cover the change, then open the page with the `run-web` skill and screenshot it
- **Rules:** `CLAUDE.md`

## Worktrees
- **Prepare:** `pnpm install --frozen-lockfile`
- **Copied files:** `apps/web/.env`, `packages/database/.env` (listed in `.worktreeinclude`)

## Concurrency
| Class | Limit | Applies when |
|---|---|---|
| db-migration | 1 | the ticket changes `schema.prisma` |

## Definition of done
- Every change: the Check passes.
- A UI change also has a screenshot.

## Branches and pull requests
- **Base:** `main`
```
