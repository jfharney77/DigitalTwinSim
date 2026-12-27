# DCI-141 Draw the row in force on NvidiaJetsonOrinNanoSuper's KitView: each mode row's three caps as bars, the CPU bar that gets shorter when the budget grows, and the module's watts stacked in a bucket the budget line closes

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

The Jetson Orin Nano Super twin's one idea is that a power mode is a row
of a table: cores online and three clock caps, kept by `nvpmodel`. Its
`KitView` draws the three mode rows (`mode-15w`, `mode-25w`, `mode-maxn`)
as identical boxes, on purpose, and the module's CPU, GPU, memory and
power-management blocks as plain regions. Nothing on the map shows what
is *in* a row, or how close the module runs to the row's watt budget. The
trace already carries both (`cpuMaxMhz`, `gpuMaxMhz`, `memoryMaxMhz`, and
`cpuWatts`, `gpuWatts`, `memoryWatts`, `socWatts`, `moduleWatts`,
`modeBudgetWatts`, `headroomWatts` on every step).

This item draws them, in two layers:

1. **Clock bars in each mode row.** Three thin bars per row (CPU, GPU,
   memory), each as long as the row's cap over the largest cap in the
   table (MAXN SUPER: 1,728, 1,020 and 3,199 MHz). The row in force is
   lit; the others stay drawn at reduced opacity, so the reader compares
   rows without stepping. The point the map makes without a caption: the
   25 W row's **CPU bar is shorter than the 15 W row's** (1,344 MHz against
   1,497.6), while its GPU bar (918 against 612) and memory bar (3,199
   against 2,133) are longer. A bigger budget is spent on the GPU and the
   memory, and the CPU gives some back.
2. **A watt bucket on the module.** A vertical bar beside the module zone,
   its height the row's budget (15 or 25 W), filled bottom-up by four
   segments (CPU, GPU, memory, SoC rest) that sum to `moduleWatts`, with
   the unused part hatched and labelled `headroomWatts`. The budget line is
   the bucket's rim, so `wattsOverModeBudget = 0` reads as "never spills".

On the twin's trace (engine run on `add-ai-factory-twins` 8a5be8a):

| Step | Phase | Row | CPU / GPU / memory / SoC W | Module W | Headroom W |
|---|---|---|---|---|---|
| 3 | low | 15W | 3.0 / 7.5 / 2.0 / 2.0 | 14.5 | 0.5 |
| 4 | switch | 25W | 1.5 / 0.5 / 1.0 / 1.5 | 4.5 | 20.5 |
| 5 | high | 25W | 3.5 / 14.0 / 3.5 / 3.0 | 24.0 | 1.0 |
| 7 | restore | 15W | 3.0 / 7.5 / 2.0 / 2.0 | 14.5 | 0.5 |

So the bucket is nearly full in both working rows, and the GPU segment
nearly doubles (7.5 to 14.0 W) between them while the CPU segment barely
moves: the same picture the clock bars draw, in watts.

## Motivation

- The twin's signature tour step, `same-silicon-new-budget`, asks the
  reader to see that one command changed the rate 1.4 times on the same
  parts. Today they must read the counters to see what changed; the bars
  put the changed caps on the row that changed.
- The CPU cap going down in the bigger row is the most surprising fact in
  NVIDIA's table and the twin never draws it.
- `future_enhancements/assets/visual_adoption.json` marks this twin's flow
  visual "na" (no rate along a path), and its viz charts are over time,
  off the map. This item stays on the map and needs no flow.

## Current state

- `NvidiaJetsonOrinNanoSuper/frontend/src/components/KitView.tsx` (266
  lines) takes `anatomy`, `active`, `selected` and tour props only; no
  `ModeState`. Mode rows and module blocks are regions from
  `backend/app/anatomy.py` (`mode-15w`, `mode-25w`, `mode-maxn`, `cpu`,
  `gpu`, `memory`, `pmic`).
- `backend/app/models.py` `ModeState` carries the caps and the per-column
  watts listed above; the mode table rows (`ModeRow`) carry each row's
  `cpu_max_mhz`, `gpu_max_mhz`, `memory_max_mhz` and `budget_watts`
  (MAXN SUPER's budget is `None`).
- `App.tsx` renders `KitView` twice (trace page and tour, lines 349 and
  409).

## Proposed design

- New pure helper `frontend/src/kitGlyphs.ts`:
  - `clockBars(rows: ModeRow[], inForce: string)`: for each row, three
    bar lengths as a fraction of the table-wide maximum per column, and a
    `lit` flag. MAXN SUPER's row has no budget, so its bars draw and its
    label reads "no budget".
  - `wattBucket(state: ModeState)`: segment heights in watts in the order
    CPU, GPU, memory, SoC; `rim = modeBudgetWatts`; `headroom =
    rim − moduleWatts`; returns `null` when the module is off. Throws if
    the segments do not sum to `moduleWatts` within 0.05 W.
- `KitView` gains optional `state?: ModeState` and `modes?: ModeRow[]`
  props. Without them it draws exactly as before (the tour's camera
  frames stay valid). The bars sit inside each mode row's box, under its
  label; the bucket sits in the module zone's right margin, full module
  height = 25 W so the 15 W rim visibly sits lower.
- Colours from the shared palette by region kind (`cpu`, `gpu`, `memory`,
  `regulator`); hatch for headroom; text on fills checked by DCI-035's
  contrast helper once it lands.
- Reduced motion: no animation; the bucket simply redraws per step.

## Implementation steps

1. Write `kitGlyphs.ts` with Vitest cases: the 25 W row's CPU fraction is
   below the 15 W row's; bucket segments on step 5 are 3.5 / 14.0 / 3.5 /
   3.0 with 1.0 W headroom; the off step returns `null`; a corrupted state
   whose segments miss `moduleWatts` throws.
2. Add the props to `KitView`, draw the bars and the bucket, keep the
   no-props path identical (snapshot the SVG without props before and
   after).
3. Pass `state` and the response's mode table from `App.tsx` on the trace
   page; leave the tour call unchanged unless a tour step asks for it.
4. Add a smoke assertion that the bucket's rim label reads "25 W" on the
   `high` step.

## Acceptance criteria

- On step 5 the map shows the 25 W row lit, its CPU bar visibly shorter
  than the 15 W row's, and a bucket filled to 24 of 25 W with 1.0 W
  hatched.
- The bucket's segments always sum to `moduleWatts`; the helper's test
  proves it on every trace step.
- With no `state`, `KitView`'s SVG is byte-identical to today's.
- `npm run build` and the twin's Vitest pass.

## Effort estimate

M (about 4 hours): one pure helper with four tests, two SVG layers in an
existing component, one prop thread through `App.tsx`. No engine change.

## Risks

- The mode boxes are small; three bars plus a label may crowd them at
  phone width. Fall back to the lit row only below 760 px.
- The table's caps are NVIDIA's documented figures; the per-column watts
  are the twin's illustrative split. The bucket's caption must say the
  split is illustrative, as the README does.

## Status history

- 2026-12-09: Proposed (00:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing kitGlyphs.ts and the backend anatomy change. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
