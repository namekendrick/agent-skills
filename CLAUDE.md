# CLAUDE.md

This repo is the `agent-skills` Claude Code marketplace: `plugins/flow` holds the pipeline skills and subagents that product repos enable, and `plugins/personal` holds user-scope skills. `README.md` covers the layout, installing and releasing; `UPSTREAM.md` covers porting from mattpocock/skills.

Commits follow `type(scope): subject`, with the plugin or skill as the scope (`feat(flow): …`, `fix(spec-review): …`).

## Writing skills

- Call the Skill tool with `writing-for-agents` before creating or editing a skill, an agent or a reference file.
- Write in US English.
- Pipeline skills never name a stack's tools. They read the workflow contract (`plugins/flow/reference/contract-schema.md`): "run the stack's **Check**", not the command. Stack knowledge belongs in the product's contract, or in a per-stack reference file a skill discloses (`tdd/tests-swift.md`, `diagnosing-bugs/IOS-LOOPS.md`).
- A procedure two skills share lives once, in `plugins/flow/reference/`, reached through `${CLAUDE_PLUGIN_ROOT}/reference/…`. Point at it rather than restating it.
- A model-invoked skill's description loads in every session of every product, so keep it under about 300 characters.
- Where a skill starts a subagent, say it starts with a fresh context window.

## Changing the contract

Adding an optional key with a default needs no new version. Anything a product repo must act on (a new required key or section, a renamed or removed one) is a new contract version: bump it in `contract-schema.md`, have its "Reading the contract" step accept only the new version, and describe the migration in `CHANGELOG.md`.

## Before committing

- `claude plugin validate --strict .`, then the same on `plugins/flow` and `plugins/personal`.
- For any change products should get, bump that plugin's `version` and add a `CHANGELOG.md` entry.
