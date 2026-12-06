# DCI-013 Spinning fans, loaded PSUs and wake rings on the PowerMax chassis view

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-04

## Summary

Make the PowerMax chassis view show what the power-on trace already knows.
Fan packs draw a fan glyph that spins at the trace's fan speed, the two PSUs
fill to the run's load, and each region that wakes on a step gets a brief ring
so the eye follows the bring-up order across both directors and the drive
shelf.

## Motivation

The PowerMax power-on is a 14-step bring-up from "AC connected at the PDUs" to
"Serving I/O". Its most physical moments are numeric only: at "Fan packs spin
up" `fan_percent` jumps to 100, then falls step by step to 35 as the array
settles, while `power_watts` climbs from 150 W to 1,950 W. Today those two
numbers sit in `PowerOnCounters.tsx` as text, while `ChassisView.tsx` only
switches a region between two fills (`KIND_STYLE` and `KIND_ACTIVE_FILL`). A
region that has been on for ten steps looks the same as one that just woke, so
the order of bring-up, the twin's whole story, is hard to see.

## Current state

- `DellPowerMax/backend/app/engine.py`: `PowerOnState` per step with
  `active_regions`, `power_watts`, `fan_percent`, `phase` (`off`, `power`,
  `vault`, `boot`, ...).
- `DellPowerMax/backend/app/anatomy.py`: per-director regions `fans-a/b`
  (kind `cooling`), `psu-a/b` (`power`), `sps-a/b` (`battery`), `vault-a/b`,
  `cache-a/b`, `cpu-a/b`, plus `dme` and `fabric-bus`.
- `DellPowerMax/frontend/src/components/ChassisView.tsx` (193 lines): draws
  regions from data, takes `active?: Set<string>`, plus tour-mode `camera` and
  `regionLook`.
- `DellPowerMax/frontend/src/App.tsx` (line ~333): passes
  `new Set(state?.activeRegions ?? [])`.
- `DellPowerMax/frontend/src/components/PowerOnCounters.tsx`: prints
  `powerWatts` and `fanPercent`.
- Not covered elsewhere: `future_enhancements/24` adds sparklines under the
  map, and `future_enhancements/11` moves particles along paths; neither puts a
  live quantity on the region itself. `TWIN_IMPROVEMENTS.md`'s PowerMax items
  (credited images, vault drill, SRDF/Metro, MMCS overlay) do not either.

## Proposed design

- **New optional prop** on `ChassisView`: `gauges?: Record<string, Gauge>`,
  where `Gauge = { kind: "spin"; percent: number } | { kind: "fill"; fraction:
  number; label: string }`, plus `woke?: Set<string>`. Without them the view
  renders exactly as now.
- **App computes them from the trace**, no backend change:
  - `fans-a`, `fans-b`: `spin` at `fanPercent` when active.
  - `psu-a`, `psu-b`: `fill` at `powerWatts / max(powerWatts over the trace)`,
    labeled "share of this run's peak", because the trace carries no PSU
    rating and the view must not invent one.
  - `woke`: regions in this step's `activeRegions` that were not in the
    previous step's.
- **Fan glyph:** a three-blade SVG path centered in the region, rotated by a
  CSS animation whose duration is `0.6 s / (percent / 100)`, paused at 0. Under
  `prefers-reduced-motion`, no rotation; the blades are drawn at an angle
  proportional to percent and a small percentage label appears instead.
- **PSU fill:** a bar rising from the region's bottom edge in the `power` kind's
  active fill, with the label on hover.
- **Wake ring:** a 0.4-unit outline in `var(--accent)` that fades over the
  step's dwell, drawn above the region.
- **Accessibility:** each gauge adds its value to the region's accessible name
  ("Fans A, 100 percent").

## Implementation steps

1. Add the prop types and drawing to `ChassisView.tsx`; keep the no-prop path
   unchanged.
2. Compute `gauges` and `woke` in `App.tsx` from `trace[cursor]` and
   `trace[cursor-1]`.
3. CSS keyframes and the reduced-motion rule in `styles.css`, inside the Dell
   skin's scope.
4. Browser check at the "Fan packs spin up", "Validate the vault" and
   "Serving I/O" steps; light and reduced-motion modes.
5. If it reads well, file a follow-up to lift `Gauge` into
   `packages/twin-ui/` so other chassis twins (R760, T560, XE9680) can use it.

## Acceptance criteria

- At "Fan packs spin up" both fan glyphs spin at full speed; at the next steps
  they visibly slow.
- PSU fill rises monotonically with `powerWatts` and never exceeds the region.
- Exactly the regions that changed from inactive to active carry a wake ring.
- With `gauges` and `woke` omitted, the SVG output is identical to today's.
- Reduced-motion mode shows no animation.
- `npm run build` passes for the twin.

## Effort estimate

M (2 to 6 hours). Frontend only, one component and its parent, data already in
the trace. Most time goes to making the glyph read well at the small region
sizes and to the browser check.

## Risks

- `DellPowerMax/frontend/src/` is in the in-flight Visual set's no-touch zone
  (CLAUDE.md on `add-ai-factory-twins`); build this after that work lands, and
  check spec 22 (one palette and legend for region kinds) has not replaced
  `KIND_STYLE` first.
- Spinning glyphs can distract during narration; keep the animation subtle and
  stop it when a tour step is paused.

## Status history

- 2026-12-04: Proposed.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted. It edited `DellPowerMax/frontend/src/components/ChassisView.tsx` (shared palette, accessible map); build on that version.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellPowerMax/frontend/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built.
