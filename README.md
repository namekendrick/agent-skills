# agent-skills

A private Claude Code plugin marketplace named `namekendrick`, with two plugins:

| Plugin | What it holds | How it's enabled |
|---|---|---|
| [`flow`](plugins/flow/README.md) | The pipeline skills and subagents: idea → spec → Linear tickets → build → verify → review → draft PR. Stack-neutral; each repo's `docs/agents/workflow.md` supplies its commands. | Per product, in the product's committed `.claude/settings.json`, with auto-update |
| [`personal`](plugins/personal/README.md) | `handoff`, `teach`, `to-questionnaire`, `wait-what` and `writing-for-agents` | At user scope only |

Product-specific skills (`setup`, `verify`, the run and scaffold skills, vendored Swift skills) stay in each product's repo.

## Layout

```text
.claude-plugin/marketplace.json   the marketplace catalog
plugins/flow/                     skills/, agents/, reference/ (shared procedure and the workflow contract)
plugins/personal/                 skills/
scripts/upstream_watch.py         compares mattpocock/skills with UPSTREAM.md's baseline
.github/workflows/                upstream-watch.yml (weekly)
CHANGELOG.md  CREDITS.md  UPSTREAM.md
```

## Using it

**In a product:** declare the marketplace and enable `flow` in `.claude/settings.json`; the [`flow` README](plugins/flow/README.md) has the snippet and lists the agent docs a product needs, chief among them `docs/agents/workflow.md`.

**On this machine,** once:

```sh
claude plugin marketplace add namekendrick/agent-skills
claude plugin install personal@namekendrick --scope user
claude plugin install flow@namekendrick --scope user
claude plugin disable flow@namekendrick --scope user
```

`flow` is installed for the whole machine but switched off there, so it loads only in a product whose `.claude/settings.json` turns it on, worktrees included. Skip the install and a product's setting does nothing; skip the `disable` and `flow` loads in every session.

**Cloud sessions** don't load plugins a repo declares. A product that runs agents there would use committed copies instead, never both in one repo. That route isn't ready: `flow`'s skills reach their shared files through `${CLAUDE_PLUGIN_ROOT}`, which copies don't have.

## Working on it

- **Try a change:** `claude --plugin-dir plugins/flow` (or `plugins/personal`) loads your working copy in place of the installed plugin.
- **Validate:** `claude plugin validate --strict .` checks the marketplace; run it on `plugins/flow` and `plugins/personal` too, since a marketplace run doesn't open the plugins' skills.
- **Release:** bump `version` in the plugin's `.claude-plugin/plugin.json`, add a `CHANGELOG.md` entry, commit, then `claude plugin tag plugins/<name>` to tag `<name>--v<version>`, and push the branch and tag. Products pick up the new version at their next session.
- **Change the workflow contract:** a change products must act on is a new contract version. Bump it in `contract-schema.md`, and describe the migration in `CHANGELOG.md`.
- **Upstream:** a weekly workflow opens an issue when mattpocock/skills changes; [`UPSTREAM.md`](UPSTREAM.md) says how to port.

Skills here are written to [`writing-for-agents`](plugins/personal/skills/writing-for-agents/SKILL.md); [`CLAUDE.md`](CLAUDE.md) has the house rules.

## Credits

Derived from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT). See [`CREDITS.md`](CREDITS.md).
