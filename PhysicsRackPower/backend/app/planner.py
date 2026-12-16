"""The phase-balance planner (DCI-069): which servers to move, and how many
moves are worth making.

Pure, like the engine: no IO, no clock, no randomness. For the rack's eight
slots it tries every assignment of the loaded slots to the three phase
feeds (3^8 = 6,561 when all eight carry a load), keeps the ones that hold every phase at or under the
continuous-load line at the scenario's peak, and returns the frontier of
fewest moves against neutral current.

The model, in the engine's own terms:

* amps per watt is 1 / (phase_voltage_v x power_factor);
* a slot's planning watts are its largest watts over the scenario (its
  configured value and every ``set-load`` event), so a plan that is feasible
  now stays feasible through the scripted day;
* an assignment is feasible when its fullest phase is at or under
  breaker_continuous_fraction x breaker_amps;
* the neutral is ``engine.neutral_current`` of the three phase currents, the
  same function the trace uses, so the planner and the trace agree by
  construction;
* a move is a slot whose phase differs from the one it is on and whose
  planning watts are above zero. An empty slot is left where it is: moving
  it changes nothing.

The planner reads no breaker state. A phase that has already tripped is
planned from the watts plugged into it, not the zero it carries while dark.
"""

from __future__ import annotations

from itertools import combinations, product

from twinkit.models import CamelModel

from .constants import value as C
from .engine import PHASES, neutral_current
from .models import Phase, PlanBase, RackConfig, SimEvent

# Two plans whose figures differ by less than this are the same plan as far
# as the ladder is concerned; the tie-breaks then decide. Far below the
# 0.01 A the figures are reported to, far above float noise.
TIE = 1e-6


class PlanRung(CamelModel):
    """One rung of the ladder: the best plan with at most this many moves."""

    moves: list[tuple[int, Phase, Phase]]   # slot index, from, to
    neutral_amps: float                     # A, at the planning watts
    worst_phase_pct: float                  # fullest phase, % of breaker rating
    feasible: bool                          # every phase at or under the line


class ShedPlan(CamelModel):
    """TI-046: the fewest servers to take off the rack so that every phase of
    either PDU, left alone, is at or under the continuous-load line."""

    removed: list[int]                      # slot indexes
    moves: list[tuple[int, Phase, Phase]]   # slots re-plugged to another phase
    worst_failover_pct: float               # after carrying it out


class FailoverPlan(CamelModel):
    worst_failover_pct: float   # as it stands
    line_pct: float
    keeping_phases: ShedPlan    # remove only
    replugging: ShedPlan        # remove, and re-plug phases as needed


class PlanResponse(PlanBase):
    """The ladder with the figures the panel needs to explain it."""

    rungs: list[PlanRung]           # rungs[0] is the rack as it stands
    any_feasible: bool              # False: no assignment fits under the line
    planning_watts: list[float]     # W per slot: the peak over the scenario
    peak_total_w: float             # W, sum of the planning watts
    line_amps: float                # A per phase at the continuous-load line
    line_w: float                   # W per phase at that line
    ceiling_w: float                # W, three phases at the line
    uses_peak: bool                 # True: a set-load event raised a slot
    # Two PDUs only (TI-046): the ladder is empty, since it is a one-PDU
    # search, and this answers instead.
    failover: FailoverPlan | None = None


def planning_watts(config: RackConfig, events: list[SimEvent]) -> list[float]:
    """Each slot's largest watts over the scenario timeline."""
    peak = [float(ld.power_w) for ld in config.loads]
    for ev in events:
        if (
            ev.action == "set-load"
            and ev.index is not None
            and ev.value is not None
            and 0 <= ev.index < len(peak)
        ):
            peak[ev.index] = max(peak[ev.index], max(0.0, float(ev.value)))
    return peak


def _figures(
    assignment: tuple[Phase, ...], watts: list[float], amps_per_w: float,
    rating_amps: float,
) -> tuple[float, float]:
    """(neutral amps, fullest phase as % of rating) for one assignment."""
    amps = {
        p: amps_per_w * sum(w for w, a in zip(watts, assignment) if a == p)
        for p in PHASES
    }
    neutral = neutral_current(amps["A"], amps["B"], amps["C"])
    worst = 100.0 * max(amps.values()) / rating_amps
    return neutral, worst


def plan(config: RackConfig, events: list[SimEvent]) -> list[PlanRung]:
    """The frontier of fewest moves against neutral current.

    The first rung is always the rack as it stands (no moves), feasible or
    not. After it, for m = 1 .. 8, the feasible assignment with the smallest
    neutral among those with at most m moves is a rung if it is the first
    feasible one or strictly better than the rung before. Ties go to the
    smaller fullest phase, then to fewer moves, then to the move list that
    sorts first. If nothing is feasible the list is that first rung alone.
    """
    watts = planning_watts(config, events)
    start: tuple[Phase, ...] = tuple(ld.phase for ld in config.loads)
    amps_per_w = 1.0 / (C("phase_voltage_v") * C("power_factor"))
    rating = float(config.breaker_amps)
    line_pct = 100.0 * C("breaker_continuous_fraction")

    n0, w0 = _figures(start, watts, amps_per_w, rating)
    current = PlanRung(
        moves=[], neutral_amps=round(n0, 2), worst_phase_pct=round(w0, 1),
        feasible=w0 <= line_pct + TIE,
    )

    movable = [i for i, w in enumerate(watts) if w > 0]
    # best[m]: the winning (key, moves, neutral, worst) with exactly m moves.
    best: dict[int, tuple[tuple, list[tuple[int, Phase, Phase]], float, float]] = {}
    for choice in product(PHASES, repeat=len(movable)):
        assignment = list(start)
        for i, p in zip(movable, choice):
            assignment[i] = p
        neutral, worst = _figures(tuple(assignment), watts, amps_per_w, rating)
        if worst > line_pct + TIE:
            continue
        moves = [
            (i, start[i], assignment[i]) for i in movable
            if assignment[i] != start[i]
        ]
        key = (round(neutral / TIE), round(worst / TIE), len(moves), moves)
        held = best.get(len(moves))
        if held is None or key < held[0]:
            best[len(moves)] = (key, moves, neutral, worst)

    rungs = [current]
    leader: tuple | None = best.get(0)
    have_feasible = current.feasible
    for m in range(1, len(movable) + 1):
        cand = best.get(m)
        if cand is None:
            continue
        if leader is None or cand[0] < leader[0]:
            improves = leader is None or cand[0][0] < leader[0][0]
            leader = cand
            if improves or not have_feasible:
                have_feasible = True
                rungs.append(PlanRung(
                    moves=cand[1], neutral_amps=round(cand[2], 2),
                    worst_phase_pct=round(cand[3], 1), feasible=True,
                ))
    return rungs


def _worst_failover(
    config: RackConfig, watts: list[float], phases: list[Phase | None],
) -> float:
    """The fullest breaker, % of rating, over both "only this PDU is left"
    cases. A slot with phase None is off the rack."""
    total = {(f, p): 0.0 for f in ("A", "B") for p in PHASES}
    for load, w, p in zip(config.loads, watts, phases):
        if p is None:
            continue
        for f in ("A", "B"):
            if load.cords == 2 or load.feed == f:
                total[(f, p)] += w
    per_w = 100.0 / (C("phase_voltage_v") * C("power_factor") * config.breaker_amps)
    return per_w * max(total.values())


def _shed(config: RackConfig, watts: list[float], replug: bool) -> ShedPlan:
    """Fewest removals; then fewest re-plugs, then the fewest watts removed,
    then the lowest fullest breaker, then slot order. Removing everything
    always qualifies, so there is always an answer."""
    start = [ld.phase for ld in config.loads]
    live = [i for i, w in enumerate(watts) if w > 0]
    line = 100.0 * C("breaker_continuous_fraction")
    for k in range(len(live) + 1):
        best: tuple | None = None
        for gone in combinations(live, k):
            kept = [i for i in live if i not in gone]
            choices = (product(PHASES, repeat=len(kept)) if replug
                       else (tuple(start[i] for i in kept),))
            for choice in choices:
                phases: list[Phase | None] = list(start)
                for i in gone:
                    phases[i] = None
                for i, p in zip(kept, choice):
                    phases[i] = p
                worst = _worst_failover(config, watts, phases)
                if worst > line + TIE:
                    continue
                moves = [(i, start[i], p) for i, p in zip(kept, choice) if p != start[i]]
                key = (len(moves), round(sum(watts[i] for i in gone), 3),
                       round(worst, 6), list(gone), moves)
                if best is None or key < best[0]:
                    best = (key, list(gone), moves, worst)
        if best is not None:
            return ShedPlan(removed=best[1], moves=best[2],
                            worst_failover_pct=round(best[3], 1))
    raise AssertionError("an empty rack holds any line")  # pragma: no cover


def failover_plan(config: RackConfig, watts: list[float]) -> FailoverPlan:
    return FailoverPlan(
        worst_failover_pct=round(_worst_failover(
            config, watts, [ld.phase for ld in config.loads]), 1),
        line_pct=round(100.0 * C("breaker_continuous_fraction"), 1),
        keeping_phases=_shed(config, watts, replug=False),
        replugging=_shed(config, watts, replug=True),
    )


def plan_response(config: RackConfig, events: list[SimEvent]) -> PlanResponse:
    watts = planning_watts(config, events)
    rungs = [] if config.second_feed else plan(config, events)
    line_amps = C("breaker_continuous_fraction") * config.breaker_amps
    line_w = line_amps * C("phase_voltage_v") * C("power_factor")
    return PlanResponse(
        rungs=rungs,
        any_feasible=any(r.feasible for r in rungs),
        failover=failover_plan(config, watts) if config.second_feed else None,
        planning_watts=[round(w, 1) for w in watts],
        peak_total_w=round(sum(watts), 1),
        line_amps=round(line_amps, 2),
        line_w=round(line_w, 1),
        ceiling_w=round(3 * line_w, 1),
        uses_peak=any(
            abs(w - float(ld.power_w)) > 1e-9
            for w, ld in zip(watts, config.loads)
        ),
    )
