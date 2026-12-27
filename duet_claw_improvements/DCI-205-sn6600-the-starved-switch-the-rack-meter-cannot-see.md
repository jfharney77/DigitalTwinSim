# DCI-205 The starved switch the rack meter cannot see, in DellPowerSwitchSN6600: eight switches in parallel on one manifold, where a branch with four times its normal resistance gets half the flow of its neighbours and runs a 16.4 °C rise instead of 8.7 °C while the rack's flow meter still reads 45.6 L/min and its mixed return still reads 8.7 °C, and where a 15 °C rise limit is crossed at about 3.3 times the normal resistance

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

The SN6600 twin's lesson is that the switch joins the coolant loop: all
26,400 W of the rack leaves in liquid, at NVIDIA's 5.7 L/min per switch,
45.6 L/min for eight, with an 8.7 °C rise. The trace treats the eight
switches as identical branches. Real branches are not: a quick-disconnect
not fully seated, a kinked hose or a fouled cold plate adds resistance to
one branch. On a shared manifold that branch's flow falls, its neighbours
take up the slack, and the rack-level readings (total flow, mixed return
temperature) barely move or do not move at all. This item adds a
parallel-branch model that shows what one starved switch does, what each
kind of meter sees, and what resistance a stated rise limit tolerates.

## The model (twin constants; rise limits and pump behaviour are estimates)

- Each branch i has a hydraulic resistance Rᵢ with Δp = Rᵢ qᵢ² (turbulent
  branch); all eight share the manifold Δp, so qᵢ ∝ 1/√Rᵢ.
- One branch at k times the normal resistance gets q_bad / q_good = 1/√k.
- Two pump behaviours: **constant flow** (the CDU holds 45.6 L/min, so
  q_good = 45.6 / (7 + 1/√k)) and **constant pressure** (the CDU holds Δp,
  so the seven good branches stay at 5.7 and the total falls).
- Each switch dissipates 3,300 W into its own branch; rise = P / (q · ρ ·
  cp) with the twin's 1.02 kg/L and 3,900 J/(kg·K).
- The rack's mixed return rise is total heat over total flow, which under
  constant flow never changes.

## Results (deterministic scratch script)

| k (branch resistance ÷ normal) | Constant flow: starved switch | its rise | other seven | rack meter | mixed rise | Constant pressure: starved switch | its rise | rack meter | mixed rise |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 5.70 L/min | 8.7 °C | 8.7 °C | 45.6 | 8.7 °C | 5.70 | 8.7 °C | 45.6 | 8.7 °C |
| 2 | 4.18 | 11.9 °C | 8.4 °C | 45.6 | 8.7 °C | 4.03 | 12.3 °C | 43.9 (−3.7 %) | 9.1 °C |
| 4 | 3.04 | 16.4 °C | 8.2 °C | 45.6 | 8.7 °C | 2.85 | 17.5 °C | 42.8 (−6.2 %) | 9.3 °C |
| 9 | 2.07 | 24.0 °C | 8.0 °C | 45.6 | 8.7 °C | 1.90 | 26.2 °C | 41.8 (−8.3 %) | 9.5 °C |
| 100 (nearly closed) | 0.64 | 77.5 °C | 7.8 °C | 45.6 | 8.7 °C | 0.57 | 87.3 °C | 40.5 (−11.3 %) | 9.8 °C |

Resistance a rise limit tolerates (constant flow): a 12 °C limit needs at
least 4.15 L/min, reached at k = 2.04; a 15 °C limit needs 3.32 L/min,
reached at k = 3.31. At NVIDIA's 45 °C maximum supply, the k = 4 switch
returns coolant at 61.4 °C.

The point for the twin: with a constant-flow CDU, neither rack-level
reading changes at all, whatever one branch does; with a constant-pressure
CDU the rack meter drops by a few percent, which is within what a reader
would call normal drift. Only a per-switch reading (the switch's own
inlet and outlet temperatures, or its ASIC temperature) finds the starved
branch, and the twin's single `coolantRiseC` hides it.

## Motivation

The twin's "coolant before power, flow before links" order checks the
loop once, at fill. A branch that degrades later is the failure a
liquid-cooled switch rack actually has, and the table shows that the
obvious instrument cannot see it. That is a design lesson (put a
temperature on every branch) the twin can teach with arithmetic it
already has.

## Current state

- `DellPowerSwitchSN6600/backend/app/engine.py`: `SWITCH_FLOW_LPM = 5.7`,
  `SWITCH_TYPICAL_WATTS = 3_300`, `SUPPLY_MIN_C, SUPPLY_MAX_C = 17, 45`,
  coolant constants, `rack_flow_lpm`, `coolant_rise_c`; the trace carries
  one rack-level `flowLpm` and `coolantRiseC`.
- `future_enhancements/52` adopted a `flow` visual on this twin's loop;
  nothing models unequal branches.

## Proposed design

- `backend/app/branches.py` (pure): `branch_flows(k_values, pump,
  total_lpm)`, `branch_rises(...)`, `rack_readings(...)` (total flow and
  mixed rise), `tolerated_k(rise_limit_c, pump)`.
- `GET /api/branches` and a `BranchPanel`: pick a switch, a resistance
  factor and a pump mode; eight bars for branch flow and rise, and the two
  rack readings beside them, labelled "what the rack meter sees".
- An opt-in `starved-branch` scenario (k = 4 on switch 5 after `steady`)
  that adds per-switch `branchFlowLpm` and `branchRiseC` fields to its
  own steps only; the default trace is untouched.

## Implementation steps

1. Write `branches.py` with the table pinned for both pump modes and
   `tolerated_k(12) = 2.04`, `tolerated_k(15) = 3.31` (constant flow).
2. Tests: with all k = 1 every result equals the engine's 5.7 L/min and
   8.7 °C; under constant flow the mixed rise equals `coolant_rise_c(26_400,
   45.6)` for every k; heat into liquid still equals `itWatts`.
3. Read NVIDIA's SN6600-LD hardware guide for a stated maximum return
   temperature or rise, and Dell's PowerRack CDU material for whether the
   pump holds flow or pressure; replace the estimates if found.
4. Add the endpoint, panel and opt-in scenario, with the copy saying
   which numbers are NVIDIA's and which are the twin's.

## Acceptance criteria

- Default trace, `liquidWatts == itWatts`, `airWatts == 0` and the golden
  digest unchanged.
- The table above pinned; `tolerated_k` checked against a brute-force
  search to 0.01.
- The panel shows the rack meter unchanged under constant flow for every
  k, and says so in words.

## Effort estimate with reasoning

M: a small hydraulic model, two pump modes, an endpoint, a panel and an
opt-in scenario. About 5 hours.

## Risks

- Branch resistance is not purely quadratic at low flow (laminar at the
  nearly-closed end); the k = 100 row is a bound, not a prediction.
- Real manifolds have a pressure gradient along their length, so branches
  are not exactly equal even when healthy; this model ignores that.
- The rise limits are estimates until NVIDIA's or Dell's figure is read.

## Status history

- 2026-12-11: Proposed (00:00 ET slot). Constants from the unchanged
  engine on `add-ai-factory-twins` 5a22ed8; table from a deterministic
  scratch script. First catalog item for DellPowerSwitchSN6600 (it
  appeared only as a coolant-table user in DCI-125).
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
