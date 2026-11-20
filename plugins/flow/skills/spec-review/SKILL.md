---
name: spec-review
description: "Review changes since a fixed point against their Linear spec and the repo's documented standards: Spec, Standards and any stack axes, each in a parallel read-only subagent, reported side by side. Use to review a branch, a PR, or work in progress. Bugs are the built-in /code-review's job."
---

Review the diff between the **working tree** and a fixed point on separate axes:

- **Spec:** does the code do what its spec and ticket asked?
- **Standards:** does it follow this repo's documented standards?
- **Stack axes:** the review guides the workflow contract names in a stack's **Reviewers** key, each applied to the diffs it covers.

Each axis runs in its own read-only subagent, so one axis can't pollute another's context; this skill then reports them side by side. Bugs aren't an axis here. Claude Code's built-in `/code-review` looks for those, and the ticket procedure runs both reviews.

## 1. Pin the fixed point

The fixed point is whatever the caller named: a commit, branch, tag or `HEAD~5`. If none was named and you're on a spec branch, fetch and use `origin/<base>`, where `<base>` is the workflow contract's **Base** (`${CLAUDE_PLUGIN_ROOT}/reference/contract-schema.md` says how to read the contract). Otherwise ask.

Capture once:

- **The diff command:** `git diff $(git merge-base <fixed point> HEAD)`. Diffing the working tree against the merge-base covers committed and uncommitted work alike, which matters when the contract's handoff mode is `uncommitted`.
- **The untracked files:** `git ls-files --others --exclude-standard`. `git diff` never shows them, so reviewers read each one in full as an all-new hunk.
- **The commits:** `git log <fixed point>..HEAD --oneline`, which may be empty.

Confirm the fixed point resolves (`git rev-parse <fixed point>`) and that the diff or the untracked list is non-empty. A bad ref or an empty change should fail here, not inside parallel subagents.

## 2. Find the spec

In this order:

1. **A Linear id** in the branch name (Linear's `<user>/kj-124-<slug>` names `KJ-124`) or in the commit messages (`Fixes KJ-125`), fetched the way `docs/agents/issue-tracker.md` says. When the issue is a parent with sub-issues, its description is the spec. The **tickets in scope** are the ticket in progress, when the caller names one (the ticket procedure does), plus every ticket that already landed on this branch (a `Fixes <id>` commit, or completed). With no ticket named, every ticket is in scope.
2. **A path** the caller passed.
3. **Ask** the user where the spec is. If there isn't one, skip the Spec axis and say so in the report.

## 3. Find the standards

- **Standards axis:** the root `CLAUDE.md` and every nested `CLAUDE.md` on the path to a changed file, code-comment rules included; the contract's review **Rules** file (default `REVIEW.md`, when it exists); and any other file documenting how code is written here, such as `CODING_STANDARDS.md` or `CONTRIBUTING.md`.
- **Stack axes:** for each stack the diff touches, each of its **Reviewers** entries whose condition matches the diff is one axis, with that entry's file as its only source. Pass the file by path: it may belong to a skill only the user can invoke.

## 4. Run the axes in parallel

Start one subagent per axis, all at once and in the foreground, each with a fresh context window. Give every one the diff command, the untracked-file list and the commit list, plus:

- **Spec:** a `flow:spec-reviewer` subagent, with the spec's text and the tickets in scope, each with its acceptance criteria.
- **Standards:** a `flow:standards-reviewer` subagent, with the standards files from step 3 and the smell baseline on.
- **Each stack axis:** a `flow:standards-reviewer` subagent, with that axis's file as its only source and the smell baseline off.

## 5. Report

Present each axis's report under its own heading (`## Spec`, `## Standards`, `## <stack>: <file name>`), verbatim or lightly cleaned. Keep the axes apart: don't merge or rerank findings across them.

End with one line per axis: its number of **Important** and **Nit** findings, and its worst finding. Don't pick a single winner across axes; that's the reranking the separation exists to prevent.

## Why separate axes

A change can pass one axis and fail another. Code that follows every standard can still build the wrong thing, and code that does exactly what the ticket asked can still break the repo's conventions. Reporting the axes apart stops one from masking the other.
