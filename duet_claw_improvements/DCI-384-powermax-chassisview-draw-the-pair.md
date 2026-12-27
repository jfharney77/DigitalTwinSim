# DCI-384 Draw the pair on DellPowerMax's ChassisView: a mirror seam between Node A and Node B with a tick on each side for every lit part (all 13 powered steps light both directors alike, computed from the trace, not typed), the vault path from each cache to its own vault flash on the vault step, the cache-mirroring link across the InfiniBand fabric once data services start, and 48 drive pips on the DME that light at the discovery step

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-17

## Summary

The PowerMax twin's engine says its story plainly: "everything happens
twice, once per director node, before the pair converges", the write
cache is DRAM protected by vault to flash, and the drives hang off the
InfiniBand Dynamic Fabric rather than either node. `ChassisView` lights
regions, spins the fan packs at `fanPercent` and fills each PSU to the
step's share of the run's peak watts. None of the three ideas above has
a mark of its own: the two halves are just regions that happen to light
together, the vault step lights cache and vault with no path between
them, and the DME is one box.

This item adds four layers, each derived from data the page already has:

1. **The mirror seam.** A dashed vertical line between the A and B
   halves of the chassis, with a small tick on each side for every lit
   region whose id ends in `-a` or `-b`. A tick on one side without its
   partner turns amber. In the default trace all 13 powered steps light
   both sides alike (steps 1 to 13; step 0 lights nothing), so the seam
   reads "13 of 13 steps on both nodes"; the counter is computed, so a
   scenario that breaks the symmetry shows it.
2. **The vault path.** On `vault` steps, an arrow from `cache-a` to
   `vault-a` and from `cache-b` to `vault-b`, labelled "vault checked;
   cache restored from here only after a power loss", drawn dashed on a
   clean return (the default trace) and solid in a dirty-return scenario
   if one is added later.
3. **The mirror link.** From `services` on, a thin line from `cache-a`
   through `fabric-a`, along `fabric-bus`, to `fabric-b` and `cache-b`,
   labelled "writes mirrored before the host's acknowledgement"
   (the anatomy's own description of the fabric).
4. **Drive pips.** The DME region drawn with 48 small pips (its label is
   "48× NVMe DME"), unlit until the `drives` step, then lit together,
   with one line from the pips to `fabric-bus` to show that the drives
   sit on the fabric, not on either node's board.

## Motivation

The pair is the product: a PowerMax engine is two directors that must
agree before serving a single I/O. A reader of the current map sees the
same lighting as on a single-controller array. The vault and the fabric
are the two places PowerMax spends its design budget, and the map draws
them as unconnected boxes.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellPowerMax/frontend/src/components/ChassisView.tsx` (378 lines):
  region rects by kind, `Gauge` (`spin` for fans, `fill` for PSUs),
  wake rings in `App.tsx`; no lines between regions.
- `backend/app/anatomy.py`: paired regions built by suffix (`psu-a`,
  `sps-a`, `fans-a`, `vault-a`, `cache-a`, `cpu-a`, `board-a`,
  `fabric-a`, `iomod-a1/a2`, `mgmt-a` and their `-b` partners), plus
  `fabric-bus` and `dme` ("48× NVMe DME").
- `backend/app/engine.py`: 14 steps; every powered step's
  `activeRegions` is symmetric by suffix (checked by running
  `simulate()` on `5f368ec`).
- Related: DCI-193 (SPS battery and the write-pending limit) is
  intelligence on how much cache the battery can save; this item only
  draws where the cache goes.

## Proposed design

- `frontend/src/pairMarks.ts` (pure): `partnerOf(id)` (`-a` ↔ `-b`,
  `-a1` ↔ `-b1`), `pairTicks(active, regions)` returning per-side ticks
  and unmatched ids, `symmetricSteps(trace)`, `vaultArrows(state)`,
  `mirrorPath(regions)` and `drivePips(region, 48)` as coordinates in
  the anatomy's units.
- `ChassisView` gains an optional `overlay` layer (the pattern
  `RackView` in DellPowerSwitchSN6600 already uses) that `App.tsx`
  fills from `pairMarks.ts`; without it the map draws as today.
- The pip count comes from the DME label's number, parsed once and
  checked by a test, so a different DME is data.

## Implementation steps

1. Write `pairMarks.ts` with Vitest cases: 13 symmetric steps in the
   default trace; an altered state with only `cpu-a` lit gives one
   amber tick; vault arrows only on `vault` steps; the mirror path
   passes through exactly `fabric-a`, `fabric-bus`, `fabric-b`; 48 pips
   inside the DME rectangle with no overlap.
2. Add the overlay prop to `ChassisView` and draw the four layers.
3. Label each layer once; check the accessible-map structure and the
   reduced-motion drawing.

## Acceptance criteria

- No new prop, no change: the SVG is byte-identical to today.
- The seam counter is computed from the trace (the test fails if a
  step's symmetry changes).
- The vault arrows never appear outside `vault` steps; the mirror link
  never before `services`.
- The pips light at step 8 and stay lit.

## Effort estimate

M (2 to 6 hours): one pure geometry helper with tests and four SVG
layers in one component; no backend change.

## Risks

- Whether the vault restore reads back only on a dirty return is the
  anatomy's own description; the arrow label quotes it, nothing more.
- 48 pips is the anatomy's label, not a DME's full capacity; the legend
  says "drives in this configuration".

## Status history

- 2026-12-17: Proposed (catalog run, 00:00 ET slot, started from the
  channel). Steps, regions and symmetry read by running the engine on
  `5f368ec`.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
