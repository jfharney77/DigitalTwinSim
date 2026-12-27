# DCI-286 Draw the engine comparison on PhysicsClient's LegTable: a bar for tokens per second and one for tokens per joule on each engine's row, the platform's share shaded inside the efficiency bar, and the row no other engine beats marked, so the CPU leg reads as beaten on every column at a glance

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

`PhysicsClient/frontend/src/components/LegTable.tsx` ("Results by engine")
prints one row of six numbers per inference leg: tok/s, tok/J engine,
tok/J system, system W and dB(A). The comparison it exists for (which
engine to run a local model on) has to be done in the reader's head.

This item keeps the table and its numbers and adds three drawn things:

1. **Two inline bars per row**, on shared scales across rows: tokens per
   second, and tokens per joule.
2. **The platform's share inside the efficiency bar.** The bar's full
   length is tok/J measured at the engine; the solid part is tok/J of the
   whole system. The hatched remainder is what the rest of the laptop
   (screen, memory, fans, idle silicon) costs per token. It is the
   number the table already carries twice and nobody subtracts.
3. **A "beaten by" tag** on any row that another row beats on every
   column it is compared on (faster, more tokens per joule, fewer watts,
   quieter or equal). Rows nobody beats get no tag; that set is the real
   choice.

## Motivation

Running the unchanged engine (pre-WIP commit `5a22ed8`, because
`15ddf9c5` is missing `twinkit/fancontrol.py`) on the meeting-room
scenario extended with a third leg on the CPU gives:

| Leg | tok/s | tok/J engine | tok/J system | System W | dB(A) |
|---|---|---|---|---|---|
| GPU (to 400 s) | 39.2 | 0.39 | 0.30 | 132 | 28.9 |
| NPU (to 800 s) | 30.0 | 0.75 | 0.38 | 79 | 25.1 |
| CPU (to 1,200 s) | 6.0 | 0.11 | 0.07 | 89 | 25.1 |

Three things in that table take arithmetic to see, and the drawing shows
each one without any:

- The NPU's engine is almost twice as efficient as the GPU's (0.75 against
  0.39), but the system figure is only 27 % better (0.38 against 0.30),
  because the platform takes about half of the NPU's energy per token
  (0.38 of 0.75 is 51 %) and under a quarter of the GPU's (77 % reaches
  the engine). The hatched part of the bar is that gap.
- The CPU row is beaten by the NPU on every column: slower, less
  efficient, more watts (89 against 79) and no quieter. The tag says
  "beaten by NPU".
- GPU and NPU are the real trade: one is faster, the other more efficient
  and quieter. Neither gets a tag.

## Current state

- `PhysicsClient/frontend/src/components/LegTable.tsx`: `inferenceLegs`
  splits the scenario into legs; each row reads the leg's last tick (or
  the cursor's tick while running) and prints six numbers. No drawing.
- `SimState` already carries `tokensPerS`, `tokensPerJoule`,
  `systemTokensPerJoule`, `systemPowerW`, `noiseDba`, `activeEngine`.
- The only guided scenario with more than one inference leg is
  `meeting-room` (GPU then NPU); `LLM_CPU` exists as a workload preset.
- Other visual items on PhysicsClient (DCI-101, DCI-105, DCI-282 on
  `DeviceView`; DCI-091 on `ComparePanel` and `Timeline`) do not touch
  `LegTable`. `future_enhancements/24` (draw the trace's numbers) is a
  repo-wide rule; this item is one concrete case of it and does not need
  its shared component.

## Proposed design

### Pure helper `frontend/src/legGlyphs.ts`

```ts
export interface LegRow { engine: string; tokS: number; tokJEngine: number;
  tokJSystem: number; systemW: number; dba: number }
export function barScales(rows: LegRow[]): { tokS: number; tokJ: number }
//   max over rows of tokS and of tokJEngine (the bar's full length)
export function platformShare(r: LegRow): number
//   1 - tokJSystem / tokJEngine, clamped to [0, 1]
export function beatenBy(rows: LegRow[]): Record<string, string | null>
//   row b beats row a if b.tokS >= a.tokS, b.tokJSystem >= a.tokJSystem,
//   b.systemW <= a.systemW, b.dba <= a.dba + 0.5, and at least one is strict.
//   Returns the first beating engine by tokS, or null.
```

The 0.5 dB(A) tolerance keeps rounding noise from deciding a tag.

### Drawing

- Two new columns after "engine": a 120 px SVG cell each. The tok/s bar is
  solid accent; the tok/J bar is an outline at the engine figure with a
  solid fill to the system figure and a diagonal hatch between.
- The numeric columns stay, in the muted text colour, so nothing is lost.
- A running leg's bars grow with the cursor (they read the same tick the
  numbers do) and use the existing `leg-live` class.
- A "beaten by NPU" chip after the engine name, muted, with a title
  tooltip listing the four comparisons.
- One added line under the table's existing note: "Hatched: energy per
  token spent outside the engine."

### Scenario

Add a guided scenario `three-engines` (GPU, NPU, CPU legs of 400 s each,
the build `PROMAX_NPU`) so the table has a dominated row to show. The
existing `meeting-room` scenario and its golden trace stay as they are.

## Implementation steps

1. Commit `twinkit/fancontrol.py` (missing from `15ddf9c5`) or build on
   `5a22ed8` until it lands; the engine must import before anything else.
2. Write `legGlyphs.ts` with Vitest cases pinned to the table above:
   `platformShare` 0.23 (GPU), 0.49 (NPU), 0.36 (CPU) to two places;
   `beatenBy` gives `{gpu: null, npu: null, cpu: "npu"}`.
3. Add the two SVG cells and the chip to `LegTable.tsx`; keep the
   numbers.
4. Add the `three-engines` scenario with a backend test that its three
   legs reproduce the table within rounding.
5. Check both themes and a 360 px wide viewport.

## Acceptance criteria

- On `three-engines` at the end of the run, the CPU row carries "beaten by
  NPU" and the other two rows carry no tag.
- The NPU's tok/J bar is about half hatched, the GPU's under a quarter.
- Bars use one scale per column across all rows.
- `meeting-room`'s golden trace and the existing backend tests are
  unchanged.

## Effort estimate with reasoning

M (about 3 to 5 hours): one pure helper with tests, two SVG cells and a
chip in an existing component, one new scenario and its test. No engine
change.

## Risks

- "Dominated" is only as good as the columns compared; a reader may care
  about latency to first token, which the trace does not carry. The
  tooltip names the four columns so the claim is bounded.
- The rates and watts are the twin's illustrative estimates (the table's
  note already says so); the drawing must not make them look measured.
- The missing `twinkit/fancontrol.py` blocks running the current branch.

## Status history

- 2026-12-13: Proposed (20:00 ET slot). `LegTable.tsx`,
  `presets.py` and `engine.py` read on `add-ai-factory-twins` `5f368ec`;
  numbers from running the engine at `5a22ed8`.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
