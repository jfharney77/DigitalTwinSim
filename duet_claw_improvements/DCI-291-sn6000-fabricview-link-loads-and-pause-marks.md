# DCI-291 Draw every uplink's load on DellPowerSwitchSN6000's FabricView: each leaf-spine line as thick as its load, the pair into leaf 2 drawn as one 142 % demand split 98 / 44 then 71 / 71, and PFC pause marks on the innocent uplinks into spine 1

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

DellPowerSwitchSN6000's `FabricView` draws the leaf/spine mesh as eight
identical hairlines (`stroke="#2b3950"`, `strokeWidth={0.25}`) and then
paints one of them amber when the trace names a `hot_link`. The twin's main
lesson, "adaptive routing spreads the flows: 98 % at 24 Tb/s becomes 71 % at
31 Tb/s", is therefore told in numbers in the counters panel and in prose,
but the map cannot show it: on the reroute step every line goes back to the
same hairline, and the reader never sees the work move from spine 1 to
spine 2.

This item gives every drawn uplink a load and draws it:

1. **Line weight and colour by load.** Each of the eight leaf-spine lines is
   drawn as thick as its load (0 to 100 %) on the shared palette's load
   ramp, so the collective, the pile-up and the spread are three different
   pictures.
2. **The leaf-2 pair as one demand.** The two lines into leaf 2 get a small
   split bar beside leaf 2: one bar, 142 % of a link long, split 98 / 44 on
   the congestion step and 71 / 71 on the reroute step. Its length does not
   change, which is the sentence "the work did not shrink, it spread"
   drawn.
3. **Where the pauses land.** On the congestion step, PFC pauses
   (`pfc_pauses_per_sec = 40`) are drawn as short double bars on the
   uplinks that feed spine 1 from leaves 1, 3 and 4, not on the hot link
   itself: a pause stops the sender's traffic class on the link behind the
   congestion, which is exactly the "innocent flows" cost the narration
   describes and the counters cannot place.

## Motivation

- The trace already says where everything is; only the drawing is
  missing. The narration of step 6 says "spine 1's link to leaf 2 hits
  98 % ... while the path through spine 2 has room"; step 7 says "the hot
  link relaxes from 98 % to 71 % ... total throughput rises from 24 to
  31 Tb/s". The map shows neither "room" nor "relaxes".
- `ecn_marked_percent` and `pfc_pauses_per_sec` are only counter rows
  (`FabricCounters.tsx`, `ecnRowLabel`, `pfcRowLabel`). Head-of-line
  blocking is a spatial idea: the cost lands one hop upstream of the
  congestion. A counter cannot show "upstream".
- DellPowerSwitchSN6000 has no catalog item naming it. The fabric items so
  far (DCI-106, DCI-109, DCI-139) target PhysicsFabric's `FabricView`, a
  different component in a different twin; this item does not touch
  PhysicsFabric.

## Current state (add-ai-factory-twins, head `5f368ec`)

- `DellPowerSwitchSN6000/frontend/src/components/FabricView.tsx` (323
  lines): the mesh is `leaves.map(l => spines.map(s => <line .../>))` with
  one stroke for all; `hot` draws the saturated link in amber; `sick` draws
  the gray link in `--core-hot` once `sickLinkLocated` (DCI-033's rule:
  never earlier).
- `DellPowerSwitchSN6000/backend/app/engine.py`: four leaves (`l1` to
  `l4`), two spines (`s1`, `s2`), `HOT_LINK = "leaf-l2:spine-s1"`. Running
  `simulate()` today gives:

| Step | Phase | Fabric Tb/s | Peak link % | Hot link | ECN % | PFC pauses/s |
|---|---|---|---|---|---|---|
| 5 | collective | 18 | 62 | none | 0 | 0 |
| 6 | congestion | 24 | 98 | leaf-l2:spine-s1 | 12 | 40 |
| 7 | reroute | 31 | 71 | none | 1 | 0 |
| 8 | steady | 29 | 68 | none | 0 | 0 |

- `FabricState` (`backend/app/models.py`) carries `peak_link_percent` and
  `hot_link` but no per-link load, so the renderer has nothing to draw the
  other seven lines from.
- The gray-link trace (`scenarios.py`) cannot be run on the branch today,
  because `twinkit/linkphy.py` is imported but missing from `15ddf9c5`
  (DCI-109 and DCI-234 track that). This item's backend change is in
  `engine.py` only; the gray trace keeps its fields and gains the new one
  only when DCI-109's missing file lands.

## Proposed design

### Data (backend, additive)

`FabricState` gains

```python
# Load on each drawn leaf-spine link, percent, keyed "<leaf id>:<spine id>"
# like hot_link; the busier direction. Empty before traffic starts.
link_load_percent: dict[str, int] = Field(default_factory=dict)
# Drawn links whose senders are being paused (PFC) this step.
paused_links: list[str] = Field(default_factory=list)
```

The values are chosen (illustrative, like the trace's other numbers) under
four rules that the tests hold:

1. `max(link_load_percent.values()) == peak_link_percent` on every traffic
   step, and the hot link carries it on step 6.
2. **Closure:** each drawn line is a bundle of eight 800 Gb/s ports, 6.4
   Tb/s (an estimate; the anatomy states 800 Gb/s ports but not how many a
   leaf bonds to a spine). Then `sum(load) × 6.4 Tb/s / 100` equals
   `fabric_tbps` within 0.5 Tb/s.
3. **The demand into leaf 2 is conserved across the reroute:** the two
   leaf-2 lines sum to 142 on steps 6 and 7.
4. **Pauses land upstream:** `paused_links` on step 6 is the three
   `leaf-lN:spine-s1` lines for N ≠ 2, and is empty on every other step.

Worked values that satisfy all four (sums: 281, 375, 484, 453 % → 18.0,
24.0, 31.0, 29.0 Tb/s):

| Link | Step 5 | Step 6 | Step 7 | Step 8 |
|---|---|---|---|---|
| l1:s1 | 31 | 40 (paused) | 57 | 54 |
| l1:s2 | 30 | 38 | 57 | 53 |
| l2:s1 | 62 | **98** | 71 | 68 |
| l2:s2 | 34 | 44 | 71 | 64 |
| l3:s1 | 31 | 39 (paused) | 57 | 54 |
| l3:s2 | 30 | 38 | 57 | 53 |
| l4:s1 | 32 | 40 (paused) | 57 | 54 |
| l4:s2 | 31 | 38 | 57 | 53 |

The step-6 drop on the other six lines against step 7 is the pause's
price: senders into spine 1 are held, and the trace's own total (24 Tb/s
against 31) already says so. Steps 0 to 4 carry an empty dict and draw as
today.

### Drawing (frontend)

A pure layout helper, `frontend/src/linkLoads.ts`:

```ts
export function strokeFor(loadPct: number): { width: number; tone: number }
// width = 0.25 + 1.35 * load/100 (anatomy units); tone = load/100 on the
// shared load ramp (twin-ui kindActiveFills has the amber end already).
export function demandSplit(loads: Record<string, number>, leaf: string):
  { parts: { spine: string; pct: number }[]; total: number }
export function pauseMarks(paused: string[], anatomy: FabricAnatomy):
  { x: number; y: number; angle: number }[]  // 40 % along each line from the leaf
```

`FabricView` takes a new optional `loads?: { linkLoadPercent; pausedLinks }`
prop. With it absent, the view is byte-for-byte today's. With it:

- each mesh line uses `strokeFor`; the hot and sick rules still win (the
  sick link keeps DCI-033's "not before located" rule, so loads are not
  drawn on a sick link before `sickLinkLocated`);
- beside leaf 2, the split bar from `demandSplit`, 142 % long against a
  faint 200 % frame (two full links), labelled "into rack 2";
- on `pausedLinks`, a pair of short bars across the line, with the shared
  region-pulse timing (DCI-115's reduced-motion rule: static bars for
  readers who ask for less motion).

## Implementation steps

1. Add the two fields and fill them for steps 5 to 8 in `engine.py`; add
   tests for the four rules above, and that the pre-existing fields' golden
   hash is unchanged (`tests/golden.json` gains the new keys only).
2. Write `linkLoads.ts` with Vitest cases: `strokeFor(0)` is today's 0.25;
   `demandSplit` returns 98 / 44 then 71 / 71 with total 142 both times;
   `pauseMarks` returns three marks on step 6, none on step 7.
3. Pass `loads` from `App.tsx` and draw it in `FabricView`.
4. Add one line to the step-6 and step-7 narration at each level that
   points at the split bar ("watch the bar beside rack 2: same length,
   different split").
5. Run `frontend/smoke.json` and the a11y map check; the new marks are
   decorative (`aria-hidden`), and the split bar gets a text equivalent in
   the region description of leaf 2.

## Acceptance criteria

- On step 6 the l2:s1 line is the thickest and amber, l2:s2 is under half
  its width, and three pause marks sit on the l1, l3 and l4 lines into
  spine 1.
- On step 7 all eight lines are within 15 points of each other and the
  split bar reads 71 / 71 at the same total length as step 6's 98 / 44.
- `sum(link_load_percent) × 0.064` equals `fabric_tbps` within 0.5 on
  steps 5 to 8.
- With `loads` absent, `FabricView` renders the same SVG as before
  (snapshot test).

## Effort estimate

**M, about 4 to 5 hours.** The data change is eight small dicts and four
property tests; the helper is three pure functions with tests; the drawing
reuses the existing mesh loop. Most of the time is choosing a stroke ramp
that stays legible at the anatomy's small scale and checking it against the
contrast check (DCI-035).

## Risks

- **Invented precision.** The per-link split is chosen, not measured. The
  rules keep it honest against the trace's own totals, and the narration
  should say "illustrative" as the engine docstring already does.
- **The bundle size is an estimate.** If a later read of Dell's SN6000
  material gives a different leaf-to-spine bonding, only the 6.4 constant
  and the closure test change.
- **Visual noise.** Eight weighted lines plus marks can crowd a small
  map; the helper keeps the minimum at today's hairline and the marks off
  the hot link.

## Status history

- 2026-12-14: Proposed (00:00 ET slot). Checked against both branches:
  no per-link load exists in DellPowerSwitchSN6000; numbers in the
  "Current state" table come from running the unchanged engine on
  `add-ai-factory-twins` at `5f368ec`.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
