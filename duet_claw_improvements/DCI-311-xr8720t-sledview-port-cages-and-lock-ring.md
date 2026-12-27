# DCI-311 Draw the 24 cages and the clock on DellPowerEdgeXR8720t's SledView: every SFP28 cage as its own cell, coloured by its job (18 fronthaul in three sector colours, 2 transport, 4 spare), lit when its link is up, and a lock ring on the timing block that closes in two halves (SyncE, then PTP) before any sector's cages may turn "on air"

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

The XR8720t twin's two lessons are "the whole distributed unit fits in one
sled" and "no sector goes on air before the sled's clock is locked". Both
are told in the narration and in counters (`fronthaulLinksUp` 0 → 18,
`frequencyLocked`, `timingLocked`, `sectorsOnAir` 0 → 3), but `SledView`
draws each of the three port blocks (`ocp-1`, `ports-embedded`, `ocp-2`) as
one lit or unlit rectangle and the timing block as another. A reader cannot
see that 20 of 24 cages are spoken for, that the two transport ports light
first because they carry the time, or that the sectors wait for the clock.

This item draws three layers inside the existing map:

1. **Cages.** Each port region is split into its 8 cages
   (`PORTS_PER_REGION` in `engine.py`). Every cage gets a job from the
   twin's own arithmetic (`site_arithmetic()`: 18 fronthaul, 2 transport,
   24 on the sled) and the step-6 narration ("16 on the OCP cards, 2
   embedded; 2 transport; 4 spare of 24"):

   | Region | Cages 1-8 |
   |---|---|
   | `ocp-1` | fronthaul links 1-8 (sector 1: links 1-6, sector 2: links 7-8) |
   | `ocp-2` | fronthaul links 9-16 (sector 2: links 9-12, sector 3: links 13-16) |
   | `ports-embedded` | fronthaul links 17-18 (sector 3), transport 1-2, spare 1-4 |

   The order inside a region is a drawing choice (the twin has no per-port
   map), said so in the caption. A cage is hollow until its link is up,
   then filled in its job's colour.
2. **The lock ring.** A small ring on the `timing` region, open on steps 0
   to 3, half closed at step 4 (`frequencyLocked`, SyncE), fully closed
   from step 5 (`timingLocked`, PTP phase lock). Thin ties run from the
   ring to the two transport cages from step 4 (the narration: "the lock
   begins there with SyncE"), and from step 6 to the 18 fronthaul cages
   (the DU distributes time to the radios over fronthaul).
3. **Sector badges.** Three small badges, one per sector, beside the cage
   column. Each turns "on air" only at step 8 (`sectorsOnAir` = 3), and the
   badge's outline is drawn from the ring's state, so a trace that put a
   sector on air with an open ring would draw a red badge (the drawing of
   `unsyncedSectors` > 0, which DCI-144's holdover scenarios can produce).

## Motivation

- "Twenty ports needed, twenty-four on the sled" is the arithmetic behind
  the hero counter `serversPerSite = 1`. Cells make it countable at a
  glance: four spare cages stay hollow on every step.
- The timing order (transport first, then PTP, then radios, then air) is
  the twin's second lesson and is invisible today: steps 4 and 5 light the
  same two regions (`EMBEDDED`, `timing`) and look identical on the map.
  The half-closed and closed ring tells them apart.
- DCI-144 (holdover, In progress) adds runs where the clock is lost. The
  ring opening and the badges turning red is the drawing those runs need;
  without it the holdover lesson is again text only.
- No catalog item draws on this twin's map: DCI-144 is the holdover model
  and DCI-239 is bits per fronthaul link (both backend).

## Current state

On `add-ai-factory-twins` (head `5f368ec`):

- `DellPowerEdgeXR8720t/backend/app/engine.py`: `PORTS_PER_REGION =
  {EMBEDDED: 8, "ocp-1": 8, "ocp-2": 8}`, `SITE` (3 sectors, 6 radios each,
  2 transport ports), `fronthaul_ports_needed`, `unsynced_sectors`,
  `simulate()` with nine steps (`off → power → boot → boot → timing →
  timing → fronthaul → layer1 → onair`); `frequency_locked` turns true at
  step 4, `timing_locked` at step 5, `fronthaul_links_up` is 0 until step 6
  and 18 after, `sectors_on_air` is 3 at step 8.
- `backend/app/anatomy.py`: regions `timing` (x 0, y 0, 12 × 6),
  `ocp-1` (y 7, 12 × 10), `ports-embedded` (y 18, 12 × 10), `ocp-2`
  (y 29, 12 × 10), on a 100 × 46 map.
- `frontend/src/components/SledView.tsx` (232 lines): data-driven region
  renderer with the "ONE PACKAGE" outline, `active` set from the trace,
  tour camera and layer peel; it receives no state beyond `active`.
- `frontend/src/App.tsx` passes `anatomy`, `active`, `selected` and the
  tour's `camera` and `regionLook` to `SledView`.

## Proposed design

Backend (additive; every existing golden key unchanged):

- `CellSiteResponse` gains `cageJobs: dict[str, list[str]]`, built from
  `PORTS_PER_REGION`, `SITE` and the order above, each entry one of
  `"fh-1" | "fh-2" | "fh-3" | "transport" | "spare"`. A test asserts the
  counts: 18 fronthaul (6 per sector), 2 transport, 4 spare, 24 in all,
  and that the fronthaul count equals `fronthaul_ports_needed(SITE)`.
- `CellSiteState` gains `transport_links_up: int` (0 before step 4, 2
  from step 4), so the frontend does not infer it from `frequency_locked`.

Frontend:

- `frontend/src/cageGlyphs.ts` (pure): `cages(region, jobs, state)` returns
  eight `{x, y, w, h, job, lit}` cells laid out as a 2 × 4 grid inside the
  region's box (cage aspect about 1 : 0.6, gaps 0.4 map units);
  `ring(state)` returns `{arc: 0 | 0.5 | 1, ties: "none" | "transport" |
  "all"}`; `badges(state)` returns three `{sector, onAir, unsynced}`.
- `SledView` gains an optional `cells` prop; with it absent the map draws
  exactly as today (the tour still works unchanged). Cage colours come from
  the shared palette's `ports` family plus three sector tints chosen with
  `scripts/gen_palette.py` and checked by DCI-035's contrast check.
- `useAccessibleMap` labels: each region reads "ocp-1: 8 cages, 8
  fronthaul links up" so the counts reach a screen reader.

## Implementation steps

1. Add `cageJobs` and `transport_links_up`; extend `test_engine.py` with the
   count test and `transport_links_up == 2 * frequency_locked`.
2. Write `cageGlyphs.ts` with Vitest cases: step 3 gives 0 lit cages and an
   open ring; step 4 gives 2 lit (both transport, in `ports-embedded`) and
   a half ring with transport ties; step 6 gives 20 lit and a closed ring
   with all ties; at every step the 4 spare cages are unlit; step 8 gives
   three `onAir` badges and no `unsynced` one.
3. Draw cages, ring, ties and badges in `SledView`; pass `cells` from
   `App.tsx` on the bring-up page only.
4. Add a holdover check once DCI-144's scenarios land: a run that keeps
   sectors on air past the time-error budget draws red badges.

## Acceptance criteria

- The map shows 24 cage cells on every step, of which 4 are never lit.
- Steps 4 and 5 are visibly different (half ring against full ring).
- No sector badge reads "on air" while the ring is open, on every step of
  every scenario the twin serves.
- With `cells` absent, `SledView` renders byte-identically to today
  (snapshot test), so the tour is unaffected.
- Backend goldens unchanged except the two new keys; `npm run build` and
  Vitest pass.

## Effort estimate

M (about 4 to 5 hours): two additive fields with tests, one pure layout
helper with five Vitest cases, and SVG work inside 12 × 10 map-unit regions
where label space is tight. Fitting eight legible cages and a ring into a
12-unit-wide column is most of the work.

## Risks

- At the default zoom a cage is about 2.6 × 1.6 map units; colour must
  carry the job, since text will not fit. The legend and tooltips carry the
  words.
- The per-cage order is the twin's choice, not Dell's port map; the caption
  says "cage order illustrative".
- If DCI-239 changes how many ports a radio needs (two ports for a
  16-layer radio), `cageJobs` must be recomputed from the same arithmetic;
  the count test catches a mismatch.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-third batch). Port counts and
  step fields read from the twin's `engine.py` and `anatomy.py` on
  `5f368ec`.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
