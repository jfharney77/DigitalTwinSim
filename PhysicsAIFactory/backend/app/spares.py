"""The spares table (TI-083): how many spare units are worth holding.

Pure module: no FastAPI, no IO. It adds no physics to the trace; it runs the
engine at 0 to 4 spare units and sets the runs beside Poisson arithmetic.

Two different failure pictures, and the panel says which is which:

* **this run**: the engine's failures arrive evenly from the MTBF
  arithmetic, so repairs rarely overlap.
* **Poisson**: independent random failures. With ``n`` GPUs, per-GPU MTBF
  ``M`` and repair time ``R``, the units in repair at a random moment are
  Poisson with mean ``n R / M`` (the M/G/infinity result), so a pool of
  ``k`` units is short whenever more than ``k`` are in repair. This assumes
  a pulled unit is replaced only by its own repair.

The MTBF and the 24 h repair are this repo's estimates; no vendor spare
ratio is claimed.
"""

from __future__ import annotations

import math

from .engine import simulate
from .leveling import L
from .models import Scenario, SpareRow, SparesReport

TABLE_UNITS = range(5)

ABOUT = L(
    novice=(
        "A spare is a part you have bought and keep switched on so that a "
        "broken one can be swapped out at once. It costs money and a little "
        "power even while it does nothing. When a graphics chip (GPU) fails "
        "and no spare is free, this model lets training carry on with fewer "
        "chips until the repair comes back. Real training jobs often cannot "
        "do that and stop instead, so the table shows both cases. The column "
        "for this run uses failures spaced evenly in time. The other columns "
        "assume failures arrive at random, so two can land together. All the "
        "failure and repair times are estimates."
    ),
    standard=(
        "Each hardware failure pulls a swap unit for repair, and a free spare "
        "takes its place at once. With none free the job is assumed to carry "
        "on with fewer GPUs; a synchronous job may not run at any GPU count, "
        "so the table also prices the case where it stops until the repair "
        "lands. This run's failures are evenly spaced and rarely overlap. The "
        "Poisson columns assume random failures. MTBF and repair time are "
        "estimates, and no vendor spare ratio is claimed."
    ),
    expert=(
        "Units in repair ~ Poisson(nR/M). This run: deterministic arrivals. "
        "Continue-short versus stop-while-short; MTBF, R: estimates."
    ),
)


def mean_in_repair(n_gpus: int, repair_h: float, gpu_mtbf_h: float) -> float:
    return n_gpus * repair_h / gpu_mtbf_h


def _pmf(mean: float, upto: int) -> list[float]:
    out = [math.exp(-mean)]
    for k in range(1, upto + 1):
        out.append(out[-1] * mean / k)
    return out


def p_more_than(spares: int, mean: float) -> float:
    """P(N > spares) for N Poisson with this mean."""
    return max(0.0, 1.0 - sum(_pmf(mean, spares)))


def expected_short(spares: int, mean: float) -> float:
    """E[max(N - spares, 0)]: units missing from the cluster, on average."""
    pmf = _pmf(mean, spares)
    return max(0.0, mean - spares + sum((spares - k) * p for k, p in enumerate(pmf)))


def _with_spares(scenario: Scenario, spare_gpus: int | None) -> Scenario:
    cfg = scenario.config
    res = cfg.resilience.model_copy(update={"spare_gpus": spare_gpus})
    return scenario.model_copy(update={"config": cfg.model_copy(update={"resilience": res})})


def _cost_usd_m(scenario: Scenario, trace, spare_gpus: int) -> float:
    """The engine's cost identity re-summed from the trace: its own $M
    counter keeps three decimals, coarser than one spare GPU's cost."""
    compute, costs = scenario.config.compute, scenario.config.costs
    capex_usd_per_h = (
        (compute.racks + spare_gpus / compute.gpus_per_rack)
        * costs.capex_musd_per_rack * 1e6 / (costs.amortization_years * 8760.0)
    )
    return sum(
        s.facility_mw * 1000.0 * costs.usd_per_kwh + capex_usd_per_h for s in trace
    ) / 1e6


def _best(rows: list[SpareRow], field: str) -> int | None:
    priced = [(getattr(r, field), r.units) for r in rows if getattr(r, field) is not None]
    return min(priced)[1] if priced else None


def spares_report(scenario: Scenario) -> SparesReport | None:
    """None while the pool is unlimited (the default)."""
    res = scenario.config.resilience
    if res.spare_gpus is None:
        return None
    n = scenario.config.compute.racks * scenario.config.compute.gpus_per_rack
    unit = res.spare_unit_gpus
    mean = mean_in_repair(n, res.repair_h, res.gpu_mtbf_h)
    # Tokens with a pool that never runs out; the Poisson columns scale it.
    full_b = simulate(_with_spares(scenario, None))[2].tokens_total_b

    rows: list[SpareRow] = []
    for k in TABLE_UNITS:
        trace, _log, summary = simulate(_with_spares(scenario, k * unit))
        cost_m = _cost_usd_m(scenario, trace, k * unit)
        p_short = p_more_than(k, mean)
        kept = max(0.0, 1.0 - min(n, unit * expected_short(k, mean)) / n)

        def price(tokens_b: float) -> float | None:
            # $M over billions of tokens is $1000 per Mtok.
            return round(cost_m * 1000.0 / tokens_b, 4) if tokens_b > 0 else None

        rows.append(SpareRow(
            units=k,
            gpus=k * unit,
            p_short=round(p_short, 6),
            run_shortfall_h=summary.spare_shortfall_h or 0,
            run_usd_per_mtok=price(summary.tokens_total_b),
            avg_usd_per_mtok=price(full_b * kept),
            wait_usd_per_mtok=price(full_b * (1.0 - p_short)),
        ))

    return SparesReport(
        mean_in_repair=round(mean, 6),
        unit_gpus=unit,
        repair_h=res.repair_h,
        chosen_gpus=res.spare_gpus,
        rows=rows,
        best_units_continue=_best(rows, "avg_usd_per_mtok"),
        best_units_wait=_best(rows, "wait_usd_per_mtok"),
        about=ABOUT,
    )
