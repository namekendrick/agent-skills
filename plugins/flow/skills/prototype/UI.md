# UI Prototype

Generate **several radically different UI variations** of one screen, switchable from a floating bar that only development builds show. The user flips between variants in the running app, picks one (or steals bits from each), then throws the rest away.

If the question is about logic/state rather than what something looks like, this is the wrong branch. Use [LOGIC.md](LOGIC.md).

## When this is the right shape

- "What should this page look like?"
- "I want to see a few options for this dashboard before committing."
- "Try a different layout for the settings screen."
- Any time the user would otherwise spend a day picking between three vague mockups in their head.

## Two sub-shapes: strongly prefer sub-shape A

A UI prototype is much easier to judge when it's **butting up against the rest of the app**: real navigation, real data, real density. A throwaway screen on its own is a vacuum: every variant looks fine in isolation. Default to sub-shape A whenever there's a plausible existing screen to host the variants. Only reach for sub-shape B if the prototype genuinely has no nearby home.

### Sub-shape A: adjustment to an existing screen (preferred)

The screen already exists. Variants render **in place of its content**, chosen by a variant selector (below). The existing data loading, navigation and auth all stay. Only the rendering swaps. This is the default; pick it unless there's a specific reason not to.

If the prototype is for something that doesn't yet have a screen but *would naturally live inside one* (a new section of the dashboard, a new card on the settings screen, a new step in an existing flow), it's still sub-shape A. Mount the variants inside the host screen.

### Sub-shape B: a new screen (last resort)

Only use this when the thing being prototyped genuinely has no existing screen to live inside (e.g. an entirely new top-level surface, or a flow that can't be embedded anywhere sensible).

Create a **throwaway route or screen** following whatever navigation convention the project already uses, reachable only in development builds. Don't invent a new top-level structure. Name it so it's obviously a prototype (e.g. include the word `prototype` in the route or file name). Same variant selector.

Before committing to sub-shape B, sanity-check: is there really no existing screen this could be embedded in? An empty screen hides design problems that a populated one would expose.

In both sub-shapes the floating bar is identical.

## How a variant is selected

Follow the host platform's convention, and check the stack's **Rules** for one the repo already uses:

- **Web:** a `?variant=` URL search param, so a variant is shareable and survives a reload.
- **Native app:** a development-only launch argument or deep link picks the starting variant, and, where the UI framework has previews, the code also declares one preview per variant, so each renders without running the app.

## Process

### 1. State the question and pick N

Default to **3 variants**. More than 5 stops being radically different and starts being noise, so cap there.

Write down the plan in one line, in the prototype's location or a top-of-file comment:

> "Three variants of the settings screen, switchable from the prototype bar, on the existing settings route."

This works whether the user is here to push back or not.

### 2. Generate radically different variants

Draft each variant. Hold each one to:

- The screen's purpose and the data it has access to.
- The project's component library / styling system, whatever it is.
- A clear name per variant, e.g. `VariantA`, `VariantB`, `VariantC`.

Variants must be **structurally different**: different layout, different information hierarchy, different primary affordance, not just different colors. Three slightly-tweaked card grids isn't a UI prototype, it's wallpaper. If two drafts come out too similar, redo one with explicit "do not use a card grid" guidance.

### 3. Wire them together

Create a single switcher where the screen renders:

```text
variant = the selected variant, default "A"
render VariantA, VariantB or VariantC by variant, with the screen's data
render PrototypeBar(variants: A, B, C; current: variant)
```

For sub-shape A (existing screen): keep all the existing data loading above the switcher; only the rendered subtree changes per variant.

For sub-shape B (new screen): the throwaway screen mounts the same switcher.

### 4. Build the floating bar

A small bar fixed at the bottom-center of the screen with three pieces:

- **Left arrow**: cycles to the previous variant (wraps around).
- **Variant label**: shows the current variant key and, if the variant has a name, that name too. e.g. `B (Sidebar layout)`.
- **Right arrow**: cycles forward (wraps around).

Behavior:

- Switching updates the selection the platform's way: on the web through the router (`replace`, not `push`), so the URL stays shareable and reload-stable; in a native app in memory, starting from the launch argument.
- Keyboard: `←` and `→` also cycle, where the platform has a keyboard, except while a text field has focus.
- Visually distinct from the screen (e.g. high-contrast pill, subtle shadow) so it's obviously not part of the design being evaluated.
- Absent from production builds: gate it on a development-only check (an environment check on the web, a debug-only build condition in a native app), so a stray prototype merge can't ship the bar to users.

Put the bar in a single shared component so both sub-shapes can reuse it. Locate it wherever shared UI lives in the project.

### 5. Hand it over

Tell the user how to see each variant: the URL with its `?variant=` keys, or the run command with the variant argument and the names of the previews. The user will flip through whenever they get to it. The interesting feedback is usually **"I want the header from B with the sidebar from C"**, which is the actual design they want.

### 6. Capture the answer and clean up

Once a variant has won, capture the answer (which variant and why), then capture the prototype the way the [SKILL](SKILL.md) describes. Fold the winner into the real code and move the rest onto the throwaway branch, not into main:

- **Sub-shape A**: fold the winner into the existing screen; drop the losing variants and the bar from main.
- **Sub-shape B**: promote the winning variant to a real screen; drop the throwaway screen and the bar from main.

The full set of variants is the primary source, so it lands on the throwaway branch, not the bin, since variant code and the bar left in the main branch rot fast and confuse the next reader.

## Anti-patterns

- **Variants that differ only in color or copy.** That's a tweak, not a prototype. Real variants disagree about structure.
- **Sharing too much code between variants.** A shared header is fine; a shared layout defeats the point. Each variant should be free to throw out the layout.
- **Wiring variants to real mutations.** Read-only prototypes are fine. If a variant needs to mutate, point it at a stub: the question is "what should this look like", not "does the backend work".
- **Promoting the prototype directly to production.** The variant code was written under prototype constraints (no tests, minimal error handling). Rewrite it properly when you fold it in.
