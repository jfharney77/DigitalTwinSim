# DCI-035 A contrast check for text drawn on the diagrams' own fills

- **Category:** Other
- **Priority:** —
- **Status:** Implemented (`15ddf9c5`)
- **Effort:** M
- **Added:** 2026-12-04

## Summary

Add a check that measures the contrast of every SVG label against the shape
drawn directly under it, in every twin's diagrams, in both themes and at
every activity colour a diagram can paint. The Visual set made the smoke
spec fail any axe `color-contrast` violation, but that rule judges text
against CSS backgrounds; a label inside an SVG `<g>` sits on a `<rect>` or
`<path>` fill that axe does not treat as its background. The diagrams are
the twins' main content, and their activity ramps can drive label contrast
far below WCAG AA exactly when the twin is busy.

## Motivation

- One concrete case, computed from the colours in
  `PhysicsAIFactory/frontend/src/components/FactoryView.tsx`: the block label
  `#e8eef7` is 11.43:1 on the idle fill `#233043`, but 2.91:1 on the
  half-busy blue `#2596be` and 2.35:1 on the busy green `#5fae4e`; the stat
  text `#dce6f2` drops to 2.18:1. WCAG AA asks for 4.5:1 (3:1 for large
  text). These labels change colour with the trace, so a single screenshot
  at step 0 cannot catch them.
- `e2e/smoke.spec.ts` (Visual set, `aef1dbd`) filters `results.violations`
  for critical issues and `color-contrast`, and ignores
  `results.incomplete`, which is where axe usually reports text whose
  background it cannot determine. Whether axe reports these SVG labels as
  incomplete or skips them must be confirmed in step 1; either way they do not
  fail the gate today.
- `future_enhancements/09` (dark mode) states "text contrast is at least
  4.5:1 in both themes, checked by an axe run in the smoke spec", and
  `/17` (accessible maps) and `/22` (one palette) are built. None of them
  measures SVG text against SVG fills. DCI-031 fixes one view by hand; this
  item finds the rest and keeps them fixed.

## Current state

- `e2e/smoke.spec.ts`: axe `analyze()` per route, light or dark per
  `SMOKE_COLOR_SCHEME`, violations only.
- `e2e/chrome_survey.cjs`: a fast axe survey of page-chrome contrast, light
  and dark, explicitly "not the gate".
- `scripts/gen_palette.py` and twin-ui's `kindStyles` / `kindActiveFills`
  give the narrative twins one region palette; many physics apps still paint
  with local hex ramps (for example `FactoryView.tsx`'s `STOPS`).

## Proposed design

Two layers, cheap first.

1. **Static palette check (Python, no browser).**
   `scripts/check_diagram_contrast.py` reads twin-ui's palette tokens and a
   small registry of local ramps (`frontend/src/**/*.tsx` constants named in a
   per-twin `contrast.json`: text colour, fill stops, plate colour if any),
   samples each ramp at 11 points from 0 to 1, and computes the WCAG ratio
   `(L1 + 0.05) / (L2 + 0.05)` with relative luminance from linearised sRGB.
   Fails below 4.5:1 for text under 18.66 px equivalent and 3:1 above, with
   an allow-list entry that must name a reason. Runs in `pytest` at the repo
   root like the other generators' `--check` modes.

2. **Rendered check (Playwright, in the smoke spec).** After the axe scan,
   for each `svg text` element: read its computed `fill`, find the topmost
   filled shape under the text's bounding-box centre with
   `document.elementsFromPoint` (filtering to SVG shapes inside the same
   `svg`), composite any fill opacity over the shapes below, and compute the
   ratio. Do this on each route in `smoke.json` and again after the route's
   `play` action (where the manifest has one) has advanced the trace, so busy
   colours are sampled, not only the opening state. Report
   failures in axe's format; `SMOKE_AXE=report` prints, `enforce` fails.

The static layer catches ramps before a browser starts; the rendered layer
catches what the static registry misses (text placed over a neighbour, a
plate the registry does not know).

## Implementation steps

1. Confirm what axe does with an SVG `<text>` over a `<rect>` (one minimal
   page under `e2e/`), and record it in the spec's status history.
2. Write the WCAG helper once, in Python and in TypeScript, with the same
   test vectors (black on white 21:1, `#777` on white about 4.48:1, and the
   four FactoryView values in this spec).
3. Write `check_diagram_contrast.py` and start `contrast.json` for the
   physics apps that use local ramps; wire it into the root pytest.
4. Add the rendered pass to `e2e/smoke.spec.ts` behind `SMOKE_SVG_CONTRAST`
   (default `report` for one week of runs, then `enforce`).
5. Survey all twins with the report mode, file the failures as one list in
   this spec, and fix the cheap ones (label plates or text colour flips) in
   follow-ups.

## Acceptance criteria

- The helper reproduces the test vectors to two decimals in both languages.
- The static check flags `FactoryView.tsx`'s ramp at 2.18:1 and passes once
  DCI-031's plates (or another fix) land.
- The rendered pass reports, on the AIFactory twin, the same labels the static
  check flags, at a busy step.
- With `SMOKE_SVG_CONTRAST=enforce`, a deliberately low-contrast label on a
  fixture page fails the smoke run.
- Running time added to a twin's smoke run is under ten seconds.

## Effort estimate with reasoning

**M (about 5 to 6 hours).** The maths is one formula; the work is the
element-under-text lookup, the registry for local ramps, and running the
report across many twins once. Fixing what it finds is separate work.

## Risks

- **Gradients and images under text.** A label over a gradient or a photo has
  no single background. The rendered pass samples the shape's fill at the
  text centre and marks gradients as "check by eye" rather than guessing.
- **Noise.** The first survey may flag dozens of labels. Report mode first,
  and an allow-list that needs a reason, keep it from becoming a wall of red.
- **Theme coupling.** Some diagrams keep a dark canvas in the light theme on
  purpose; the check must use the colours actually painted, not the page
  theme.

## Status history

- 2026-12-04: Proposed. FactoryView ratios computed from its source colours
  while writing the spec.
- 2026-12-06 00:00 ET check: **In progress** after John's `8a5be8a` on `add-ai-factory-twins`. `e2e/svg_contrast.ts` and `e2e/svg_contrast.json` exist and are enforced only for the listed components (118 per the commit); the rest report, and GPU still has dim labels. Next step: fix GPU's dim labels, add the remaining components to `svg_contrast.json`, then make enforcement repo-wide.
- 2026-12-12 00:00 ET check: **Implemented** in John's `15ddf9c5` on `add-ai-factory-twins`: `svg_contrast.json` now covers the GPU view and the smoke test checks the contrast of every component, with a reasons list for the exceptions.
