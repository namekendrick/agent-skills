# flow

The pipeline from an idea to a draft pull request, for any product repo that commits a workflow contract. The skills are stack-neutral and work with Linear: they never name a stack's tools, and read the repo's `docs/agents/workflow.md` (contract 1) for every command and policy.

## The pipeline

| Stage | Entry point | What it produces |
|---|---|---|
| Ideate | `/grill-me`, or `/wayfinder` for work too foggy for one session | Shared understanding; glossary and ADR edits; a wayfinder map of decision tickets in Linear |
| Spec | `/to-spec` | A Linear parent issue: stories, decisions, API contract, platforms, verification, accessibility |
| Tickets | `/to-tickets` | Linear sub-issues, one stack each (`stack:<name>`), contract first, with native blocking edges |
| Build | `/implement <ticket>` or `/implement-spec <spec>` | The ticket procedure, in the spec's worktree: claim, build test-first, verify, review |
| Review | `spec-review`, plus the built-in `/code-review` | Spec, Standards and stack axes; bugs. At most two rounds of fixes |
| PR | `pr`, run by the procedure | Commits with `Fixes <id>`, and a draft PR with acceptance criteria and evidence; or uncommitted work, if the contract says so |

On-ramps and upkeep: `diagnosing-bugs`, `triage`, `improve-codebase-architecture`, `retro`, `wizard`, `prototype`, `research`, `add-transcript`, `codebase-design`, `domain-modeling`, `grilling`, `tdd`.

## What a product repo needs

- **`docs/agents/workflow.md`** with `contract: 1` front matter. [`reference/contract-schema.md`](reference/contract-schema.md) defines it and has two complete examples.
- **`docs/agents/issue-tracker.md`**, **`triage-labels.md`** and **`domain.md`**: how this repo talks to Linear (the workspace check, the project, the Implementation and Wayfinding operations), the triage label strings, and where the glossary and ADRs live.
- **A Linear MCP server** in the session, as the tracker doc names it.
- **Optional:** a root project skill named `verify` (the ticket procedure calls it when present); `REVIEW.md`; `"worktree": { "baseRef": "head" }` in `.claude/settings.json`, so `implementer` worktrees branch from the spec branch; `.worktreeinclude` for gitignored files a worktree needs; `docs/reference/README.md` and `MANIFEST.md`, a reference corpus for `/add-transcript` to file talks into (it also needs `uv`, `deno` and `ffmpeg` on an Apple Silicon Mac, to transcribe each talk locally).

## Enabling it in a product

In the product's committed `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "namekendrick": {
      "source": { "source": "github", "repo": "namekendrick/agent-skills" },
      "autoUpdate": true
    }
  },
  "enabledPlugins": { "flow@namekendrick": true }
}
```

The setting takes effect on a machine that has installed `flow` once, at user scope and switched off there, so it stays out of folders that aren't products; the pack's README lists the commands under _On this machine_. Plugins a repo declares don't load in cloud sessions; a product that relies on them needs committed copies instead (see the pack's README).

## Inside

- **`skills/`**: 20 skills. The user-invoked ones (`/grill-me`, `/wayfinder`, `/to-spec`, `/to-tickets`, `/implement`, `/implement-spec`, `/triage`, `/improve-codebase-architecture`, `/retro`, `/add-transcript`) cost no context until you run them.
- **`agents/`**: `implementer` (a worktree of its own, `tdd` preloaded), and the read-only `spec-reviewer` and `standards-reviewer`.
- **`reference/`**: shared by several skills through `${CLAUDE_PLUGIN_ROOT}`:
  - [`ticket-procedure.md`](reference/ticket-procedure.md): claim → worktree → prepare → build → verify → review → land → report. `/implement` and `/implement-spec` both run it.
  - [`contract-schema.md`](reference/contract-schema.md): the workflow contract.
  - [`worktree.md`](reference/worktree.md): creating, entering and cleaning up worktrees.
  - [`evidence.md`](reference/evidence.md): what proves a change, and where it goes.

Derived from [mattpocock/skills](https://github.com/mattpocock/skills) under the MIT license; see `LICENSE` and the pack's `CREDITS.md`.
