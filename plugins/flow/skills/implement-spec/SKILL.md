---
name: implement-spec
description: "Build a whole spec from /to-spec and /to-tickets: fresh implementer subagents work its ticket graph in parallel, then the spec is verified, reviewed and landed as one branch and one PR."
argument-hint: "<spec id or URL>"
disable-model-invocation: true
---

You've been given a spec: a Linear parent issue whose sub-issues are its tickets. The goal is the whole spec built on its **spec branch** in its **spec worktree**, verified and reviewed as a whole, then landed the way the workflow contract's handoff mode says.

Read `${CLAUDE_PLUGIN_ROOT}/reference/ticket-procedure.md` first. Every ticket follows that procedure: you run the steps in its `/implement-spec` column, and fresh `implementer` subagents (`flow:implementer`) run the steps in theirs, one subagent per ticket. Its **Words** section defines the terms below, **landed** among them.

The tickets aren't a list of steps. They're a **task graph** with blocking edges, so there's always a **frontier** of tickets ready to start: not yet landed, every blocker landed, and either unassigned or assigned to the driving dev. A ticket assigned to the driving dev that hasn't landed is a resume from an earlier run that stopped; one assigned to anyone else belongs to them, so it's never on the frontier.

Start every subagent with a fresh context window. Keep briefs sparse: pass **context pointers** (ticket ids, the procedure's path, the notes folder, commits) rather than copying what they point to.

## Steps

1. **Read the spec.** Fetch the parent and state its title. If the reference is ambiguous, ask; given one of its tickets, work from its parent. Read the parent's comments, then every ticket with its comments and blocking edges, to build the task graph. A parent with no tickets has no graph yet: stop and tell the user to run `/to-tickets`.

2. **Make the notes folder,** outside the repo, such as `$TMPDIR/<parent id>-notes/`: every subagent reads it. When a ticket hangs on a fact nobody has measured (what an API returns, what a tool refuses, where the spec and the code disagree), start an exploration subagent to settle it. Its notes hold what it measured, how, and each contradiction it found. Implementers read the code they change for themselves.

3. **Set up.** Run procedure steps 1 to 3 for the spec: start the parent, enter or create the spec worktree, copy its files, and run the `## Worktrees` **Prepare**. Record the spec branch's tip as the **base commit**; in `uncommitted` mode, the spec is reset to it before you finish or hand back.

4. **Start the frontier.** For each frontier ticket whose concurrency classes have room:
   - claim it (procedure step 1), unless it's already yours;
   - start an `implementer` subagent in the background, briefed with the ticket id, the procedure's path, the spec branch's name, and the notes folder.

   A ticket counts against its stack's **Concurrency** class and every class in the contract's `## Concurrency` table whose "applies when" matches it. Hold a ticket back while any of its classes is at its limit.

5. **Merge each ticket as it reports,** one at a time, in the spec worktree:
   1. Fast-forward the spec branch to the implementer's branch with `git merge --ff-only <branch>`.
   2. If that fails because the spec branch has moved on, start a fresh general-purpose subagent in the foreground, in the spec worktree (no worktree isolation), and wait for it. It cherry-picks the ticket's commits (`git cherry-pick <spec branch>..<branch>`), resolves any conflict so both tickets' behavior survives, and runs the touched stacks' **Check**.
   3. Only once the ticket's commits are on the spec branch, copy the implementer's evidence into the spec worktree, then remove its worktree and branch (`evidence.md` and `worktree.md`, next to the procedure).
   4. Add its report's **Tools** list to `tools.md` in the notes folder, for the next subagent.
   5. In `commit-and-draft-pr` mode, push the spec branch and open or update the draft PR: procedure step 7, items 3 and 4.

6. **Refill the frontier.** A merge can unblock tickets: start implementers for the new frontier, as in step 4. Repeat until every ticket has landed.

   When an implementer hands back instead of finishing: if the cause is a failure a fresh attempt could fix, start one more implementer for that ticket with the failure in its brief. Otherwise leave it claimed, leave its dependents unstarted, finish everything else, and report it; a later run resumes it.

7. **Verify and review the whole branch:** procedure steps 5 and 6 over every stack the spec touched, because merged tickets can break each other. Fix failures and findings in one fresh `implementer` at a time, briefed as in step 4 with the findings in place of the ticket, and merge its work as in step 5.

8. **Land:** procedure step 7.
   - **`commit-and-draft-pr`:** push, update the PR body with every landed ticket and its evidence, and mark it ready only if the contract's **Pull request** key says the agent does.
   - **`uncommitted`:** on the spec branch, run `git reset --mixed <base commit>`. The whole spec now sits in the working tree as unstaged changes. From here on, never commit or stage.

   Handing back early in `uncommitted` mode: run the same reset first, so the human finds the work uncommitted.

9. **Report:** procedure step 8, one comment on every ticket that landed in this run. Then tell the user where the work is (the PR link, or the spec worktree's path), which tickets, if any, are still open, and each line of `tools.md` the next spec would trip on too, which belongs in the repo's docs.
