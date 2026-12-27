# DCI-076 Draw who pays for the fans and how hard the PSU pool works on PhysicsMX7000's ChassisView

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

DCI-054 gave PhysicsMX7000 a per-sled fan bill, and the engine already
reports the PSU pool's load and efficiency every tick. None of it is on the
chassis drawing. `ChassisView` paints the eight bays, the nine-fan wall and
the six-PSU pool by temperature only, and the bill and the pool live in one
line of text each in `Instruments`. This item draws them where they belong:
a ribbon from each sled down to the fan wall whose width is that sled's
share of the fan watts, a split marker on each bay showing its standalone
fan need, and on each live PSU a load bar with the efficiency it is running
at. A toggle swaps the ribbons between the two bills the engine already
computes (by need, and by power), so the reader sees the two sleds that make
the fans spin pay for the fans.

## Motivation

The MX7000's lesson is that a modular chassis shares its fans and power,
and shared things need an owner. In the guided `fan-bill` scenario the two
594 W sleds drive the whole wall to 92 % while the six 248 W sleds would be
happy at 20 %. The fair bill gives the two hot sleds 156.65 W each and the
six others 0.41 W each; splitting by power gives 70.14 W and 29.24 W. That
difference is the lesson, and today it is a sentence. Drawn as ribbon
widths it is seen at a glance, and clicking a fan dead or emptying a bay
moves the ribbons at once.

The pool tells a second story the drawing hides: six 3000 W supplies at
18.1 % load run at 89.6 % efficiency, low on their curve. A load bar per PSU
shows why the redundancy policy and PSU count matter for the electricity
bill, not only for survival.

## Current state

All on `add-ai-factory-twins` at `8a5be8a`:

- `PhysicsMX7000/frontend/src/components/ChassisView.tsx` (234 lines):
  regions coloured by `tempColor(regionTemps[id])` on a fixed 20 to 110 °C
  scale; airflow drawn as three dashed vertical lines whose speed class
  follows `fanRpmPct`; bay labels rotated, with the bay temperature at the
  bottom; PSU labels "PSU n·A/B" from the population order 1, 4, 2, 5, 3, 6;
  clicking a fan kills it. Nothing on the map reads `sledFanBillW`,
  `sledFanNeedPct`, `psuLoadPct` or `psuEfficiency`.
- `PhysicsMX7000/frontend/src/components/Instruments.tsx`: the bill as text
  ("largest need …% · sled n pays … W of …") and a need/power toggle
  (`billMode`) over `sledFanBillW` and `sledFanBillByPowerW`; the pool as
  "n alive · load% · η".
- `PhysicsMX7000/backend/app/models.py` `SimState`: `sled_power_w`,
  `sled_temp_c`, `sled_throttling`, `fan_power_w`, `fan_rpm_pct`,
  `alive_fans`, `psu_efficiency`, `psu_load_pct`, `alive_psus`,
  `feed_a_up`, `feed_b_up`, `sled_fan_need_pct`, `sled_fan_bill_w`,
  `sled_fan_bill_by_power_w`. `types.ts` also carries
  `psuEfficiencyCurve: [number, number][]`.
- `PhysicsMX7000/backend/app/fanbill.py`: the Shapley "airport game" bill,
  scaled so the shares sum to the tick's fan watts.
- Anatomy ids (`anatomy.py`): `sled-1` to `sled-8`, `fan-0` to `fan-8`,
  `psu-0` to `psu-5`, `mgmt-a`, `mgmt-b`, `fabric-a`, `fabric-b`.

Checked while writing this spec by running the engine on the `fan-bill`
guided scenario (1,201 states): last tick fan power 315.7 W at 92 % rpm,
nine fans, six PSUs at 18.1 % load and 0.8962 efficiency, needs
`[92, 92, 20, 20, 20, 20, 20, 20]` %, bill by need
`[156.65, 156.65, 0.41 × 6]` W, bill by power `[70.14, 70.14, 29.24 × 6]` W.

## Proposed design

No engine change. Everything below reads fields the trace already carries.

### Fan ribbons

- Between the bay row and the fan wall, draw one ribbon per powered sled: a
  band from the bottom of the bay to the top edge of the fan wall. Its width
  at the fan wall is `bill_i / fan_power_w × fan_wall_width`, and the
  ribbons are laid side by side along the wall in slot order, so together
  they cover the wall exactly once. At the bay end each ribbon is as wide as
  the bay. Empty bays draw no ribbon.
- The bill comes from `sledFanBillW` or `sledFanBillByPowerW`, following
  the same `billMode` toggle `Instruments` already owns (lift it to `App`
  so both components read one value).
- Ribbon fill: a neutral tone at 35 % opacity, with the two largest payers
  in the accent tone. A ribbon narrower than 0.3 viewBox units draws as a
  hairline so a 0.41 W share stays visible.
- Label each ribbon at the fan-wall end with its watts when the ribbon is at
  least 4 units wide ("157 W"); the rest are named by the legend.

### Need marker on each bay

A short horizontal tick across the bay at the height
`sledFanNeedPct / 100` of the bay, labelled "needs 20 %" on hover/focus
(through the existing accessible-map region description, not a new
tooltip). The fan wall gets one tick at `fanRpmPct`, so the reader can see
that the wall runs at the largest need.

### PSU load bars

On each populated, live PSU block: a bar along its bottom edge filled to
`psuLoadPct` (the pool shares load evenly in this engine), and the label
changes from "PSU n·A" to "PSU n·A · 18 % · η 89.6". A small sparkline of
`psuEfficiencyCurve` sits under the pool with a dot at the current load, so
"low on the curve" is a place, not a number. Dead or empty PSUs keep their
current dark treatment.

### Legend line

Replace the right-hand legend text with: "ribbon = share of fan watts
(fair bill | by power) · bar = PSU load · click a fan to kill it".

## Implementation steps

1. Lift `billMode` from `Instruments` into `App` and pass it to both
   components; keep the toggle UI where it is.
2. Write `PhysicsMX7000/frontend/src/ribbons.ts`: a pure
   `ribbonLayout(bill, fanWatts, bays, wall)` returning one polygon per
   powered sled. Vitest cases: widths sum to the wall width (within 1e-6)
   whenever `fanWatts > 0`; empty bays get none; the `fan-bill` scenario's
   last tick gives two ribbons of 49.6 % of the wall each by need and
   22.2 % each by power; zero fan watts gives no ribbons.
3. Draw ribbons (under the region rects so clicks still reach fans), need
   ticks, PSU bars, the efficiency sparkline and the new legend in
   `ChassisView`.
4. Add the new label text to the accessible-map region descriptions and to
   the contrast check list (DCI-035) for the ribbon labels.
5. Add a smoke entry in `frontend/smoke.json` that finds "157 W" on the
   `fan-bill` scenario.

## Acceptance criteria

- On `#scenario=fan-bill`, the two 594 W sleds' ribbons each cover about
  half the fan wall and carry "157 W"; switching to "by power" redraws them
  at about 22 % each and the six others at about 9 % each.
- Killing a fan or emptying a bay changes the ribbons on the next tick, and
  the ribbons always cover the live fan wall exactly once.
- Each live PSU shows its load bar and efficiency; the sparkline dot sits at
  the tick's `psuLoadPct`.
- The viewBox does not change; fans stay clickable; Vitest, smoke and the
  contrast check pass.

## Effort estimate with reasoning

**M (4 to 6 hours).** No backend work: one pure layout helper with four
tests, state lifting for one toggle, and SVG additions to one 234-line
component. The fiddly part is fitting ribbons between the bay row and the
fan wall in the existing stylised geometry without hiding fan click targets.

## Risks

- The bill is an allocation rule of this simulator, not a Dell billing
  method or a measurement; the legend and Explain text must keep saying so,
  as `fanbill.py` does.
- The engine shares PSU load evenly; a per-PSU bar implies nothing about
  real current sharing beyond that, so all live bars are equal by design.
- Ribbons crossing the airflow lines may clutter the map; the airflow lines
  move to the gaps between bays if needed.

## Status history

- 2026-12-06: Proposed. `ChassisView.tsx`, `Instruments.tsx`, `types.ts`,
  `models.py`, `fanbill.py` and `anatomy.py` read on `add-ai-factory-twins`
  at `8a5be8a`; the `fan-bill` figures come from running the engine on that
  branch while writing the spec.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/ribbons.ts, its test and the fan_bill fixture. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
