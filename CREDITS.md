# Credits

## mattpocock/skills

Most of this pack derives from [Matt Pocock's skills](https://github.com/mattpocock/skills), released under the MIT License. [`UPSTREAM.md`](UPSTREAM.md) lists which skill derives from which, and the upstream commit they're based on: v1.3.2, `d1478fcb`.

The upstream copyright and permission notice is kept in [`LICENSE`](LICENSE), and in each plugin's own `LICENSE`, so it travels with the plugin when Claude Code installs it:

> MIT License
>
> Copyright (c) 2026 Matt Pocock

The rewrites, the shared reference files in `plugins/flow/reference/`, the three `flow` agents and the upstream-watch tooling are this pack's own work, built on that base. `flow`'s `add-transcript` is this pack's own too, with no upstream.

## HumanLayer's show-me

`flow`'s `pr` skill copies the menu of visuals in its Summary section from [Dex Horthy](https://github.com/dexhorthy)'s [`show-me`](https://github.com/humanlayer/skills/blob/main/plugins/show-me/skills/show-me/SKILL.md) skill, from `humanlayer/skills` (MIT, Copyright (c) 2026 HumanLayer). The full notice is in [`plugins/flow/skills/pr/CREDITS.md`](plugins/flow/skills/pr/CREDITS.md).

## Ideas the skills build on

- **Martin Fowler**, *Refactoring*, chapter 3: the code smells in `standards-reviewer`'s baseline.
- **John Ousterhout**, *A Philosophy of Software Design*: deep modules, and "design it twice".
- **Michael Feathers**, *Working Effectively with Legacy Code*: the seam.
