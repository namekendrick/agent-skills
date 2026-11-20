# Upstream

Most skills in this pack derive from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT; see `CREDITS.md`). This pack owns its copies: they're rewritten for Linear, a shared ticket procedure and stack-neutral repos, so upstream changes are ported by hand, never reinstalled over them.

## Baseline

Every upstream change to a derived skill up to this commit is ported or deliberately skipped:

| Upstream | Commit | Committed | Reviewed |
|---|---|---|---|
| `main`, after v1.3.2 | [`abeeaf95`](https://github.com/mattpocock/skills/tree/abeeaf95660ba9e8b7c753eb38f441ca707a8823) | 2026-11-19 | 2026-11-20 |

<!-- upstream-baseline: abeeaf95660ba9e8b7c753eb38f441ca707a8823 -->

The weekly [`upstream-watch`](.github/workflows/upstream-watch.yml) workflow reads the commit from the marker above, compares upstream's `main` with it, and keeps one issue labeled `upstream` listing what changed under upstream's `skills/`, grouped by the table below. Run it locally with `scripts/upstream_watch.py --dry-run`.

### History

- **v1.3.2, `d1478fcb` (2026-10-29), recorded 2026-11-20:** the pack's first base. The skills used to be vendored per repo, installed around 2026-10-06, between v1.3.1 and v1.3.2. Building this pack brought them up to v1.3.2: the fresh-context wording, `grilling`'s "yes accepts", `tdd`'s seam notes, `diagnosing-bugs`' mutation check, `wayfinder`'s label rules, `teach`'s path and quiz fixes, and `wizard/template.sh`'s fixes.
- **`abeeaf95` (2026-11-19), reviewed 2026-11-20:** nothing to port. `implement-spec`'s one change, a fresh implementer subagent per ticket and for the review fixes ([#1342](https://github.com/mattpocock/skills/pull/1342)), was already in `flow` 0.1.0. The other changes are to in-progress skills this pack doesn't take (`chief-of-staff`, `software-factory`).

## What derives from what

The script reads this table: the first column is this pack's skill, and every backticked `skills/…` path is an upstream skill it derives from.

| Skill | Plugin | Upstream | How it relates |
|---|---|---|---|
| `grill-me` | flow | `skills/productivity/grill-me`, `skills/engineering/grill-with-docs` | Merged: calls `grilling`, plus `domain-modeling` in a repo |
| `grilling` | flow | `skills/productivity/grilling` | Kept |
| `domain-modeling` | flow | `skills/engineering/domain-modeling` | Kept; reads `docs/agents/domain.md` |
| `wayfinder` | flow | `skills/engineering/wayfinder` | Kept; Linear through the repo's tracker doc |
| `research` | flow | `skills/engineering/research` | Kept; suggests `/deep-research` for web-only questions |
| `prototype` | flow | `skills/engineering/prototype` | UI branch rewritten for web and native hosts |
| `to-spec` | flow | `skills/engineering/to-spec` | Rewritten: API contract, platforms, verification, accessibility |
| `to-tickets` | flow | `skills/engineering/to-tickets` | Rewritten: one stack per ticket, contract first, `stack:*` labels |
| `implement` | flow | `skills/engineering/implement` | Rewritten as an entry point to `reference/ticket-procedure.md` |
| `implement-spec` | flow | `skills/engineering/implement-spec` | Rewritten as an orchestrator over `reference/ticket-procedure.md` and the `implementer` agent |
| `tdd` | flow | `skills/engineering/tdd` | Kept; examples split into `tests-web.md` and `tests-swift.md` |
| `codebase-design` | flow | `skills/engineering/codebase-design` | Kept |
| `spec-review` | flow | `skills/engineering/code-review` | Renamed and rewritten; reviewer prompts moved into the `spec-reviewer` and `standards-reviewer` agents |
| `pr` | flow | `skills/engineering/pr` | Rewritten: Linear closing line, acceptance criteria, evidence |
| `diagnosing-bugs` | flow | `skills/engineering/diagnosing-bugs` | Kept; adds `IOS-LOOPS.md` |
| `triage` | flow | `skills/engineering/triage` | Kept; Linear ids |
| `improve-codebase-architecture` | flow | `skills/engineering/improve-codebase-architecture` | Kept |
| `retro` | flow | `skills/engineering/retro` | Kept; reads the workflow contract's checks |
| `wizard` | flow | `skills/engineering/wizard` | Kept |
| `handoff` | personal | `skills/productivity/handoff` | Kept |
| `teach` | personal | `skills/productivity/teach` | Kept |
| `to-questionnaire` | personal | `skills/productivity/to-questionnaire` | Kept |
| `wait-what` | personal | `skills/productivity/wait-what` | Kept |
| `writing-for-agents` | personal | `skills/productivity/writing-for-agents` | Kept |

Not taken: `ask-matt` (the pipeline table in each product's `CLAUDE.md` replaces it), `setup-matt-pocock-skills` (products ship their agent docs written), and upstream's `misc`, `in-progress` and `deprecated` skills. Changes there show in the issue under "Elsewhere".

"Kept" means upstream's text, in US English, with only small local edits: tracker pointers, renamed skills, and paths.

## Porting a change

1. Open the `upstream` issue. It lists each changed file of the skills above, with links, plus the commits.
2. For each change, read the upstream diff and decide: port it, adapt it to this pack's rewrite, or skip it. A "Kept" skill usually takes the change as-is; a rewritten one usually needs adapting.
3. Port in US English, and keep this pack's own changes.
4. Note each port, or deliberate skip, in `CHANGELOG.md` under the release it ships in.
5. Move the baseline: update the table under "Baseline" and the `upstream-baseline` marker to the commit you reviewed up to. The issue closes itself on the next run if nothing newer has landed upstream.
