"""The balancer: search the build for the cheapest token it can make.

``balance(config, job, objective, budget)`` walks four knobs (storage
bandwidth, fabric oversubscription, rack count, checkpoint interval) from
the build it is given to one where no single-knob change is worth taking,
and records why each step was taken. It calls the existing pure
``simulate`` for every build it scores and adds no physics of its own. The
derivation, the limits and what it does not capture are in ``MODEL.md``.

Pure, like the engine: no IO, no clock, no randomness. The same request
always returns the same result. Prose is added afterwards by
``balance_copy.narrate`` from ``main.py``.

The search, in one paragraph. Three knobs are scored by the trace: each
step simulates one increment of each in both directions and keeps the one
with the lowest $ per million tokens, provided it loses no tokens, adds no
idle time, stays inside the power budget and beats the current build by at
least ``MIN_GAIN``. When no such move is left, the checkpoint interval is
set from the expected-waste arithmetic (seeded at Young/Daly, then refined
to the minimiser of the waste function), because the trace ticks in whole
hours and cannot rank intervals shorter than an hour. The greedy loop then
runs again, and the neighbour table of the build it ends on is the local
check: every single-knob neighbour, with the reason it was not taken.
"""

from __future__ import annotations

from .engine import fabric_efficiency, simulate
from .models import (
    BalanceAlternative,
    BalanceBudget,
    BalanceKnobs,
    BalanceResult,
    BalanceStep,
    BuildMetrics,
    CheckpointReport,
    FactoryConfig,
    Scenario,
    TrainingJob,
)
from .validation import optimal_checkpoint_min, steady_facility_mw, validate

# --- Search settings (not physics; each is a choice, stated with its unit) ----

# Fraction of $/Mtok a step must save to be taken. The cost proxy is built on
# estimated constants, so a saving under a tenth of a percent is noise; without
# a floor the search would also creep storage upward for ever-smaller gains,
# because this model charges storage only for its watts.
MIN_GAIN = 0.001
# Oversubscription moves on the build panel's own half-step grid (x:1).
OVERSUB_STEP = 0.5
# Racks move one at a time.
RACK_STEP = 1
# Storage moves by one rack's appetite (GB/s), never less than this (GB/s).
STORAGE_STEP_FLOOR_GBPS = 10.0
# Hard stop on accepted steps, so the function always returns.
MAX_STEPS = 96

# The model's own ranges (models.py Field bounds), restated for the moves.
RACKS_RANGE = (1, 64)
STORAGE_RANGE_GBPS = (10.0, 100000.0)
OVERSUB_RANGE = (1.0, 4.0)
INTERVAL_RANGE_MIN = (5, 1440)

# Float slack when comparing megawatts read back from a rounded trace.
MW_EPS = 5e-4

KNOB_ORDER = ("storage", "fabric", "racks")


# --- Checkpoint arithmetic (continuous time; see MODEL.md) ----------------------

def checkpoint_write_h(config: FactoryConfig, job: TrainingJob) -> float:
    """Hours to write one checkpoint: cluster state over storage bandwidth.
    The same expression the engine and the validation rule use."""
    n = config.compute.racks * config.compute.gpus_per_rack
    return (job.state_gb_per_gpu * n / max(config.data.storage_gbps, 1e-9)) / 3600.0


def cluster_mtbf_h(config: FactoryConfig) -> float:
    n = config.compute.racks * config.compute.gpus_per_rack
    return config.resilience.gpu_mtbf_h / max(n, 1)


def expected_waste(interval_min: float, t_ckpt_h: float, mtbf_h: float) -> float:
    """Fraction of time lost to checkpointing at this interval.

    Two terms. Writing: one write of ``t_ckpt`` per period of ``I + t_ckpt``
    (the engine's own checkpoint tax). Rework: a failure lands uniformly in
    the period, so it throws away half a period on average, once per MTBF.
    Restart time is the same at every interval and is left out.
    """
    period_h = interval_min / 60.0 + t_ckpt_h
    return t_ckpt_h / period_h + period_h / (2.0 * mtbf_h)


def refined_interval_min(t_ckpt_h: float, mtbf_h: float) -> float:
    """The exact minimiser of ``expected_waste``: sqrt(2·t·M) − t, in minutes.

    d/dI [t/(I+t) + (I+t)/(2M)] = 0  gives  (I+t)² = 2·t·M. The Young/Daly
    seed is the same expression without the ``− t``; the two agree when a
    checkpoint write is short against the time between failures.
    """
    return ((2.0 * t_ckpt_h * mtbf_h) ** 0.5 - t_ckpt_h) * 60.0


def best_whole_minute(t_ckpt_h: float, mtbf_h: float) -> tuple[int, str | None]:
    """The whole minute inside the model's range with the least waste, and
    which end of the range clipped it, if either did."""
    lo, hi = INTERVAL_RANGE_MIN
    exact = refined_interval_min(t_ckpt_h, mtbf_h)
    if exact <= lo:
        return lo, ("min" if exact < lo else None)
    if exact >= hi:
        return hi, ("max" if exact > hi else None)
    # The waste function is convex in I, so the best whole minute is one of
    # the two beside the exact minimiser.
    below = int(exact)
    above = min(hi, below + 1)
    if expected_waste(above, t_ckpt_h, mtbf_h) < expected_waste(below, t_ckpt_h, mtbf_h):
        return above, None
    return below, None


# --- Builds and their scores -----------------------------------------------------

def knobs_of(config: FactoryConfig) -> BalanceKnobs:
    return BalanceKnobs(
        racks=config.compute.racks,
        storage_gbps=config.data.storage_gbps,
        oversubscription=config.fabric.oversubscription,
        checkpoint_interval_min=config.resilience.checkpoint_interval_min,
    )


def with_knobs(config: FactoryConfig, knobs: BalanceKnobs) -> FactoryConfig:
    return config.model_copy(update={
        "compute": config.compute.model_copy(update={"racks": knobs.racks}),
        "data": config.data.model_copy(update={"storage_gbps": knobs.storage_gbps}),
        "fabric": config.fabric.model_copy(
            update={"oversubscription": knobs.oversubscription}),
        "resilience": config.resilience.model_copy(
            update={"checkpoint_interval_min": knobs.checkpoint_interval_min}),
    })


def measure(config: FactoryConfig, job: TrainingJob, duration_h: int) -> BuildMetrics:
    """Run one build and read its whole-run figures from the trace."""
    scenario = Scenario(config=config, job=job, duration_h=duration_h)
    trace, _log, summary = simulate(scenario)
    # The engine's cost identity, re-summed from the trace so it is not
    # limited to the three decimals of the trace's own $M counter.
    capex_usd_per_h = (
        (config.compute.racks
         + (config.resilience.spare_gpus or 0) / config.compute.gpus_per_rack)
        * config.costs.capex_musd_per_rack * 1e6
        / (config.costs.amortization_years * 8760.0)
    )
    cost_usd = sum(
        s.facility_mw * 1000.0 * config.costs.usd_per_kwh + capex_usd_per_h
        for s in trace
    )
    tokens_b = summary.tokens_total_b
    train = [s for s in trace if s.phase == "train"]
    idle = sum(s.gpu_idle_data_pct for s in train) / len(train) if train else 0.0
    overhead = sum(s.overhead_pct for s in train) / len(train) if train else 0.0
    steady = steady_facility_mw(scenario)
    budget = config.facility.mw_budget
    no_error = all(v.level != "error" for v in validate(scenario))
    return BuildMetrics(
        tokens_b=tokens_b,
        cost_usd_m=round(cost_usd / 1e6, 6),
        usd_per_mtok=(cost_usd / (tokens_b * 1000.0)) if tokens_b > 0 else None,
        idle_data_pct=round(idle, 3),
        fabric_loss_pct=round(
            100.0 * (1.0 - fabric_efficiency(
                config.fabric.type, config.fabric.oversubscription)), 3),
        overhead_pct=round(overhead, 3),
        peak_facility_mw=summary.peak_facility_mw,
        steady_facility_mw=round(steady, 4),
        mw_budget=budget,
        power_capped_hours=summary.power_capped_hours,
        feasible=(
            no_error
            and summary.power_capped_hours == 0
            and summary.peak_facility_mw <= budget + MW_EPS
        ),
    )


def storage_step_gbps(config: FactoryConfig, job: TrainingJob) -> float:
    """One rack's appetite, in whole GB/s."""
    return max(
        STORAGE_STEP_FLOOR_GBPS,
        float(round(config.compute.gpus_per_rack * job.data_gbps_per_gpu)),
    )


def neighbours_of(
    knobs: BalanceKnobs, storage_step: float, demand_gbps: float,
) -> list[tuple[str, str, str, BalanceKnobs | None]]:
    """Every single-knob move from here, as (knob, direction, size, knobs);
    knobs is None where the move leaves the model's range.

    Each knob moves one increment either way. Storage also gets up to three
    longer strides while the racks are short of data: a quarter, a half and
    the whole of the shortfall, in whole increments. They only save steps: a
    build that is short by thirteen increments is fed in one move when the
    power budget allows it, and the one-increment neighbours are still in
    the table the search ends on.
    """
    out: list[tuple[str, str, str, BalanceKnobs | None]] = []

    def move(knob: str, direction: str, size: str, field: str, value, lo, hi) -> None:
        inside = lo <= value <= hi
        out.append((
            knob, direction, size,
            knobs.model_copy(update={field: value}) if inside else None,
        ))

    sign = {"up": 1, "down": -1}
    for direction in ("up", "down"):
        move("storage", direction, "one-increment", "storage_gbps",
             knobs.storage_gbps + sign[direction] * storage_step, *STORAGE_RANGE_GBPS)
    short_steps = -int(-(demand_gbps - knobs.storage_gbps) // storage_step)  # ceil
    seen = {1}
    for size, n in (("whole-gap", short_steps), ("half-gap", short_steps // 2),
                    ("quarter-gap", short_steps // 4)):
        if n > 1 and n not in seen:
            seen.add(n)
            move("storage", "up", size, "storage_gbps",
                 knobs.storage_gbps + n * storage_step, *STORAGE_RANGE_GBPS)
    for direction in ("down", "up"):
        move("fabric", direction, "one-increment", "oversubscription",
             round(knobs.oversubscription + sign[direction] * OVERSUB_STEP, 6),
             *OVERSUB_RANGE)
    for direction in ("down", "up"):
        move("racks", direction, "one-increment", "racks",
             knobs.racks + sign[direction] * RACK_STEP, *RACKS_RANGE)
    return out


def gain_pct(before: BuildMetrics, after: BuildMetrics) -> float | None:
    if before.usd_per_mtok is None or after.usd_per_mtok is None:
        return None
    return 100.0 * (1.0 - after.usd_per_mtok / before.usd_per_mtok)


def verdict(cur: BuildMetrics, cand: BuildMetrics) -> str:
    """Why a neighbour is or is not worth moving to. "better" means it keeps
    the tokens, adds no idle time, stays inside the budget (or, from a build
    already over it, gets no further over) and saves at least MIN_GAIN."""
    if cur.feasible:
        if not cand.feasible:
            return "over-budget"
    elif (cand.power_capped_hours > cur.power_capped_hours
          or cand.steady_facility_mw - cand.mw_budget
          > max(0.0, cur.steady_facility_mw - cur.mw_budget) + MW_EPS):
        return "over-budget"
    if cand.tokens_b < cur.tokens_b:
        return "loses-tokens"
    if cand.idle_data_pct > cur.idle_data_pct + 0.05:
        return "more-idle"
    if cand.usd_per_mtok is None or cur.usd_per_mtok is None:
        return "no-gain"
    if cand.usd_per_mtok <= cur.usd_per_mtok * (1.0 - MIN_GAIN):
        return "better"
    return "no-gain"


def constraint_for(
    knob: str, direction: str, before: BuildMetrics, table: list[BalanceAlternative],
) -> str:
    """The subsystem a step relieved, named from the build's own trace."""
    if knob == "fabric":
        return "fabric"
    if knob == "checkpoint":
        return "failures"
    if knob == "racks":
        # A rack is given up either because the building cannot power it, or
        # because the storage that would feed it cannot be powered, or simply
        # because there is no data for it.
        over = (before.power_capped_hours > 0
                or before.steady_facility_mw > before.mw_budget)
        storage_blocked = any(
            a.knob == "storage" and a.direction == "up"
            and a.size == "one-increment" and a.verdict == "over-budget"
            for a in table
        )
        return "power" if (over or storage_blocked) else "data"
    if direction == "down":
        # Storage is only ever worth giving back for its watts: under a
        # power cap they come out of the GPUs' share.
        return "power"
    # More storage relieves starvation while there is any; once the GPUs are
    # fed, the only thing storage still buys is a shorter checkpoint write.
    return "data" if before.idle_data_pct > 0.05 else "failures"


# --- The search --------------------------------------------------------------------

def balance(
    config: FactoryConfig,
    job: TrainingJob,
    objective: str = "tokens-per-dollar",
    budget: BalanceBudget | None = None,
    duration_h: int = 720,
) -> BalanceResult:
    if objective != "tokens-per-dollar":
        raise ValueError(f"unknown objective {objective!r}")
    budget = budget or BalanceBudget()
    if budget.mw is not None:
        config = config.model_copy(update={
            "facility": config.facility.model_copy(update={"mw_budget": budget.mw}),
        })

    cache: dict[tuple, BuildMetrics] = {}

    def score(knobs: BalanceKnobs) -> BuildMetrics:
        key = (knobs.racks, knobs.storage_gbps, knobs.oversubscription,
               knobs.checkpoint_interval_min)
        if key not in cache:
            cache[key] = measure(with_knobs(config, knobs), job, duration_h)
        return cache[key]

    step_gbps = storage_step_gbps(config, job)

    def survey(knobs: BalanceKnobs, cur: BuildMetrics) -> list[BalanceAlternative]:
        table: list[BalanceAlternative] = []
        demand = knobs.racks * config.compute.gpus_per_rack * job.data_gbps_per_gpu
        for knob, direction, size, cand_knobs in neighbours_of(knobs, step_gbps, demand):
            if cand_knobs is None:
                table.append(BalanceAlternative(
                    knob=knob, direction=direction, size=size, knobs=None,
                    verdict="out-of-range"))
                continue
            m = score(cand_knobs)
            table.append(BalanceAlternative(
                knob=knob, direction=direction, size=size, knobs=cand_knobs,
                tokens_b=m.tokens_b, usd_per_mtok=m.usd_per_mtok,
                idle_data_pct=m.idle_data_pct, gain_pct=gain_pct(cur, m),
                verdict=verdict(cur, m),
            ))
        return table

    def checkpoint_for(knobs: BalanceKnobs) -> tuple[int, str | None]:
        cfg = with_knobs(config, knobs)
        return best_whole_minute(checkpoint_write_h(cfg, job), cluster_mtbf_h(cfg))

    start_knobs = knobs_of(config)
    start = score(start_knobs)

    def result(status: str, knobs, metrics, steps, table, optimal) -> BalanceResult:
        report = None
        if knobs is not None:
            cfg = with_knobs(config, knobs)
            t_h = checkpoint_write_h(cfg, job)
            m_h = cluster_mtbf_h(cfg)
            seed = optimal_checkpoint_min(Scenario(config=cfg, job=job, duration_h=duration_h))
            chosen, bound = best_whole_minute(t_h, m_h)
            report = CheckpointReport(
                t_ckpt_s=round(t_h * 3600.0, 3),
                mtbf_cluster_h=round(m_h, 3),
                young_daly_min=round(seed, 3),
                refined_min=round(refined_interval_min(t_h, m_h), 3),
                chosen_min=chosen,
                start_min=start_knobs.checkpoint_interval_min,
                bound=bound,
                within_20_pct=(seed > 0 and abs(chosen - seed) <= 0.2 * seed),
                waste_start_pct=round(100.0 * expected_waste(
                    start_knobs.checkpoint_interval_min, t_h, m_h), 4),
                waste_chosen_pct=round(100.0 * expected_waste(chosen, t_h, m_h), 4),
            )
        target = budget.usd_per_mtok
        met = None
        if target is not None and metrics is not None:
            met = metrics.usd_per_mtok is not None and metrics.usd_per_mtok <= target
        return BalanceResult(
            status=status,
            objective="tokens-per-dollar",
            min_gain_pct=100.0 * MIN_GAIN,
            start_knobs=start_knobs,
            start=start,
            steps=steps,
            final_knobs=knobs,
            final=metrics,
            final_config=with_knobs(config, knobs) if knobs is not None else None,
            neighbours=table,
            locally_optimal=optimal,
            checkpoint=report,
            cost_target_usd_per_mtok=target,
            cost_target_met=met,
            evaluations=len(cache),
        )

    if start.tokens_b <= 0:
        # The run ends before the first training hour: there is nothing to
        # score a build by. Hand back the start, untouched, only if it fits.
        fits = start.feasible
        return result(
            "no-training-hours", start_knobs if fits else None,
            start if fits else None, [], [], False,
        )

    knobs, cur = start_knobs, start
    steps: list[BalanceStep] = []

    def take(knob: str, direction: str, new_knobs: BalanceKnobs,
             table: list[BalanceAlternative], forced: bool) -> None:
        nonlocal knobs, cur
        after = score(new_knobs)
        marked = [
            a.model_copy(update={"verdict": "taken"})
            if a.knobs == new_knobs else a
            for a in table
        ]
        steps.append(BalanceStep(
            index=len(steps), knob=knob, direction=direction,
            constraint=constraint_for(knob, direction, cur, table), forced=forced,
            before=knobs, after=new_knobs, metrics_before=cur, metrics=after,
            gain_pct=gain_pct(cur, after), alternatives=marked,
        ))
        knobs, cur = new_knobs, after

    table: list[BalanceAlternative] = []
    settled = False
    while len(steps) < MAX_STEPS:
        table = survey(knobs, cur)
        better = [a for a in table if a.verdict == "better"]
        if better:
            # Lowest $/Mtok wins; ties go to the earlier knob in KNOB_ORDER,
            # which is the order the table is built in.
            best = min(better, key=lambda a: a.usd_per_mtok)
            take(best.knob, best.direction, best.knobs, table, forced=False)
            continue
        if not cur.feasible:
            # Nothing pays for itself and the build still does not fit the
            # budget: shed a rack regardless, or give up at one rack.
            if knobs.racks - RACK_STEP >= RACKS_RANGE[0]:
                take("racks", "down",
                     knobs.model_copy(update={"racks": knobs.racks - RACK_STEP}),
                     table, forced=True)
                continue
            return result("no-feasible-build", None, None, steps, table, False)
        chosen, _bound = checkpoint_for(knobs)
        if chosen != knobs.checkpoint_interval_min:
            direction = "up" if chosen > knobs.checkpoint_interval_min else "down"
            take("checkpoint", direction,
                 knobs.model_copy(update={"checkpoint_interval_min": chosen}),
                 [], forced=False)
            continue
        settled = True
        break

    if not cur.feasible:
        # Only reachable by running out of steps while still over budget.
        return result("no-feasible-build", None, None, steps, table, False)
    if not settled:
        table = survey(knobs, cur)
    optimal = settled and not any(a.verdict == "better" for a in table)
    return result(
        "balanced" if steps else "already-balanced",
        knobs, cur, steps, table, optimal,
    )
