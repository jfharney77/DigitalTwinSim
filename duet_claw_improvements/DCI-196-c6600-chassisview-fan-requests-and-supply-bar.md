# DCI-196 Draw the one thing a neighbour can move on DellPowerEdgeC6600's ChassisView: four fan-request ticks on a shared fan bar with the hottest sled's tick ringed, the 21 W of fan that sled alone causes, the fault step where the other three sleds lose 12 points of airflow while `neighboursDisturbed` stays 0, and a supply bar that reads 1,034 of one 2,400 W supply

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

The C6600 twin argues that four sleds in one 2U box "share power and
cooling and nothing else", and its second hero counter,
`neighboursDisturbed`, counts bystander sleds whose **draw** moved because
of a neighbour. It stays 0 on every step, correctly. But the map never
shows the one shared thing a neighbour does move: the fans. The engine
sets one fan speed for all four sleds from the hottest sled's draw
(`fan_percent_for`), so when sled 3 faults the fans slow from 75 % to
63 % and sleds 1, 2 and 4 get less air, though their draw does not change.
This item draws that: each sled's own fan request as a tick on a fan bar,
the winning tick ringed, the fan watts the winner alone causes, and a
supply bar showing how far the chassis is from needing its second supply.
It makes the twin's claim more honest, not weaker: the counter counts
draw, and the drawing shows what the counter leaves out.

## Worked check (unchanged engine, run on `add-ai-factory-twins` 5a22ed8)

Per-sled request = `fan_percent_for([w])` for that sled's own watts; fan
watts = `FAN_MAX_W · (pct/100)³` with `FAN_MAX_W = 120`.

| Step | Phase | Sled watts (1/2/3/4) | Requests (%) | Fan % (winner) | Fan W | Wall W | Of one 2,400 W supply |
|---|---|---|---|---|---|---|---|
| 1 | standby | 12/12/12/12 | 22/22/22/22 | 22 (tie) | 1 | 60 | 2.5 % |
| 2 | first | 150/12/12/12 | 45/22/22/22 | 45 (sled 1) | 11 | 216 | 9.0 % |
| 3 | staggered | 260/150/150/12 | 63/45/45/22 | 63 (sled 1) | 30 | 644 | 26.8 % |
| 4 | staggered | 260/140/330/150 | 63/43/75/45 | 75 (sled 3) | 51 | 992 | 41.3 % |
| 5 | running | 260/140/330/190 | 63/43/75/52 | 75 (sled 3) | 51 | 1,034 | 43.1 % |
| 6 | fault | 260/140/12/190 | 63/43/22/52 | 63 (sled 1) | 30 | 676 | 28.2 % |
| 7 | service | 260/140/0/190 | 63/43/—/52 | 63 (sled 1) | 30 | 663 | 27.6 % |
| 8 | rejoin | 260/140/150/190 | 63/43/45/52 | 63 (sled 1) | 30 | 822 | 34.3 % |
| 9 | steady | 260/140/330/190 | 63/43/75/52 | 75 (sled 3) | 51 | 1,034 | 43.1 % |

- **What the hottest sled causes.** At step 5 sled 3 wins at 75 %; without
  it the fans would sit at sled 1's 63 %. Its marginal fan bill is
  51 − 30 = **21 W**, carried by the shared plant, not by sled 3's own
  330 W band.
- **The fault step.** Sled 3 faults and the fan falls 75 → 63 %: sleds 1,
  2 and 4 lose 12 points of airflow (16 % of their air, since airflow is
  linear in fan speed) on a step where `neighboursDisturbed` adds 0. That
  is correct under the counter's definition (draw), and the drawing should
  say so in one caption rather than let a reader assume nothing shared
  moved.
- **Supply headroom.** With two 2,400 W supplies (illustrative, as the
  engine says), the peak wall draw is 1,034 W, 43 % of one supply, so the
  box stays fully redundant on every step.

## Motivation

`visual_adoption.json` already draws the sled bands (four sled watts plus
the plant equal `powerWatts`). What no visual carries is **who sets the
shared fan** and **what that costs**, which is the one place the "nothing
else is shared" claim has an edge. The fault step is the twin's signature
beat; showing the fans slow under three untouched sleds is the most
instructive moment the trace already contains.

## Current state

- `DellPowerEdgeC6600/backend/app/engine.py`: `fan_percent_for(watts)`
  (hottest sled wins), `plant_watts_for`, `FAN_MAX_W = 120`,
  `PSU_WATTS = 2400`; `PowerOnState` carries `sledWatts`, `fanPercent`,
  `plantWatts`, `powerWatts`, `psusOnline`.
- `frontend/src/components/ChassisView.tsx` (299 lines): lanes, regions,
  per-lane phase tags (with the DCI-035 halo), front and rear captions.
  Nothing on the fan strips shows a speed, a request or an owner; no
  supply load is drawn.

## Proposed design

- **Engine (additive fields only):** `fanRequests: list[int]` (each sled's
  `fan_percent_for([w])`, 0 for off or removed), `fanWinner: int | None`
  (lowest-numbered sled on a tie), `fanWattsWithoutWinner: int` (fan watts
  at the second-highest request), and `supplyLoadPercent` (powerWatts /
  `PSU_WATTS`, one decimal). Pydantic aliases checked by hand against
  `types.ts` (CLAUDE.md gotcha).
- **Glyph module:** `frontend/src/fanGlyphs.ts`, pure: `requestTicks(state,
  bar)` returns four tick positions on a 0 to 100 % bar plus the winner;
  `winnerCost(state)` returns `{watts, label}`; `airLossOnStep(prev, cur)`
  returns the bystander sleds and the point drop when the fan falls while
  their phase is unchanged.
- **ChassisView:** a horizontal fan bar over the four fan strips, filled
  to `fanPercent`, with one tick per sled in that sled's lane colour and
  the winner ringed; a "sled 3 causes 21 W of fan" label beside it; on a
  step where `airLossOnStep` is non-empty, a down-chevron on each
  bystander's fan-side edge and the caption "fans slowed under sleds 1, 2
  and 4: the counter counts draw, not air". A thin supply bar on the PSU
  strip with a dashed line at one supply's capacity.

## Implementation steps

1. Add the four fields and tests: requests equal `fan_percent_for` per
   sled on every step; `max(fanRequests) == fanPercent`;
   `fanWattsWithoutWinner == 30` at steps 5 and 9; `supplyLoadPercent`
   43.1 at step 5; golden digest updated only for the new fields.
2. Write `fanGlyphs.ts` with Vitest cases on steps 1 (tie), 5 (sled 3
   wins, 21 W), 6 (bystanders 1, 2, 4 lose 12 points) and 7 (removed sled
   has no tick).
3. Draw the bar, ticks, ring, label, chevrons and supply bar in
   `ChassisView`; text on fills uses the DCI-035 contrast helper; the
   accessible label gains "fan 75 %, set by sled 3".
4. Add one sentence to the fault step's standard and technical prose
   saying the fans slowed and why the counter does not count it.

## Acceptance criteria

- The four new fields are computed from existing functions, not typed in;
  tests pin the table above.
- Existing trace values, both hero counters and `sharedBeyondPlant` are
  unchanged.
- At step 6 the drawing shows three chevrons and the caption; at step 5
  it shows the ring on sled 3 and "21 W".
- `npm run build` and the smoke `--mobile` route pass; labels pass the
  DCI-035 contrast check.

## Effort estimate with reasoning

M: four derived fields with tests, one small glyph module with four
Vitest cases, and an overlay in an existing view. About 4 to 5 hours.

## Risks

- The hottest-sled arbitration is the twin's reading; Dell's guide does
  not publish it. The caption must say "in this twin's fan rule".
- Fan watts and supply size are illustrative, as the engine already says;
  the 21 W figure must carry that label.
- Adding air to the counter itself would change the twin's thesis; this
  item deliberately only draws it.

## Status history

- 2026-12-10: Proposed (20:00 ET slot). Table from running the unchanged
  engine on `add-ai-factory-twins` 5a22ed8 with per-sled requests computed
  by the engine's own `fan_percent_for`. First item for DellPowerEdgeC6600.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
