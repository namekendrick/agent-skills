# Evidence

What proves a change works, where to keep it, and where to show it. Each stack's **Evidence** key and the contract's `## Evidence` section say what this repo collects; this file says how to handle it.

## What counts

- **S-tier: what a person would see.** Screenshots, recordings, snapshot images and their diffs. Every visual change needs one.
- **A-tier: execution.** The exact check or test that failed before the change and passes after it, with its trimmed output.
- **Reasoning** stands in only when neither exists. Then say why, and what would produce real evidence.

**Open every image you cite.** A passing snapshot test proves the image matches its reference, not that the reference is right, and a first recording becomes the reference whatever it shows.

## Keep it

- Write artifacts to the contract's **Artifacts** folder (default `.agent/`, gitignored), named `<ticket id>-<what>.<ext>`.
- An `implementer` worktree's artifacts vanish with the worktree. Before it's removed, copy them into the spec worktree's **Artifacts** folder.
- Images a test suite records as references, such as snapshot files, are committed with the change like any test file.

## Show it

- **Ticket comment:** the checks that ran and their results, and each artifact by path. Attach images when the contract's **Ticket evidence** key says to, the way `docs/agents/issue-tracker.md` says to attach files; when it doesn't say how, list the paths instead.
- **Pull request:** what the contract's **PR evidence** key asks for, laid out by the `pr` skill. Committed images show in the PR's file diff, so name them rather than pasting them.
- **To the user:** the paths, so they can open each artifact themselves.

## Redact

Before showing any output, replace secrets, tokens and personal data with `<REDACTED>`, and quote only the lines that carry the signal.
