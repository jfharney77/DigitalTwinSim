# DCI-126 Draw the blast radius on NvidiaQuantumXPhotonics' LightpathView: 144 port ticks on the faceplate, the 8 a laser module darkens, the 6 an engine takes, and the pluggable's 2 beside them

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

The twin's honest cost is blast radius: a failed external laser source
(ELS) darkens 8 ports, a failed optical sub-assembly (OSA) 6, where a failed
pluggable module darkens 2. The trace carries all of it (`portsDown`,
`cfPortsDown`, `failedEls`, `slotEmptyMinutes`, `portMinutesLost`), but
`LightpathView` draws the faceplate as one box labelled "144 × MPO" and the
laser bank as one box labelled "18 × ELS". On the `laserswap` and
`enginefault` steps the reader sees the regions light up and has to read
the counters to learn how many ports went dark.

This item draws the counts as marks:

1. **144 port ticks** inside the `mpo` region, in 18 groups of 8 (one
   group per ELS), each tick lit, dark or crossed.
2. **18 ELS slots** inside `els-bank`, one cell each. On `laserswap` the
   failed slot is drawn empty with a ring that drains over the manual's
   30-minute empty-slot limit (`slotEmptyMinutes / 30`), and a laser-fibre
   tie line runs from the slot to its group of 8 ticks.
3. **The engine's six.** On `enginefault` the failed OSA is hatched, and
   six ticks (its 24 lanes over 4 lanes per port) are crossed, not dimmed,
   because no faceplate repair brings them back.
4. **The pluggable's two.** A thin dashed bracket in the `ghost-cages`
   column spans `cfPortsDown` ticks (2), so the comparison is 8 against 2
   and 6 against 2 at a glance.
5. **A loss tick on `serdes`.** On the step that compares the electrical
   runs, a short bar on the copper stub reads "4 dB" and a ten-times-longer
   dashed bar on `ghost-trace` reads "22 dB", drawn on the same dB scale.

## Motivation

- The README calls blast radius "arithmetic on the counts" (8 ports per
  ELS, 6 per sub-assembly, 2 per pluggable module); the map should show the
  arithmetic, not only state it in counters.
- The two fault steps are the twin's longest (`cycleCost` 4 and the
  `enginefault` dwell); a reader sits on them the longest and sees the
  least change.
- Crossing (not dimming) the engine's six ports is the visual form of the
  twin's own sentence that this is the one repair that is not a faceplate
  job.
- It pairs with DCI-130, which tests the "10x resiliency" claim with the
  same counts.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `NvidiaQuantumXPhotonics/frontend/src/components/LightpathView.tsx`
  (283 lines): draws regions from `anatomy.py`, copper stubs from the ASIC
  to each OSA, data fibre, dashed laser fibre, the dashed `ghost-trace` and
  `ghost-cages` regions, and two captions. Nothing inside `mpo` or
  `els-bank` is drawn; neither knows which port or slot is down.
- `NvidiaQuantumXPhotonics/backend/app/anatomy.py`: `mpo` at x 78, y 13,
  10 × 12; `els-bank` at x 78, y 42, 10 × 14; `ghost-cages` at x 78, y 28,
  10 × 10; six `osa-{i}` regions (7 × 6) around the ASIC; `other-packages`
  stands for the other three packages' 18 OSAs.
- `NvidiaQuantumXPhotonics/backend/app/engine.py`: `PORTS = 144`,
  `ELS_MODULES = 18`, `LASERS_PER_ELS = 8`, `OSAS_PER_PACKAGE = 6`,
  `ENGINES_PER_OSA = 3`, `LANES_PER_ENGINE = 8`, `PORTS_PER_MODULE = 2`;
  `ports_per_els()` = 8, `ports_per_osa()` = 6, `ports_lost(path, unit)`;
  `LightState` carries `ports_down`, `cf_ports_down`, `failed_els`,
  `slot_empty_minutes` (0 to 30) and `port_minutes_lost`;
  `electrical_loss_db` 4 and `cf_electrical_loss_db` 22 on driven steps.
- `future_enhancements/52` adopted `TraceViz` and `TraceHeroCounters` for
  this twin; neither draws on the map. `future_enhancements/51` lists this
  twin's `laser-source-fails` scenario, which this item draws but does not
  change.

## Proposed design

1. **Engine fields (pure, additive).** Add `failed_osa: str | None` (the
   region id, `osa-3` on `enginefault`) and `dark_ports: list[int]` and
   `crossed_ports: list[int]` (port indices 0 to 143) to `LightState`,
   computed from one helper, `ports_of(unit, index)`:
   - ELS k lights ports 8k to 8k + 7. NVIDIA's manual maps each laser
     one-to-one to an MPO but the twin has no published slot-to-connector
     table, so contiguous blocks are the twin's reading and the tooltip says
     so;
   - OSA j (0 to 23) carries ports 6j to 6j + 5, from 3 engines × 8 lanes /
     4 lanes per port; the same reading.
   Invariants: `len(dark_ports) + len(crossed_ports) == ports_down` on every
   step; no index appears in both; `crossed_ports` is non-empty only on
   `enginefault`.
2. **`frontend/src/portTicks.ts`** (pure): `tickLayout(region)` places 144
   ticks as 18 groups of 4 × 2 in a 3 × 6 grid of groups inside the `mpo`
   box; `slotLayout(region)` places 18 slots 3 × 6 inside `els-bank`;
   `bracket(cfPortsDown, region)` returns the dashed span in `ghost-cages`;
   `lossBars(db, cfDb, stub, ghost)` returns two lengths on one scale.
3. **`LightpathView`** draws, above the regions and below `overlay`:
   ticks (`lit` accent, `dark` muted, `crossed` with an × in the danger
   colour), the slot grid with the draining ring, the tie line, the
   hatched OSA, the bracket and the loss bars. Every new mark is an
   `aria-hidden` decoration; the region's accessible description gets one
   sentence ("8 of 144 ports dark, swap within 30 minutes").
4. **Legend chip:** "8 dark (laser) · 6 crossed (engine) · 2 (pluggable)".

## Implementation steps

1. Add the three fields and `ports_of()` to the engine with the three
   invariants in `test_engine.py`; regenerate `golden.json` with a note
   that only the new fields changed.
2. Write `portTicks.ts` with Vitest cases: 144 ticks all inside `mpo`, no
   two overlapping; 18 slots inside `els-bank`; the bracket spans exactly
   `cfPortsDown` ticks; the 22 dB bar is 5.5 times the 4 dB bar.
3. Draw the marks in `LightpathView` and the legend chip; check
   `e2e/svg_contrast.json` (DCI-035) for the tick colours on `#0d1420`.
4. Re-run `e2e/run_check.sh` and the compare view, which passes `overlay`
   and `captions` and must still draw its outlines on top.

## Acceptance criteria

- On `laserswap`, exactly 8 ticks are dark, one slot is empty, and its ring
  is full at 0 empty minutes and gone at 30.
- On `enginefault`, exactly 6 ticks are crossed and one OSA is hatched; no
  ELS slot is empty.
- On every step the number of non-lit ticks equals `portsDown`, and the
  bracket spans `cfPortsDown`.
- The `serdes` step shows both loss bars with the right ratio; no other step
  shows them.
- Backend tests, golden digest and Vitest pass; the map still draws exactly
  as before when the new fields are empty.

## Effort estimate

M (about 4 to 5 hours): three engine fields with tests (1 h), the layout
helper with tests (1.5 h), drawing and the legend (1.5 h), checks (0.5 h).
Nothing needs new research.

## Risks

- The port mapping is the twin's reading, not NVIDIA's table; drawn as
  contiguous blocks it could be read as fact. The tooltip and the README's
  "illustrative" list must both carry it.
- 144 ticks in a 10 × 12 box are small (about 0.6 units); at default zoom
  they read as texture. The group spacing is what makes 8 against 2
  legible, so test it at the smallest supported width.
- The compare view draws outlines through `overlay`; new marks must not
  cover them.

## Status history

- 2026-12-08: Proposed (12:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend portTicks.ts. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
