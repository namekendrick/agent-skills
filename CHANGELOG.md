# Changelog

Each plugin carries its own version in its `.claude-plugin/plugin.json`. Products enable `flow` with auto-update, so every release reaches them at their next session: bump the version for every change products should get, and say here what changed and whether a product repo has to act.

## Unreleased

- **The marketplace is renamed `namekendrick`** (it was `miindy`, a name kept for an app; `agent-skills`, the repo's name, is reserved for Anthropic's marketplaces), so the plugins are now `flow@namekendrick` and `personal@namekendrick`. A product repo has to act: in `.claude/settings.json`, rename the `miindy` key under `extraKnownMarketplaces` to `namekendrick`, and `flow@miindy` under `enabledPlugins` to `flow@namekendrick`. Each machine runs `claude plugin marketplace remove miindy`, then `claude plugin marketplace add namekendrick/agent-skills`, then installs its plugins again under the new name. Neither plugin changes, so neither version moves.
- **Installing `flow`:** each machine installs it at user scope and disables it there, as the README's _On this machine_ now shows, so it loads only in products whose `.claude/settings.json` turns it on, worktrees included. The `flow` README's old step left it on in every session. Neither plugin changes, so neither version moves.
- **Upstream:** reviewed mattpocock/skills up to `abeeaf95` (2026-11-19) and moved the baseline there. Nothing to port: `implement-spec`'s fresh implementer per ticket was already in `flow` 0.1.0. Neither plugin changes, so neither version moves.

## flow 0.4.0 (2026-11-30)

`/add-transcript` transcribes each talk on the machine and gives it a folder of its own. Reads workflow contract 1. A product repo with a reference corpus has two files to change, under **Moving a corpus to talk folders**; any other repo has nothing to do.

### Changed

- **Local transcription is the standard.** `fetch-transcript.py` downloads a video's audio and metadata in one `yt-dlp` call, transcribes the audio with `mlx-whisper` (`whisper-large-v3-turbo`), and deletes the audio. It replaces the caption download, which YouTube answered with HTTP 429 for over two hours on 2026-11-30 while audio and metadata went through. A transcript made this way carries `source: whisper-large-v3-turbo`, a note under its title saying how it was made and which spellings it was given, and paragraphs cut at the speaker's pauses. `--captions` still takes YouTube's captions, when the user asks for them.
- **Every talk gets a talk folder,** `transcripts/<channel>/<title>/` or `transcripts/_other/<channel>/<title>/`, holding its `transcript.md` and its slides. Renaming a talk means renaming its folder. A flat `<title>.md` transcript stays where it is.
- **The main agent runs every fetch itself, one URL at a time,** before any subagent starts. Before, each subagent fetched its own, so requests and their retries went out in parallel. `yt-dlp` runs with its plain defaults, logged out, whatever config or plugins the machine has. A block (HTTP 429 or 403, a sign-in wall, a bot challenge) ends the fetching, and the next attempt is the user's call. Cookies, browser impersonation, proxies and PO-token plugins are out of bounds.
- **One summary agent per talk,** even for a single URL, writes the summary from the transcript and every slide. It spells names as the slides do, marks a figure that only a slide carries as shown, lists each disagreement between the talk and its slides under Caveats, and labels the through-line `**Through-line:**`.
- **Verification** proves the body unchanged against a build copy the script saves outside the repo, measures line widths in characters (a byte count reads an en dash as three), and checks one slide's figures against the summary. The quote check and the name search now read the body alone: run on the whole file, the quote check found every quote in the summary that held it, and could not fail.

### Added

- **Slides:** `--slides <folder>` copies a folder of screenshots into the talk folder as `slide-01.png` onward, in the order they were captured, and leaves the originals in place. The order comes from the time in each macOS screenshot name, since those names sort wrongly as text; every copy's checksum is verified. `--slides <folder> --into <talk folder>` adds slides to a talk already fetched.
- **A quality report** after each transcription: words a minute, how much of the video the speech covers, the longest gaps, the opening segments, the segments dropped as failed, doubtful segments and repeated phrases. The main agent reads it before handing the talk off.
- **`--check`** names each missing dependency with how to get it, and says what the first run still has to download.

### What each machine needs

`uv`, `deno` and `ffmpeg`, on an Apple Silicon Mac. `yt-dlp` and `mlx-whisper` run through `uvx`, out of uv's cache, so a `yt-dlp` installed any other way goes unused. The first transcription on a machine installs `mlx-whisper` with PyTorch (about 1.3 GB) and downloads the model (1.6 GB) into the Hugging Face cache; the skill tells the user before it does.

### Moving a corpus to talk folders

1. **`docs/reference/README.md`:** adopt the talk-folder layout, `transcripts/<channel>/<title>/transcript.md` and `transcripts/_other/<channel>/<title>/transcript.md`, with a talk's slides beside its transcript as `slide-NN.<ext>`. Say that a transcript's `source:` names YouTube's captions or a local Whisper run, and that transcripts filed before this stay flat. Where the corpus is kept out of git, check that the ignore rule covers a talk's slides too.
2. **`docs/reference/MANIFEST.md`:** limit the generator under **Regenerating this table** to `transcripts/` and `documents/`, for example `git ls-files -oi --exclude-standard -- docs/reference/transcripts docs/reference/documents` in place of `-- docs/reference`. A generator that reads all of `docs/reference/` gives a row to any other untracked Markdown there, such as the index of a folder of captures. A talk's row now ends in `<title>/transcript.md`.

## flow 0.3.0 (2026-11-30)

Adds `/add-transcript`. Reads workflow contract 1, and a product repo has nothing to do unless it wants a reference corpus.

### Added

- **`/add-transcript <url>…`** files YouTube videos in the repo's reference corpus: it fetches each video's captions with `yt-dlp`, files the transcript under its channel, writes a summary of the whole conversation, and adds the video's row to `docs/reference/MANIFEST.md`. Several URLs get one subagent each, with a fresh context window, and a single manifest update at the end. It reads `docs/reference/README.md` first and stops in a repo that has none.
- It replaces the copies that product repos kept under `.claude/skills/`, which had drifted apart; it starts from the newest of them. When no captions land, its script now prints yt-dlp's error, so a rate limit no longer reads as a video without captions. Its topic search now reads a corpus kept out of git, which it used to skip entirely, and its manifest check no longer trips on a blank line after the table.

## flow 0.2.0 (2026-11-24)

From the retro of the first spec built end to end. Reads workflow contract 1, and a product repo has nothing to do.

### Changed

- **`implement-spec`** keeps what subagents learn about the tools: an `implementer`'s report ends with a **Tools** list, the orchestrator adds it to `tools.md` in the notes folder, every later subagent reads it, and the user hears which lines belong in the repo's docs. Before, a finding made at 1 a.m. was made again at 4.
- **Exploration** settles facts nobody has measured and contradictions between the spec and the code. A map of the code is left out: an implementer reads the code it changes anyway.
- **An `implementer` checks its base** against the spec branch's name. A brief carried the tip's hash, which could be mistyped.
- **`to-tickets`** gives a rename or a move across many files its own ticket, ahead of the slices that use it.
- **`to-spec`** commits the glossary and ADR changes an interview leaves uncommitted on the spec's branch, in `commit-and-draft-pr` mode, so the spec's worktrees have them.

## flow 0.1.0 (2026-11-20)

First release. It replaces the copies of mattpocock/skills that each repo vendored and patched on its own. Reads workflow contract 1.

### Added

- **The workflow contract,** [`reference/contract-schema.md`](plugins/flow/reference/contract-schema.md): `docs/agents/workflow.md` with `contract: 1` holds each repo's stacks (paths, Check, Verify, Run, Prepare, rules, reviewers, evidence), its API contract, worktrees, concurrency classes, definition of done, branch and PR conventions, review rules and handoff mode. Pipeline skills read it instead of naming any stack's tools, and stop when it's missing or a different version.
- **One ticket procedure,** [`reference/ticket-procedure.md`](plugins/flow/reference/ticket-procedure.md): claim, worktree, prepare, build, verify, review, land, report. `/implement` and `/implement-spec` both run it, so they can't drift apart.
- **`reference/worktree.md` and `reference/evidence.md`:** the spec worktree on the Linear parent's branch, created with git and entered with EnterWorktree; and what counts as evidence, where it's kept and where it's shown.
- **Agents:** `implementer` (its own worktree, `tdd` preloaded), and the read-only `spec-reviewer` and `standards-reviewer`, which now hold the review prompts and the smell baseline.
- **`tdd/tests-swift.md`** and **`diagnosing-bugs/IOS-LOOPS.md`:** Swift Testing examples, and the simulator's versions of the feedback loops.

### Changed, compared with the vendored copies

- **`code-review` is now `spec-review`,** so Claude Code's built-in `/code-review` works again. It keeps the Spec and Standards axes, adds one axis per stack reviewer the contract names, and leaves bugs to the built-in review.
- **`grill-with-docs` is merged into `grill-me`,** which adds `domain-modeling` whenever it runs in a repo.
- **`implement` and `implement-spec`:** one spec is one branch, one worktree (`.claude/worktrees/<parent id>`) and one PR. The handoff mode comes from the contract: `commit-and-draft-pr` commits each ticket with `Fixes <id>`, pushes the spec branch and keeps a draft PR up to date, which stays a draft for you to mark ready unless the contract says otherwise; `uncommitted` keeps the old hand-off. The local review gate is `spec-review` plus the built-in `/code-review` at an explicit level (default `medium`), with at most two rounds of fixes. One session works on a spec at a time, and a re-run resumes the tickets that haven't landed. `implement-spec` starts a fresh `implementer` per ticket, respects the contract's concurrency classes, and lands tickets by fast-forward or cherry-pick.
- **`to-spec`:** adds API Contract (with its compatibility stance), Platforms, Verification and Accessibility sections, and a size check against the PR size budget.
- **`to-tickets`:** one stack per ticket with a `stack:<name>` label, the API contract ticket first, and the proof each ticket needs in its acceptance criteria. A breaking API change expands and moves every client in this spec; removing the old shape becomes a separate follow-up, gated on the oldest supported client. Tickets always hang off a published spec. Linear only.
- **`pr`:** a Linear closing line for the landed tickets (the parent joins it once every ticket has landed), their acceptance criteria for reviewers without Linear access, evidence as the contract asks, and stack-neutral examples.
- **`prototype`:** UI variants for web and native hosts, started with the stack's Run.
- **`triage`, `wayfinder`, `domain-modeling`, `retro`:** point at the repo's agent docs and the workflow contract instead of `/setup-matt-pocock-skills`, and use Linear ids.
- **Ported from upstream v1.3.2:** fresh-context subagents (`grilling`, `research`, `improve-codebase-architecture`, `codebase-design`'s design-it-twice, `wayfinder`), `grilling`'s "yes accepts your recommendation", `tdd`'s note on what each seam catches and misses, `diagnosing-bugs`' mutation check, `wayfinder`'s label, cross-reference and research-branch rules, and the `wizard/template.sh` fixes.

### Removed

- `ask-matt`, `setup-matt-pocock-skills` and `excalidraw-skill`.
- The Codex `agents/openai.yaml` files, and the local-markdown, GitHub and GitLab tracker branches.

### Moving a repo from vendored copies to `flow`

1. Write `docs/agents/workflow.md` with `contract: 1` (examples in `contract-schema.md`), and keep `issue-tracker.md`, `triage-labels.md` and `domain.md`.
2. Delete the vendored copies of every skill this pack ships, and their `skills-lock.json` entries. Keep product skills such as `setup`.
3. Enable `flow@namekendrick` in `.claude/settings.json` (the `flow` README has the snippet), and install it once per machine, switched off at user scope (the README's _On this machine_).
4. Pick the handoff mode. Moving from "never commit" to `commit-and-draft-pr` also wants the push guards in hooks and lefthook first.

## personal 0.1.0 (2026-11-20)

- `handoff`, `teach`, `to-questionnaire`, `wait-what` and `writing-for-agents`, from mattpocock/skills v1.3.2 in US English. `teach` gets upstream's workspace-path and quiz-order fixes.
