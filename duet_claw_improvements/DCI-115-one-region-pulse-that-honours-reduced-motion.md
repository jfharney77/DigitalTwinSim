# DCI-115 One region pulse for every twin, and it stops for readers who ask for less motion: 118 copied keyframes move to twin-ui, and a check proves no map moves under reduced motion

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

Every twin highlights the regions a trace step is acting on with the same
CSS animation, `region-pulse 1.4s ease-in-out infinite`. The keyframe is not
shared: it is copied into 118 separate `frontend/src/styles.css` files. The
shared library already knows how to behave under `prefers-reduced-motion`
(`twin-ui`'s `flowpath.css` removes moving dashes and stops the pulse on
maps that carry a `FlowLayer`), but that rule only reaches 25 twins. In at
least 81 of the 118 twins nothing stops the pulse for a reader whose system
asks for reduced motion, and because a step's active regions stay active
while playback is paused, the pulse runs indefinitely.

This item moves the pulse (and the 18 copies of the `flowdash` dash
animation) into one `twin-ui` stylesheet with a single reduced-motion rule
that replaces the pulse with a static, equally visible highlight, deletes the
copies, and adds an e2e check that loads each twin with reduced motion
emulated and asserts no infinite animation is running.

## Motivation

- Accessibility: motion that starts on its own and repeats is a known
  trigger for vestibular discomfort, and the operating-system setting exists
  so pages can honour it. The repo's own `ACTIVE_TWIN_SPEC.md` already
  promises that reduced motion "swaps camera tweens for cuts"; the region
  pulse breaks that promise on most maps.
- Maintenance: 118 copies of one keyframe drift. A colour or timing change
  today is 118 edits; after this it is one.
- It is cheap and mechanical, and the check keeps it fixed as new twins are
  scaffolded.

## Current state

Counted on `add-ai-factory-twins` at `8a5be8a` with `git grep`:

- `@keyframes region-pulse` appears in 118 files, all named
  `<Twin>/frontend/src/styles.css`; the declaration
  `animation: region-pulse 1.4s ease-in-out infinite;` appears 120 times
  (some twins apply it to more than one selector, for example three in
  `DellAlienware/frontend/src/styles.css`).
- `@keyframes flowdash` appears 18 times and `flow-dash` 6 times, with
  `.flow-slow`, `.flow-mid` and `.flow-fast` rules copied alongside.
- `packages/twin-ui/src/components/flowpath/flowpath.css` has two
  `@media (prefers-reduced-motion: reduce)` blocks; the second stops
  `svg:has(.flowpath-layer) .region-active rect` from pulsing, so only maps
  with a `FlowLayer` (25 twins use it) are covered.
- 19 top-level directories mention reduced motion anywhere in their
  frontend source. Twins with the region pulse and neither their own
  reduced-motion text nor a `FlowLayer`: 81. (A mention does not prove the
  pulse is covered, so 81 is a lower bound.)
- `e2e/` has contrast, keyboard, flowpath and smoke checks; none emulates
  reduced motion.
- `scripts/new_twin.py` scaffolds new twins, presumably from a template
  that carries the copied keyframe; the build should confirm where it comes
  from.

## Proposed design

1. **One stylesheet.** `packages/twin-ui/src/styles/motion.css`, imported by
   twin-ui's entry so every twin gets it:
   - `@keyframes twin-region-pulse` (same timing and opacity range as today)
     and `.region-active rect { animation: twin-region-pulse 1.4s
     ease-in-out infinite; }`;
   - the three `flow-*` dash classes with one `@keyframes twin-flowdash`;
   - `@media (prefers-reduced-motion: reduce)`: no animation on either; the
     active region instead gets a static outline 1.5x the normal stroke in
     the kind's active colour, so "which region is active" stays as visible
     as at the pulse's brightest; flow lines show static arrowheads, the
     same way `flowpath.css` already does.
2. **Delete the copies** with a codemod (`tools/dedupe_motion_css.py`) that
   removes exactly the known keyframe and rule blocks from each
   `styles.css` and fails loudly on any twin whose copy differs from the
   canonical text, so local variations are reviewed, not lost.
3. **A check.** `e2e/reduced_motion.check.mjs`: for each twin in the
   gallery, open it with `page.emulateMedia({ reducedMotion: "reduce" })`,
   advance one trace step so regions are active, wait 2 s, and assert
   `document.getAnimations().filter(a => a.effect.getTiming().iterations
   === Infinity && a.playState === "running")` is empty. A second pass
   without emulation asserts the pulse still runs, so the check cannot pass
   by deleting the highlight.
4. **Scaffold.** `scripts/new_twin.py` stops writing the keyframe.

## Implementation steps

1. Write `motion.css` and import it in twin-ui; confirm the class names match
   the 118 copies (`region-active`, `flow-slow`, `flow-mid`, `flow-fast`).
2. Write and run the codemod; review the list of twins whose copy differed.
3. Build every frontend (`npm run build` per twin or the workspace build).
4. Write the e2e check and add it to `e2e/run_check.sh`.
5. Update `ACTIVE_TWIN_SPEC.md`'s reduced-motion line to name `motion.css`.

## Acceptance criteria

- `git grep "@keyframes region-pulse"` finds one file, in twin-ui.
- The reduced-motion check passes for every gallery twin, and its normal-
  motion pass still finds the pulse running.
- With reduced motion on, the active region is still distinguishable from
  inactive ones (it is added to the DCI-035 contrast fixtures as an outline).
- No twin's trace, numbers or golden digest changes.

## Effort estimate with reasoning

M (about 4 to 6 hours). The stylesheet and the check are an hour each; the
codemod over 118 files and the review of the copies that drifted is the
bulk, with a full frontend build to finish.

## Risks

- Some twins may have restyled the pulse on purpose (a different opacity or
  selector). The codemod refuses those, and each gets a deliberate choice.
- CSS load order: a twin's own later rule could override the shared one.
  The check catches that in the browser, which is why it tests computed
  animations rather than the source.
- Headless browsers report `getAnimations()` for CSS animations reliably in
  Chromium; if another engine is added to the e2e matrix, re-check.

## Status history

- 2026-12-08: Proposed. Counts taken with `git grep` on `8a5be8a` across
  all twins (`@keyframes region-pulse` 118 files, the animation declaration
  120 times, `flowdash` 18, reduced-motion mentions in 19 directories,
  `FlowLayer` in 25), and `flowpath.css` and `ACTIVE_TWIN_SPEC.md` read for
  the existing rule and promise.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing styles/motion.css and e2e/reduced_motion.check.mjs. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
