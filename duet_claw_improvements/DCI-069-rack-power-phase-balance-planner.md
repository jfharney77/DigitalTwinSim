# DCI-069 A phase-balance planner for PhysicsRackPower: the fewest server moves that bring every phase under its 80 % line, and how far each extra move cuts the neutral current

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

PhysicsRackPower teaches that moving a server between phases never creates a
watt but turns a stranded breaker limit into headroom, and (since DCI-026)
draws the neutral current that imbalance pushes into the shared conductor.
It never answers the reader's next question: *which* servers should move,
and how many moves are worth making? This item adds a small exact planner:
for the rack's eight slots it searches every assignment (3⁸ = 6,561), keeps
those that hold every phase under the NEC 80 % continuous line at the
scenario's peak, and returns the **frontier** of fewest moves against
neutral current. The page shows it as a short ladder ("1 move clears the
breaker; 2 moves cut the neutral from 9.4 A to 3.6 A; more moves buy
nothing") with a button that queues the chosen moves as `move-load` events.

## Motivation

The LOPSIDED and HEAVY_PHASE presets set up the lesson and then leave the
reader to guess. Guessing teaches the wrong instinct: the move that clears
the breaker is not the one that minimises neutral current, and past a point
extra moves make the neutral worse (the frontier is not monotone in moves).
A planner that shows the trade, computed exactly from the twin's own
constants, turns lesson 1 from "balance the phases" into "this is what
balancing costs and buys".

## Current state

- `PhysicsRackPower/backend/app/models.py` (`add-ai-factory-twins`,
  `8a5be8a`): eight `RackLoad` slots (`power_w` 0 to 2000, `phase` A/B/C),
  `breaker_amps` per phase, `SimEvent` actions including `move-load` and
  `set-load`.
- `constants.py`: `phase_voltage_v` 230 (L-N of a 400 V wye),
  `power_factor` 0.98 (estimate), the 0.80 continuous-load fraction (NEC
  210.19/210.20).
- `engine.py` reports per-phase watts, amps and percent of rating,
  `imbalance_pct`, and `neutralAmps` (DCI-026, built, with its phasor
  derivation in the README).
- Presets `LOPSIDED` (six loads, 2,000 W, all on A) and `HEAVY_PHASE` (four
  800 W GPU servers on A) exist. Searched both branches for a rebalance,
  suggestion or assignment search in this twin: none.

## Proposed design

### Model

Amps per watt `α = 1 / (V · PF)`. For an assignment `a ∈ {A,B,C}⁸`:

- phase current `I_φ = α · Σ_{i: a_i = φ} P_i^peak`, where `P_i^peak` is the
  slot's largest watts over the scenario timeline (initial value and every
  `set-load` event), so a plan that is feasible now stays feasible through
  the scripted day;
- feasible iff `max_φ I_φ ≤ 0.80 · breaker_amps`;
- neutral `|I_N| = |I_A + I_B e^{−j120°} + I_C e^{+j120°}|` (same formula
  as the engine, so the planner and the trace agree by construction);
- moves `m(a) = #{i : a_i ≠ phase_i and P_i^peak > 0}` (empty slots are free
  to relabel and never count).

### Algorithm

Enumerate all 6,561 assignments (trivially fast in Python), and for each
`m = 0 … 8` keep the feasible assignment with the smallest neutral current
among those with **at most** `m` moves (ties: smaller worst-phase percent,
then lexicographically smallest move list, for determinism). Report only
the strictly improving rungs. If no assignment is feasible at any `m`, say
so and name the total: three phases × the 80 % line is the rack's ceiling.

Pure function `plan(config, events) -> list[PlanRung]` in
`PhysicsRackPower/backend/app/planner.py`:

```python
class PlanRung(CamelModel):
    moves: list[tuple[int, Phase, Phase]]   # slot, from, to
    neutral_amps: float
    worst_phase_pct: float
    feasible: bool
```

### Worked frontiers (computed from the twin's constants while writing this spec)

`α = 1/(230 × 0.98) = 4.437 mA/W`; the 80 % line on a 16 A breaker is
12.8 A, about 2,885 W per phase.

| Preset | 0 moves | 1 move | 2 moves | 3 moves | 4 moves |
|---|---|---|---|---|---|
| HEAVY_PHASE (4 × 800 W on A) | infeasible (88.7 %) | 9.39 A neutral, worst 66.5 % | **3.55 A**, worst 44.4 % | no better | no better |
| LOPSIDED (2,000 W on A) | 8.87 A, worst 55.5 % | 6.40 A | 3.55 A | 1.93 A | **0.44 A**, worst 19.4 % |
| BALANCED | **0.44 A** already | no better | | | |

HEAVY_PHASE's 0.44 A floor does not exist: four equal loads on three phases
leave one phase doubled, so 3.55 A is the best any number of moves can do.
LOPSIDED's best uses exactly four moves; the best plan with exactly five
moves is worse (1.93 A), which is why the planner reports "at most `m`".

### UI

A "Plan the moves" panel beside the phase meters: the ladder above, each
rung with its moves named by slot label ("move GPU 4 from A to B"), and an
"Apply" button that appends `move-load` events at the current tick. The
panel labels power factor as an estimate and says the plan uses each slot's
peak watts over the scenario.

## Implementation steps

1. Write `planner.py` with tests: the two worked frontiers above to 0.01 A;
   neutral from the planner equals the engine's `neutralAmps` after applying
   the plan; a plan's phase watts sum to the rack's watts; infeasible-at-all
   detection on a rack above 3 × 2,885 W; determinism of tie-breaks.
2. Add `POST /api/plan` returning the rungs; add it to the golden store
   (DCI-025) as a new route, leaving `/api/simulate` digests unchanged.
3. Build the panel and the Apply action in the frontend.
4. Add a guided step to the LOPSIDED scenario: apply rung 2, then rung 4.
5. Leave the three graded labs unchanged (the twin pins a three-lab test;
   the planner is hidden while a lab is open so it cannot answer it).

## Acceptance criteria

- The planner's frontier for LOPSIDED and HEAVY_PHASE matches the table.
- Applying any rung through `move-load` events yields a trace whose phase
  percents and neutral current equal the rung's figures at the next tick.
- Every rung is feasible at the scenario's peak, not just at tick 0.
- Hidden during labs; no existing digest changes.

## Effort estimate with reasoning

**M (3 to 5 hours).** A brute-force search over 6,561 cases, one route,
one panel, tests that compare the planner with the engine. No new physics.

## Risks

- Real moves on single-corded servers mean downtime; the panel says a move
  is a power cycle unless the server has a second cord on another phase
  (the twin does not model dual cords).
- Peak-over-timeline planning can look over-cautious in scenarios with one
  brief spike; the panel shows both "peak" and "now" plans if they differ.

## Status history

- 2026-12-06: Proposed. `models.py`, `constants.py`, `presets.py` and the
  README read on `add-ai-factory-twins` at `8a5be8a`; both frontiers
  computed by exhaustive search from the twin's own constants.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/planner.py and PlanPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
