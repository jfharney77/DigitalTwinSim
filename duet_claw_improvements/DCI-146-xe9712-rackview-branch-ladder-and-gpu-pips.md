# DCI-146 Draw the gate on DellPowerEdgeXE9712's RackView: an 18-rung branch ladder on the manifold, four GPU pips in every drawn tray lit only behind a verified branch, and a domain seal across the NVLink switch trays that reads 72 or 0, never 68

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

`RackView` (`DellPowerEdgeXE9712/frontend/src/components/RackView.tsx`)
draws the rack's regions and lights or reds them per step, and nothing
else. The twin's two lessons, **liquid before silicon** and **the atomic
fuse**, live in four numbers the trace already carries on every step
(`branchesVerified`, `gpusPowered`, `gpusInDomain`, `failedRegions`) but
the map never draws. A reader sees the counters climb in the line charts
and has to imagine where in the rack it happens.

This item adds three layers to the map, all from the existing trace:

1. **Branch ladder.** The `manifold` region (x 96, w 4, h 82: the thin
   vertical strip down the rack's right edge) gets 18 rungs, one per tray
   coolant branch. The four rungs level with the drawn trays t1 to t4 sit
   beside them; the other 14 are a compact ladder below, labelled
   "14 trays not drawn". A rung is hollow (not yet verified), filled
   (verified) or red with a cross (faulted).
2. **GPU pips.** Each drawn `gpu-tN` region gets four pips, one per
   Blackwell GPU. A pip is lit only when its tray is powered, and a short
   stub joins each lit tray to its rung, so "this tray is powered because
   this branch is verified" is visible as a line.
3. **Domain seal.** A bracket spanning `nvswitch-a` and `nvswitch-b`
   with one label: "72 GPUs, one domain" when `gpusInDomain` is 72, and an
   open bracket reading "0 in the domain" otherwise. On the leak steps the
   seal is open while 68 pips stay lit, which is the twin's own
   "68 powered, 0 in the domain" fact drawn as space.

## Motivation

The trace already enforces `gpusPowered <= 4 × branchesVerified` and
"the domain is 0 or 72, never 68"
(`backend/tests/test_scenarios.py`). Those are the twin's best facts and
today they appear only as test names and line charts. The map is where a
learner looks, and it says nothing about which tray's branch is faulted
or why 68 lit GPUs are not a 68-GPU machine.

`future_enhancements/assets/visual_adoption.json` marks this twin's
charts "adopted" (rack power, GPU temperature, branches verified, GPUs
powered, GPUs in domain) and its flow visual "na". Charts show how many;
they cannot show which tray or tie a GPU to its coolant branch. This
item is about place, not count, and it changes no chart.

`TWIN_IMPROVEMENTS.md` lists for this twin a 2 × 36 partition scenario,
a power-jump annotation on a watts graph and an IR7000 cross-link. None
of them draws on the map.

## Current state

- `RackView.tsx` props: `anatomy`, `active`, `failed`, `selected`,
  `onSelect`, `onHover`, `camera`, `regionLook`. No `PowerOnState`.
- Engine run (`simulate("nominal")`, 8 steps): branches 0, 0, 18, 18,
  18, 18, 18, 18; GPUs powered 0, 0, 0, 0, 72, 72, 72, 72; domain 0 until
  step 6 (`fused`), then 72.
- `simulate("coolant-fault")`, 15 steps: step 2 `coolant` 0 branches,
  step 3 `flowfault` 17 with `failedRegions` gpu-t3, cpu-t3; step 6
  `reverify` 18; step 10 `fused` 72 in domain; step 12 `leak` 17
  branches, 68 powered, 0 in domain, failed gpu-t3, cpu-t3, nic-t3;
  steps 13 and 14 the same counts.
- `engine.FAULT_TRAY = "t3"`, `engine.TRAYS = ["t1", "t2", "t3", "t4"]`,
  `engine.COOLING = ["cdu", "manifold"]`.
- The anatomy draws four of 18 compute trays and two of nine switch
  trays (`anatomy.py` says so in its description).

## Proposed design

A pure layout helper `DellPowerEdgeXE9712/frontend/src/rackGlyphs.ts`:

```ts
type Rung = { branch: number; drawnTray: string | null;
              state: "unverified" | "verified" | "faulted"; x: number; y: number };
type Pip  = { tray: string; slot: 0 | 1 | 2 | 3; lit: boolean; x: number; y: number };
type Seal = { closed: boolean; label: string; x0: number; x1: number; y: number };

export function branchRungs(s: PowerOnState, a: RackAnatomy): Rung[];
export function gpuPips(s: PowerOnState, a: RackAnatomy): Pip[];
export function domainSeal(s: PowerOnState, a: RackAnatomy): Seal;
```

Rules, all from the state and the anatomy:

- **Rungs.** Branch k (1 to 18). Branches 1 to 4 are the drawn trays
  t1 to t4, positioned at each `gpu-tN` region's vertical centre; 5 to 18
  are spaced evenly in the manifold's lower free span. A rung is
  `faulted` when its drawn tray's regions are in `failedRegions`.
  Otherwise the first `branchesVerified` non-faulted branches are
  `verified` and the rest `unverified`. With 17 verified and t3 faulted,
  every rung but t3's is filled.
- **Pips.** A drawn tray is powered when `gpusPowered > 0` and its
  regions are not failed. `lit` pips per drawn tray are 4 or 0. A check
  in the helper asserts the drawn lit count is at most
  4 × (verified rungs among drawn trays), the trace's own invariant
  restricted to what is drawn.
- **Seal.** `closed = gpusInDomain === 72`; the label is the count in
  words ("72 GPUs, one domain" or "0 in the domain"). The helper throws
  on any other count, so a future trace with a partial domain fails
  loudly instead of drawing a half seal.

`RackView` gains one optional prop, `state?: PowerOnState`. With no
state it draws exactly as today. `App.tsx` passes the current trace
state. Layers sit above the region rects and below labels, colours from
the shared palette (`kindStyles`), the error colour for faulted rungs.
Reduced motion: no animation is added; lit and unlit are fills.

## Implementation steps

1. Write `rackGlyphs.ts` and `rackGlyphs.test.ts` (Vitest) with the
   fixture traces from both scenarios: nominal step 3 (18 hollow-to-filled
   rungs, 0 lit pips, open seal), step 6 (16 lit drawn pips, closed seal),
   coolant-fault step 3 (t3 rung faulted, 17 verified, 0 pips), step 12
   (12 lit drawn pips, t3 dark, open seal).
2. Add the `state` prop to `RackView` and draw rungs, pips, stubs and
   the seal; keep every existing class and handler.
3. Pass the state from `App.tsx`; leave the tour's `regionLook` working
   (layers take the region's opacity).
4. Extend `e2e/svg_contrast.json` (DCI-035) with the seal label and rung
   labels.
5. Run the twin's smoke and build; screenshot steps 3, 6 and 12 of the
   fault scenario for the README.

## Acceptance criteria

- With no `state` prop the map is byte-identical to today's render.
- Every Vitest fixture above passes; the helper throws for a domain
  count other than 0 or 72.
- On coolant-fault step 12 the map shows 12 lit pips in the drawn trays,
  t3's rung red, and an open seal reading 0.
- No backend file changes; every golden digest is unchanged.

## Effort estimate

M (about 4 to 5 hours). One helper with four fixture tests, three SVG
layers in an existing component, and one prop threaded from `App`. No
engine work: every number is already in the trace.

## Risks

- Branch numbering beyond the drawn trays is the twin's drawing, not
  Dell's or NVIDIA's numbering; the ladder's caption says so.
- The 14 undrawn rungs could crowd a small screen; they collapse to one
  bar with a count below 420 px wide.
- If a later scenario adds a partial domain (TWIN_IMPROVEMENTS' 2 × 36
  idea), `domainSeal` must learn two seals; the throw makes that visible.

## Status history

- 2026-12-09: Proposed (04:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing rackGlyphs.ts and its test. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
