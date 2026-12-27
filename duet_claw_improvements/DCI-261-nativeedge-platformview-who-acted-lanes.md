# DCI-261 Draw who acted under DellNativeEdge's PlatformView: three lanes (person at the site, the device, the Orchestrator) on the trace's own clock, where the person's lane holds one 120 s chip and then stays empty for 660 s, the device proves itself for 180 s, and the Orchestrator does the remaining 420 s; the replacement scenario adds a second person chip three days later

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

DellNativeEdge's one idea is "nobody touches the device": the only
on-site act is power and a network cable. The trace says so in counters
(`operatorActions` reaches 1 at `power` and stays there) and in prose,
and `PlatformView` lights the regions each step touches. Nothing on the
screen shows *who* did each step or for how long, so the claim that the
site is hands-off has to be read rather than seen.

This item adds a **who-acted strip** under `PlatformView`: three
horizontal lanes on the trace's own `elapsedSeconds` clock, one chip per
step in the lane of whoever does that step. From the happy-path trace
(`DellNativeEdge/backend/app/engine.py` at `add-ai-factory-twins`
`5f368ec`):

| Step | Phase | Ends at (s) | Span (s) | Lane | Regions lit |
|---|---|---|---|---|---|
| 0 | crated | 0 | 0 | none | none |
| 1 | power | 120 | 120 | person at the site | endpoints, network |
| 2 | attest | 300 | 180 | device | endpoints, identity, network |
| 3 | onboard | 360 | 60 | Orchestrator | + orchestrator |
| 4 | provision | 600 | 240 | Orchestrator | endpoints, orchestrator, network |
| 5 | blueprint | 660 | 60 | Orchestrator | + blueprint |
| 6 | workload | 720 | 60 | Orchestrator | + catalog |
| 7 | managed | 780 | 60 | steady state (thin line in the Orchestrator lane) | policy, observability |

Totals the strip makes visible: person 120 s, device 180 s, Orchestrator
420 s (300 to 720 s), then managed. The person's lane is empty for the
last 660 s of a 780 s bring-up, and the first chip anyone sees after the
crate is the only one in that lane.

In the attestation-fails scenario (`scenarios.py`), the `replace` step
lands at `_REPLACEMENT_ARRIVES_S` = 3 days and `recovered` 780 s after it.
The strip draws a broken axis at 780 s and a **second person chip** for the
swap, which the trace counts as `recoveryActions` (the replace step's
own prose says `operatorActions` stays at 1 because it counts only the
first plug-in visit). So the picture says what the counters say: one
planned visit, one more when hardware fails.

## Motivation

- The twin's thesis is about labour, and labour is the one quantity the
  diagram does not draw. A reader who skips the prose sees regions light
  up and could assume a technician drove each one.
- The provision step is the longest single span (240 s) and it is the
  Orchestrator's, not anyone on site; the lanes make "pulled, not pushed"
  a length rather than a sentence.
- It reuses a pattern the catalog already asks for elsewhere (DCI-256's
  time strip under R770's NodeView) but adds the actor dimension, which
  only this twin's story needs.

## Current state

- `DellNativeEdge/frontend/src/components/PlatformView.tsx` (228 lines):
  data-driven region renderer, imports `MapFrame`, `kindActiveFills`,
  `kindStyles`, `useAccessibleMap`, `usePanZoom` from `@twinsim/twin-ui`
  (all exported by `packages/twin-ui`, so this twin's frontend does not
  depend on the files missing from `15ddf9c5`).
- `DellNativeEdge/frontend/src/components/OnboardCounters.tsx`:
  `PHASE_LABEL` for all eleven phases and the shared `elapsed()` clock
  format ("t+2 min", "t+3.0 days").
- `DellNativeEdge/frontend/src/App.tsx` renders `PlatformView` twice (the
  main view near line 404 and a second near line 484) and the header line
  `state.label · elapsed(state.elapsedSeconds)`.
- `DellNativeEdge/backend/app/models.py`: `OnboardState` carries `phase`,
  `active_regions`, `operator_actions` (0 to 1), `trust_established`,
  `elapsed_seconds`; `ScenarioState` adds per-device fields and the
  recovery counter.
- No per-step actor field exists, and none is needed: the lane is a pure
  function of `phase`.

## Proposed design

1. `frontend/src/actorLanes.ts` (pure, tested):
   - `ACTOR: Record<OnboardPhase, "site" | "device" | "orchestrator" | null>`
     with `power` and `replace` to `site`; `attest` and `quarantine` to
     `device`; `onboard`, `provision`, `blueprint`, `workload`,
     `recovered` to `orchestrator`; `crated` and `managed` to `null`
     (managed draws as a thin steady line, not a chip).
   - `laneChips(trace)` returns `{lane, start, end, step, phase}[]` where
     each chip spans the previous state's `elapsedSeconds` to its own.
   - `axis(trace)` returns segments; any gap over 1 hour becomes a break
     marker with the jump written in `elapsed()` form ("+3.0 days").
   - `laneTotals(chips)` sums seconds per lane for the legend.
2. `frontend/src/components/ActorStrip.tsx`: SVG, three labelled lanes,
   chips coloured by the same `kindStyles` family as the region the step
   lights most (network for site, identity for device, orchestrator for
   Orchestrator), the current step outlined, and a legend line with the
   totals ("person 2 min · device 3 min · Orchestrator 7 min"). Chips
   are buttons that seek the playback to that step.
3. Mount it under the main `PlatformView` only; the second instance (the
   compare or scenario view) gets it once the scenario trace is passed.
4. Accessibility: the strip is a list for screen readers ("Step 2,
   device, 120 to 300 seconds"); no motion beyond the cursor.

The trace and golden are unchanged; this is a view over existing fields.

## Implementation steps

1. Write `actorLanes.ts` with Vitest cases: the happy path gives totals
   site 120, device 180, Orchestrator 420; chips tile 0 to 720 s with no
   overlap; every phase in `OnboardPhase` has an entry (a type check);
   the attestation-fails trace yields exactly two site chips and one
   axis break.
2. Draw `ActorStrip.tsx` and mount it in `App.tsx` under the main view.
3. Add a smoke check that the strip renders for both the happy path and
   the failure scenario.
4. Note in `DellNativeEdge/README.md` that the lanes are derived from
   phase, not stored.

## Acceptance criteria

- On the happy path the person lane holds one chip (0 to 120 s) and is
  empty from 120 to 780 s.
- Lane totals read 120 / 180 / 420 s and match the table above.
- The failure scenario shows a break at 780 s and a second person chip
  at the replacement, matching `recoveryActions` going to 1.
- `npm run build` and the Vitest cases pass; the backend golden is
  byte-identical.

## Effort estimate with reasoning

M (about 3 to 4 hours): one pure module with five tests, one SVG
component, wiring in `App.tsx`. The only design choice is the broken
axis, which is a few lines.

## Risks

- The 120 s person span is the trace's illustrative figure; the legend
  says "illustrative" as the counters already do.
- Mapping `recovered` to the Orchestrator lane hides the replacement's
  own attestation; if John prefers, split it into a device chip then an
  Orchestrator chip using the scenario's per-device trust fields.
- Two `PlatformView` instances in `App.tsx` may need different props;
  start with the main one.

## Status history

- 2026-12-13: Proposed (00:00 ET slot). Phases, times, regions and the
  replacement delay read from `DellNativeEdge` at `add-ai-factory-twins`
  (`5f368ec`).
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
