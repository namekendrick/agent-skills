# Worktrees

One spec is one branch, one worktree and one pull request. This file gives the git commands the [ticket procedure](ticket-procedure.md) uses to create, enter and clean up worktrees.

Claude Code's `--worktree` flag and the desktop app's worktree toggle name the branch themselves. A spec needs its own branch name (the parent's `gitBranchName`), so the procedure creates the spec worktree with git and then enters it.

## The spec worktree

- **Path:** the contract's **Location**, by default `.claude/worktrees/<parent id in lower case>`, for example `.claude/worktrees/kj-124`. Relative paths start at the main checkout's root.
- **Branch:** the spec branch.

### Create it

From the main checkout's root, after `git fetch origin`:

| The spec branch… | Command |
|---|---|
| exists locally | `git worktree add <path> <branch>` |
| exists only on the remote | `git worktree add --track -b <branch> <path> origin/<branch>` |
| doesn't exist yet | `git worktree add --no-track -b <branch> <path> origin/<base>` |

`--no-track` keeps a new spec branch from tracking the base branch; its first push (`git push -u`) sets its own upstream.

Git checks a branch out in only one worktree at a time. If `git worktree add` reports the branch is already checked out, `git worktree list` shows where: if that's the spec worktree, enter it; if it's the main checkout, hand back and ask the user to switch the main checkout to another branch.

### Enter it

Call the EnterWorktree tool with the worktree's path. It switches the session without a prompt for paths under `.claude/worktrees/`. If the tool isn't available, work from the worktree's path explicitly and say so.

### Leave it

The spec worktree stays until its PR merges, or until the human has reviewed the uncommitted work. The human removes it with `git worktree remove <path>`; the procedure never does.

## `implementer` worktrees

`implementer` runs with `isolation: worktree`, so Claude Code creates a worktree and branch for each one:

- from the session's current `HEAD` when the repo sets `"worktree": { "baseRef": "head" }`, which is the spec branch's tip when `/implement-spec` runs inside the spec worktree;
- from the remote's default branch otherwise.

Either way, the implementer checks before building, by the branch's name, which every worktree of the repo resolves to its tip:

```sh
git merge-base --is-ancestor <spec branch> HEAD
```

If that fails, it resets, which is safe because the worktree is new and holds nothing yet:

```sh
git reset --hard <spec branch>
```

### Clean up

Once an implementer's branch has merged into the spec branch and its evidence has been copied out (see [evidence.md](evidence.md)), remove its worktree and branch:

```sh
git worktree remove <path>
git branch -D <branch>
```

Claude Code also sweeps subagent worktrees that end with no changes.
