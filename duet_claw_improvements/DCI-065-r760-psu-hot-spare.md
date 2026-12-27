# DCI-065 PSU hot spare in the R760 thermal twin: one supply carries the load at light draw, the other sleeps, and the wall meter shows what sharing costs

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

`DellPowerEdgeR760Thermal` models a 1+1 pair of PSUs that always share the
load equally. PowerEdge servers also offer Dell's **hot spare** feature, in
which one redundant PSU sleeps and the other carries the whole load until
it passes half its rating. At the light loads most servers spend their
lives at, a single PSU at 25 % load is on a better part of the efficiency
curve than two at 12.5 %, so hot spare saves wall watts. This item adds the
hot-spare mode with Dell's documented wake and sleep thresholds, shows the
hysteresis band between them, and corrects the twin's anatomy text, which
says sharing puts each supply at "a lower, often more efficient point";
at light load the shared point is the *less* efficient one.

## Motivation

- The R760 twin's own efficiency curve (80 PLUS Titanium minimums: 90 %
  at 10 % load, 94 % at 20 %, 96 % at 50 %) makes the point by itself. With
  1400 W supplies and 400 W of DC load, sharing runs each at 14.3 % and
  91.7 %; hot spare runs one at 28.6 % and 94.6 %, 13 W less at the wall,
  about 115 kWh a year for one server.
- The anatomy text teaches the reverse of what happens at light load.
- Dell documents the feature and its thresholds; it is a real control
  operators can change, so it belongs in an operator-facing twin.

## Current state

Checked on `add-ai-factory-twins` at `dd881af`.

- `DellPowerEdgeR760Thermal/backend/app/models.py`:
  `Redundancy = Literal["1+0", "1+1"]`, `psu_count`, `psu_capacity_w` (one
  of 800, 1100, 1400, 2400); `SimState` has `ac_power_w`,
  `psu_efficiency`, `psu_load_pct`, `alive_psus`; the `kill-psu` event.
- `DellPowerEdgeR760Thermal/backend/app/engine.py` around line 254: in 1+1
  with two alive, `load_frac = dc / (2 × capacity)` (the comment says
  "Load shared; efficiency point per PSU at half load"), then
  `eff = psu_efficiency(load_frac)`, `ac = dc / eff`. The overcurrent trip
  budget is one PSU in 1+1.
- `constants.py`: `PSU_EFFICIENCY_CURVE` (0 %: 0.85, 10 %: 0.90, 20 %:
  0.94, 50 %: 0.96, 100 %: 0.91), one curve for every capacity, a labelled
  simplification.
- `anatomy.py`, region `psu-a`: "In 1+1 the pair shares load at a lower,
  often more efficient point each".
- No twin on either branch models PSU hot spare (searched `hot spare`
  with PSU; the matches are storage spare drives). `PhysicsCompute` shares
  load across all alive PSUs the same way. DCI-004 is predictive fan and
  PSU failure, not load placement.

## What Dell's documents say

Read on 2026-12-06 through a fetch agent:

- "Hot spare feature", Dell PowerEdge R7525 Installation and Service
  Manual (dell.com support manuals): one redundant PSU "is switched to the
  sleep state", and the active PSU "supports 100 percent of the system
  load, thus operating at higher efficiency". The sleeping PSU monitors the
  active PSU's output voltage and returns to active if it drops. Under
  "The default PSU settings": if the active PSU's load is more than 50
  percent of its rated wattage the redundant PSU becomes active; if it
  falls below 20 percent the redundant PSU returns to sleep. Configured in
  iDRAC.
- "PowerEdge: Power Settings", Dell KB 000202926 (last modified 10 Feb
  2025): hot spare lets admins set PSUs as standby in "a low-power state
  until they are needed"; a "Primary PSU" setting picks which PSU is
  active; "If a customer needs the load split evenly among all their PSUs,
  then it is best to disable the hot spare feature."
- Neither page gives the sleeping PSU's own draw, says whether hot spare
  is on by default, or states the R760's thresholds. The implementer must
  find the R760's own manual page for the feature before building; until
  then the R7525 thresholds are labelled as borrowed.

## Proposed design

### State machine

Add `psu_mode: Literal["shared", "hot-spare"] = "shared"` to
`ServerConfig` (only meaningful with 1+1 and two alive PSUs) and
`primary_psu: Literal["psu-a", "psu-b"] = "psu-a"`. The engine keeps one
extra state bit, `spare_awake`:

```
if mode == "hot-spare" and alive == 2:
    if not spare_awake and dc > wake_frac * cap:   spare_awake = True    # 50 %
    if spare_awake and dc / 2 < sleep_frac * cap:  spare_awake = False   # 20 %
    if spare_awake: per_psu = dc / 2 ; active = 2
    else:           per_psu = dc     ; active = 1
else: (existing behaviour)
ac = dc / eff(per_psu / cap) + (psu_sleep_w if (hot-spare and not spare_awake) else 0)
```

Both rules read "the load on the active PSU" as Dell words it. With both
awake each carries `dc/2`, so the spare sleeps again when `dc < 0.4 × cap`
and wakes when `dc > 0.5 × cap`: a hysteresis band from 40 % to 50 % of
one supply's rating (560 to 700 W for 1400 W supplies) in which the state
depends on history. The trace logs each wake and sleep.

`psu_sleep_w` is a new constant marked estimated, default 0 until a Dell
or vendor figure is found, with the lab showing the saving's sensitivity to
a few watts. `wake_frac = 0.50` and `sleep_frac = 0.20` are sourced to the
Dell page above.

Failure: `kill-psu` on the active PSU wakes the spare in the same tick
(the sleeping PSU monitors output voltage); the twin keeps the existing
no-outage behaviour and logs "spare took the load". The overcurrent trip
budget is unchanged (one PSU in 1+1).

`SimState` gains `spare_awake: bool` and `psu_loads_pct: list[float]` (one
per PSU), so the map can draw a sleeping supply.

### Worked numbers (the twin's own curve, 1400 W supplies, computed while writing this spec)

| DC load | Shared: each PSU | η | Wall | Hot spare: active PSU | η | Wall | Saved | kWh a year |
|---|---|---|---|---|---|---|---|---|
| 150 W | 5.4 % | 87.7 % | 171.1 W | 10.7 % | 90.3 % | 166.1 W | 4.9 W | 43 |
| 250 W | 8.9 % | 89.5 % | 279.4 W | 17.9 % | 93.1 % | 268.4 W | 11.0 W | 97 |
| 400 W | 14.3 % | 91.7 % | 436.1 W | 28.6 % | 94.6 % | 423.0 W | 13.2 W | 115 |
| 560 W | 20.0 % | 94.0 % | 595.7 W | 40.0 % | 95.3 % | 587.4 W | 8.3 W | 73 |
| 700 W | 25.0 % | 94.3 % | 742.0 W | 50.0 % | 96.0 % | 729.2 W | 12.9 W | 113 |
| 900 W | 32.1 % | 94.8 % | 949.3 W | spare awake, shared | | 949.3 W | 0 | 0 |

(Gross of `psu_sleep_w`; 560 to 700 W is the hysteresis band, shown here
with the spare asleep.)

### Frontend

`ThermalChassisView` draws the sleeping PSU dimmed with "asleep (hot
spare)" and each PSU's load bar from `psu_loads_pct`. BuildPanel gets the
mode toggle and primary PSU picker. A lab: "Idle server, two supplies:
share or spare?" asks the reader to find the load below which hot spare
saves, and to cross the 40 to 50 % band both ways.

### Text correction

`anatomy.py`'s `psu-a` text becomes: sharing halves each supply's load;
at light load that moves each down the curve to a less efficient point,
which is why Dell offers hot spare; near or above half load sharing is
better.

## Implementation steps

1. Find the R760 manual's hot-spare page on dell.com and confirm its
   thresholds; record both documents in the twin's sources.
2. Add the config fields, constants and `spare_awake` state with tests:
   the table's rows within 0.1 W; the 40 % and 50 % thresholds crossed
   upward and downward give different states inside the band; the
   identity `ac == dc / η + sleep` holds every tick.
3. Add the failover test (active PSU killed, spare wakes, no outage).
4. Extend `SimState`, draw the sleeping supply and load bars.
5. Correct the anatomy text and add the lab.

## Acceptance criteria

- With `psu_mode="shared"` every existing trace is byte-identical (the
  existing tests and any golden digest pass unchanged).
- Hot-spare wall power is at or below shared wall power for every DC load
  below 0.4 × capacity when `psu_sleep_w = 0`, and the lab shows the load
  at which a given sleep draw cancels the saving.
- A ramp up then down through 560 to 700 W shows the spare waking at the
  top and sleeping at the bottom, logged.
- The anatomy text no longer says sharing is "often more efficient"
  without the light-load caveat.

## Effort estimate with reasoning

M, about 5 hours: reading the R760 page and sources (1 hour); engine state,
constants and four tests (2 hours); the drawing and controls (1.5 hours);
text and lab (0.5 hours).

## Risks

- The thresholds come from the R7525 manual; the R760's may differ or be
  configurable. Step 1 settles it before the build.
- The sleeping PSU's draw is unknown; with a few watts it erases the
  saving at the lightest loads, which the lab should show rather than hide.
- The twin's single Titanium curve applied to Platinum supplies shifts the
  numbers but not the lesson; keep the existing label.

## Status history

- 2026-12-06: Proposed. Dell's R7525 hot-spare manual page and KB 000202926
  read the same day through a fetch agent; the R760 thermal twin's models,
  engine, constants and anatomy read on `add-ai-factory-twins` at
  `dd881af`; the table was computed from the twin's own curve.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/hotSpare.ts, imported by three components. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
