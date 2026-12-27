# DCI-171 Draw who holds the wheel on NvidiaDRIVEHyperion's VehicleView: an authority ribbon under the two lanes, the 120 ms hold as 3.0 m of road beside a car, and the standby's 660 s of unused compute as a ghost track

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

The DRIVE Hyperion twin's lesson is "a fault at speed, and no gap", and its
proof is a ledger: on every step
`authorityMsA + authorityMsB + authorityMsHeld + authorityMsNobody ==
elapsedMs`. Today that ledger is read only as numbers in `DriveCounters` and
on TraceViz's timeline. The map itself, `VehicleView`, shows two identical
lanes that light and fail, but not *who is driving* or for how long.

This item draws the ledger on the map, in three layers:

1. **Authority ribbon** under the two lanes: one chapter per trace step,
   equal width (the steps span 120 ms to 600 s, so a linear time axis would
   hide the fault), each filled by whoever held authority during it: A's
   lane colour, B's lane colour, a hatched "held" fill for the command hold,
   and gray for nobody. Each chapter is labelled with its duration. The
   ribbon fills to the cursor, so the baton visibly passes from A to B with
   one hatched chapter between them.
2. **Hold strip**: on the fault chapter, a short road strip in metres with
   a car outline and a 3.0 m bracket (`handoverGapMetres`: 120 ms at
   90 km/h). The double-fault scenario draws the same strip at 5.0 m (200 ms)
   and its stopping distance (78.1 m) with the vehicle's own brake as a
   fifth fill.
3. **Shadow track**: a thin ghost bar along lane B that grows with `shadowMs`
   while B is in standby (660,120 ms at the handover), labelled "computed,
   not used", the design's standing price, and stops growing when B takes
   authority.

## Motivation

The twin's README calls the command hold "the honest non-zero" and the
shadow compute "the standing price of the design". Both are counted but
neither is drawn where the reader looks. A ribbon that reads A, A, hatched,
B, B, B makes "no gap" a picture: the hatched chapter is the only place
nobody issues fresh commands, and it is 120 ms long, about the length of the
bonnet. The shadow track answers the obvious objection ("why pay for a
second computer?") with the same honesty the counters already have.

## Current state

- `NvidiaDRIVEHyperion/frontend/src/components/VehicleView.tsx` (321 lines):
  draws lanes from `lanesOf(anatomy.regions)`, takes `channelStates`,
  `active`, `failed`, tour `camera` and `regionLook`; no ledger or speed
  input; the bottom caption is plain text at `y = H + 2.6`.
- `NvidiaDRIVEHyperion/backend/app/models.py` `DriveState`: `authority_ms_a`,
  `authority_ms_b`, `authority_ms_held`, `authority_ms_nobody`, `elapsed_ms`,
  `duration_ms`, `speed_kph`, `handover_gap_ms`, `handover_gap_metres`,
  `shadow_ms`; `DoubleFaultState` adds `authority_ms_vehicle`.
- Engine run (this run, unchanged engine), per step: holder and duration:
  0 parked (0 ms), 1 selftest nobody 20,000, 2 ready nobody 5,000,
  3 engage A 60,000, 4 cruise A 600,000, 5 fault held 120, 6 handover B
  2,000, 7 mrm B 45,000, 8 stopped B 10,000. End: 660,000 + 57,000 + 120 +
  25,000 = 742,120 ms. `shadowMs` 660,120 from step 5 on.
- `future_enhancements/assets/visual_adoption.json`: viz "adopted" (counters
  and TraceViz timeline), flow "na" ("an authority and time ledger"); no
  map-level ledger is planned.

## Proposed design

New pure module `NvidiaDRIVEHyperion/frontend/src/authorityGlyphs.ts`:

```ts
type Holder = "a" | "b" | "held" | "nobody" | "vehicle";
export interface Chapter { step: number; holder: Holder | null; ms: number; label: string }
export function chapters(trace: DriveState[], cursor: number): Chapter[];
// holder = the one ledger column that grew on this step (null on step 0);
// throws if two columns grew, which the engine's invariant forbids.
export function holdStrip(speedKph: number, holdMs: number): { metres: number; carMetres: number };
// metres = speedKph / 3.6 * holdMs / 1000 (3.0 at 90 km/h and 120 ms)
export function shadowBar(trace: DriveState[], cursor: number): { fraction: number; ms: number };
// fraction of the longest shadow in the trace
```

`VehicleView` gets one optional prop, `ledger?: { trace: DriveState[];
cursor: number }`. With it absent (anatomy, catalog and use-case pages) the
SVG is byte-identical to today. With it, the ribbon goes in a band below the
lanes (the viewBox grows by the band's height only when the prop is set), the
hold strip draws above the fault chapter, and the shadow track hugs lane B's
inner edge. Colours reuse the lanes' own; "held" is the lane colour hatched
at 45°; the hatch pattern is shared with the failed-region dash.

The car length in the hold strip is an illustration (4.8 m, labelled
"illustrative car"), since NVIDIA publishes no vehicle; the 3.0 m is the
engine's own number.

## Implementation steps

1. Write `authorityGlyphs.ts` and `authorityGlyphs.test.ts` (Vitest) on a
   fixture of the happy trace: holders `[null, nobody, nobody, a, a, held,
   b, b, b]`; chapter ms sum to `elapsedMs` at every cursor; `holdStrip(90,
   120).metres === 3`; `holdStrip(90, 200).metres === 5`; shadow fraction 1
   from step 5 on and 0 before step 3; the double-fault fixture yields a
   `vehicle` chapter and 6,390 ms without a safe controller.
2. Add the `ledger` prop to `VehicleView`, pass it from `App.tsx` with the
   current cursor, and draw the three layers.
3. Add the band's labels to `e2e/svg_contrast.json` for this twin (DCI-035's
   contrast check) and run smoke and `--mobile` smoke.

## Acceptance criteria

- At the `fault` step the ribbon shows exactly one hatched chapter between
  A's and B's chapters, labelled 120 ms, with the 3.0 m bracket above it.
- At `stopped` the chapter labels sum to 742,120 ms and the shadow track
  reads 660,120 ms.
- Pages without a trace render byte-identical SVG (snapshot test).
- The double-fault scenario shows the 200 ms / 5.0 m hold and a vehicle-brake
  chapter.

## Effort estimate with reasoning

M (4 to 5 hours). One pure glyph module with small tests, one optional prop
and three SVG layers on a component that already has lanes, hatch patterns
and a caption band. No backend change.

## Risks

- Equal-width chapters could be read as equal time; every chapter carries
  its duration and the band's caption says "one chapter per step, not to
  scale".
- On narrow screens nine chapters get thin; below a width threshold the
  ribbon keeps only the last five chapters and an ellipsis.

## Status history

- 2026-12-10: Proposed (00:00 ET slot). Per-step holders and durations from
  running the unchanged engine; DRIVE Hyperion had no catalog item before.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
