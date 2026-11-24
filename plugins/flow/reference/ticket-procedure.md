# Ticket procedure

The one procedure for building a Linear ticket. `/implement` runs it for one ticket in the current session. `/implement-spec` runs it for a whole spec, splitting the steps between itself and fresh `implementer` subagents. Both read this file, so a change here changes both.

**Before step 1,** read the workflow contract the way [contract-schema.md](contract-schema.md) says, and read `docs/agents/issue-tracker.md`: its "Implementation operations" section says how this repo claims a ticket, finds the branch name and moves states.

**One session per spec.** Only one session works on a spec at a time: never run `/implement` on a spec while `/implement-spec`, or another `/implement`, is working on it. A claim says which dev holds a ticket, not which session.

## Words

- **Parent:** the spec, a Linear issue. Its sub-issues are its **tickets**. A parent with no sub-issues is its own single ticket.
- **Spec branch:** the contract's **Branch**, by default the parent's `gitBranchName`. Every ticket of a spec lands on it. A ticket never gets a branch of its own unless the user asks for one.
- **Spec worktree:** the git worktree with the spec branch checked out, at the contract's **Location**.
- **Base:** the contract's **Base** branch, compared as `origin/<base>` after a `git fetch`: a local base branch can be stale.
- **Touched stacks:** the stacks in the contract whose **Paths** match a changed path.
- **Landed:** a ticket has landed when it's completed or canceled on the tracker, when the spec branch has a commit whose message says `Fixes <its id>`, or when it carries this procedure's report comment (step 8).
- **Hand back:** stop, keep the claim, and tell the user (or, for a subagent, the orchestrator) what's done, what failed with its output, and what's needed next.

## Who runs which step

| Step | `/implement` | `/implement-spec` | `implementer` subagent |
|---|---|---|---|
| 1. Claim | its ticket; starts the parent | starts the parent; claims each ticket as it starts one | nothing: the orchestrator claimed its ticket |
| 2. Worktree | the spec worktree | the spec worktree | its own; checks its base |
| 3. Prepare | yes | the spec worktree, without a stack | its own worktree, for its ticket's stack |
| 4. Build | yes | no | yes |
| 5. Verify | its ticket's stacks; every stack after the last ticket | every stack, at the end | its ticket's stacks |
| 6. Review | yes | the whole branch, at the end | no |
| 7. Land | by the handoff mode | by the handoff mode | a commit on its own branch |
| 8. Report | a ticket comment | a comment on every ticket | a report to the orchestrator |

## 1. Claim

Fetch the ticket and its comments, and state its title. If the reference is ambiguous, ask. Fetch the parent too: the spec lives there, and so does the branch.

What the argument can be:

- **A ticket id or URL:** that ticket is the unit of work, and its parent owns the branch.
- **A parent with no sub-issues:** it is both the ticket and the parent.
- **Prose with nothing on the tracker:** no ticket to claim, close or comment on, and no spec worktree. Work in the current checkout, on the current branch; if that's the base, create a branch for the work first and say its name.

**Claim first, before any other work:** assign the ticket to the dev driving the session and move it to the in-progress state. The assignment is the lock, so a concurrent session skips the ticket. If the parent hasn't started, move it to in-progress too; it tracks the branch's whole life.

A ticket assigned to someone else, or already completed or canceled, isn't yours to build: stop and say who has it or what state it's in. One assigned to the driving dev that hasn't landed is a **resume**: an earlier run stopped partway, so carry on from where it got to.

## 2. Worktree

[worktree.md](worktree.md) has the git commands for each case below.

**`/implement` and `/implement-spec`** work in the spec worktree. Already inside it: carry on. It exists: enter it. It doesn't: create it on the spec branch, then enter it.

Then check its state:

- **`commit-and-draft-pr`:** fetch, and fast-forward the spec branch if its remote branch is ahead (the human or CI may have pushed fixes). If they've diverged, hand back. Uncommitted changes on a resume are the ticket's own earlier work: keep them and carry on. Any other uncommitted change: hand back, and say what's there.
- **`uncommitted`:** uncommitted changes are earlier tickets awaiting the human's review. `/implement` builds on top of them and never stashes, resets, discards or reformats them. `/implement-spec` needs a clean tree to merge into, so it hands back.

**An `implementer` subagent** already runs in a worktree of its own. Before building, it confirms that its `HEAD` contains the spec branch's tip, and resets onto the branch if not.

## 3. Prepare

**Copied files first.** In a new spec worktree, copy each of the contract's **Copied files** from the main checkout (the first entry of `git worktree list`). `git worktree add` doesn't apply `.worktreeinclude`; Claude Code applies it only to worktrees it creates itself, such as an implementer's, so an implementer just checks its copies arrived and copies any that didn't.

**Then prepare.** In a new worktree, run the contract's `## Worktrees` **Prepare**. Before building a ticket, run the **Prepare** of the stack its `stack:` label names, if the stack has one and this worktree hasn't run it yet. Both are idempotent: run them again whenever dependencies change.

## 4. Build

- Read and follow the root `CLAUDE.md` and each touched stack's **Rules**. Apply the code-comment rules as you write, then read every comment in the diff before landing.
- Call the Skill tool with `tdd`, and build test-first at the seams the spec's testing decisions name. (An `implementer` has `tdd` preloaded.)
- When the repo has a scaffold skill for what you're adding (its `CLAUDE.md` lists them), use it rather than writing the boilerplate by hand.
- Run the narrowest test that covers your change as you go, and each touched stack's **Check** before calling the build done.
- Stay inside the ticket's acceptance criteria. Anything you find outside them goes in the report, not the diff.

## 5. Verify

Work out the touched stacks from the paths changed, using the scope in the table above. For "every stack", that's every path on the spec branch since the base: `git diff --name-only origin/<base>...HEAD`, plus uncommitted and untracked files.

- If the repo has a `verify` skill at its root (`.claude/skills/verify/`), call the Skill tool with `verify`: it reads the contract and verifies every touched stack. The `verify` skills nested in app folders each verify one stack; reach those through each stack's **Verify** key.
- Otherwise run each touched stack's **Check**, then follow its **Verify**: read and follow a recipe file, or call the skill it names.

Meet the contract's **Definition of done** for every kind of change this is, and collect the evidence [evidence.md](evidence.md) describes as you go.

A failure: fix it and verify again. After two failed rounds, hand back with the failing output. A failure the ticket's acceptance criteria name as expected (a batch of a wide refactor, before its integrate ticket) doesn't count.

## 6. Review

The local gate, run on everything the spec branch changes since the base, committed or not:

1. Call the Skill tool with `spec-review`, with `origin/<base>` as the fixed point and this ticket as the ticket in progress. (`/implement-spec`'s whole-branch gate names no single ticket: every ticket is in scope.)
2. Call the Skill tool with `code-review`, Claude Code's built-in bug review. Always pass the contract's review **Level** first (default `medium`): without one it reuses the last level the user typed, and never pass `max` or `ultra` unless the user asked. With no target it reviews the branch's unpushed commits plus uncommitted changes, which is the ticket's work for `/implement`. `/implement-spec`'s whole-branch gate, with everything committed, passes `origin/<base>...HEAD` as the target. Wait for its findings: in a terminal session it runs in the background and reports when it's done.
3. Fix every finding `spec-review` tags **Important**, and every bug the built-in review reports in this ticket's changes once you've confirmed it's real. A bug that predates the branch isn't this ticket's to fix: list it for the report. Fix a nit when the fix is small and clearly right, and list the rest. Verify again after fixing.

After the contract's **Rounds** of fixes (default 2), hand back with whatever is still open.

## 7. Land

By the contract's `handoff`:

**`commit-and-draft-pr`**

1. Stage the ticket's changes. Read `git status` first. The tree must be clean afterward, because the next ticket starts from it: move stray artifacts into the contract's **Artifacts** folder, and hand back over anything else that isn't the ticket's.
2. Commit on the spec branch in the contract's **Commits** format: a `type(scope): subject` line, a short body, and the closing line `Fixes <ticket id>` (none for prose work).
3. Push the spec branch with `git push -u origin <spec branch>`. Never push the base branch, force-push, or skip git hooks.
4. Find the spec branch's open PR with `gh pr list --head <spec branch> --state open --json number,url`:
   - **None:** call the Skill tool with `pr` to write the body to a file, then open a draft with `gh pr create --draft --base <base> --head <spec branch> --title "<title>" --body-file <file>`, titled in the contract's **Pull request** format, adding a `--label` for each label its **Labels** key calls for.
   - **One:** call the Skill tool with `pr` to update its body with this ticket's closing id, acceptance criteria and evidence, then `gh pr edit <number> --body-file <file>`.
5. **The last ticket:** once every ticket of the parent has landed and the gate has passed on the whole branch, the PR is ready for review. Mark it ready with `gh pr ready <number>` only if the contract's **Pull request** key says the agent does; by default the PR stays a draft, and you tell the user it's ready for them to mark.

Never merge a PR.

**`uncommitted`**

`/implement` leaves every change uncommitted in the spec worktree, and never commits, stages or pushes. `/implement-spec` merges tickets into the spec branch while it runs, then resets the branch to where it started, so the whole spec ends up uncommitted; it never pushes.

**An `implementer` subagent,** in either mode, commits its ticket on its own branch in the **Commits** format, closing line included, then rebases onto the spec branch's current tip (`git rebase <spec branch>`) so the orchestrator can fast-forward. If anything conflicted, it resolves the conflict and runs its stacks' **Check** again. It doesn't push.

## 8. Report

Leave the ticket in progress and assigned. In `commit-and-draft-pr` mode, Linear's GitHub integration moves its state when the PR opens and merges. In `uncommitted` mode, the human moves it after their review. Never edit the parent's description, or its state beyond step 1.

- **`/implement`** posts one comment on its ticket, starting with `Landed on <spec branch>` so later runs can tell the ticket has landed: then what was built; how it was verified, with the checks that ran and their results and the evidence [evidence.md](evidence.md) asks for; what the review left open; and the commit and PR link, when there is one.
- **`/implement-spec`** posts one such comment on every ticket that landed in its run, at the end.
- **An `implementer` subagent** reports back in under 200 words: its branch, its commits, the checks it ran with their results, its evidence paths, and anything open or out of scope. A **Tools** list follows, outside that limit: each surprise in the tools, the environment or a dependency that cost it time, with what it saw, the cause if it knows, and what got past it, including any setting it changed and put back. Write "none" when there were none.
