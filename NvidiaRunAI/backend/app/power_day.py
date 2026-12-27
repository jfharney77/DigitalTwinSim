"""The day under a power budget (DCI-128). Pure: no FastAPI, no IO, no clock.

At each step of the day as served (``engine.run("reclaim")``) the workloads
holding GPUs are the gangs, the idle GPUs draw their idle floor, and the
pool may draw ``budget_pct`` percent of what it would draw at full clock.
``power.solve`` divides the budget under the chosen policy; the others ride
beside it, as the scheduling policies do in the trace. The day's schedule,
ledger and golden digest are untouched.
"""

from __future__ import annotations

from .engine import POOL_GPUS, _holding, clock, over_quota_gpus, run
from .models import (
    CheckpointEstimate,
    PowerModel,
    PowerPolicyResult,
    PowerStep,
    PowerTableRow,
    PowerWorkload,
)
from .power import (
    DVFS_ALPHA,
    IDLE_FRACTION,
    PHI_MIN,
    PMAX_W,
    POLICIES,
    POLICY_NAMES,
    WORKLOAD_POWER,
    WORKLOAD_REASONS,
    fraction,
    full_power,
    gang,
    gpu_power,
    marginal,
    rate,
    solve,
    watts_wasted_at_barriers,
)

DEFAULT_BUDGET_PCT = 70
BUDGET_MIN, BUDGET_MAX = 50, 100
BUDGET_CHOICES = (50, 60, 70, 80, 90, 100)
TABLE_STEP = 4
TABLE_BUDGETS = (90, 80, 70, 60)


def gangs_at(snap: dict) -> tuple[list[dict], int]:
    jobs = snap["jobs"]
    over = over_quota_gpus(jobs)
    held = _holding(jobs)
    gangs = [
        gang(j["id"], j["gpus"], j["category"], "over" if over[j["id"]] > 0 else "in")
        for j in held
    ]
    return gangs, POOL_GPUS - sum(j["gpus"] for j in held)


def _results(gangs, idle, budget_w) -> list[PowerPolicyResult]:
    out = []
    for p in POLICIES:
        r = solve(gangs, budget_w, p, idle)
        out.append(PowerPolicyResult(
            policy=p, name=POLICY_NAMES[p],
            throughput_fraction=round(fraction(gangs, r), 6),
            power_w=round(r["power_w"], 2), feasible=r["feasible"],
            cap_w=round(r["cap_w"], 1) if r.get("cap_w") is not None else None,
        ))
    return out


def evict_fractions(gangs, idle, budget_w, victim: str) -> tuple[float, float]:
    """Throughput when ``victim`` is evicted to fit and the rest run at the
    marginal optimum: its GPUs idle, then powered down."""
    out = []
    for idle_draw in (True, False):
        r = solve(gangs, budget_w, "marginal", idle, evicted={victim: idle_draw})
        out.append(round(fraction(gangs, r, evicted=(victim,)), 6))
    return out[0], out[1]


def budget_watts(budget_pct: int) -> float:
    """One facility cap for the whole day: ``budget_pct`` percent of what the
    pool draws at full clock at 11:00, when all 32 GPUs hold work."""
    gangs, idle = gangs_at(run("reclaim")[TABLE_STEP])
    return full_power(gangs, idle) * budget_pct / 100


def power_steps(budget_pct: int = DEFAULT_BUDGET_PCT, policy: str = "marginal") -> list[PowerStep]:
    steps = []
    budget = budget_watts(budget_pct)
    for i, snap in enumerate(run("reclaim")):
        gangs, idle = gangs_at(snap)
        full = full_power(gangs, idle)
        r = solve(gangs, budget, policy, idle)
        weighted = policy == "weighted"
        borrowers = [g for g in gangs if g["quota_status"] == "over"]
        victim = None
        if borrowers:
            over = over_quota_gpus(snap["jobs"])
            victim = max(borrowers, key=lambda g: (over[g["id"]], g["gpus"]))["id"]
        ev = evict_fractions(gangs, idle, budget, victim) if victim and r["lam"] else (None, None)
        steps.append(PowerStep(
            step=i, clock=clock(snap["now"]), gpus_idle=idle,
            full_w=round(full, 2), budget_w=round(budget, 2), pool_w=round(r["power_w"], 2),
            feasible=r["feasible"],
            lambda_per_kw=(
                round(r["lam"] * 1000, 6) if r["lam"] and policy in ("marginal", "weighted") else None
            ),
            throughput_fraction=round(fraction(gangs, r), 6) if gangs else 1.0,
            workloads=[
                PowerWorkload(
                    id=g["id"], gpus=g["gpus"], quota_status=g["quota_status"],
                    pinned=g["pinned"], mem_bound=g["m"], duty=g["u"],
                    phi=round(r["phis"][g["id"]], 6),
                    cap_w_per_gpu=round(gpu_power(g["u"], r["phis"][g["id"]])),
                    rate=round(rate(g["m"], r["phis"][g["id"]]), 6),
                    marginal_per_kw=round(
                        marginal(g["m"], g["u"], r["phis"][g["id"]],
                                 g["weight"] if weighted else 1.0) * 1000, 6),
                )
                for g in gangs
            ],
            watts_wasted_at_barriers=watts_wasted_at_barriers(
                gangs, {g["id"]: [r["phis"][g["id"]]] * g["gpus"] for g in gangs}
            ),
            policies=_results(gangs, idle, budget) if gangs else [],
            evict_id=victim if ev[0] is not None else None,
            evict_idle_fraction=ev[0],
            evict_powered_down_fraction=ev[1],
        ))
    return steps


def power_model(budget_pct: int = DEFAULT_BUDGET_PCT, policy: str = "marginal") -> PowerModel:
    gangs, idle = gangs_at(run("reclaim")[TABLE_STEP])
    full = full_power(gangs, idle)
    return PowerModel(
        budget_pct=budget_pct, policy=policy, pmax_w=PMAX_W, idle_fraction=IDLE_FRACTION,
        dvfs_alpha=DVFS_ALPHA, phi_min=PHI_MIN,
        estimates=[
            CheckpointEstimate(
                id="pmax", symbol="Pmax", name="Peak power of one GPU", value=PMAX_W, unit="W",
                basis="Estimate for a GPU of an 8-GPU server of the XE9680 class; no product figure was read.",
            ),
            CheckpointEstimate(
                id="idle", symbol="ι", name="Idle draw as a share of peak", value=IDLE_FRACTION, unit="",
                basis="Estimate, the same value PhysicsAIFactory uses.",
            ),
            CheckpointEstimate(
                id="alpha", symbol="α", name="Power goes as clock to this power", value=DVFS_ALPHA, unit="",
                basis="Estimate, PhysicsAIFactory's DVFS exponent: 1 with voltage pinned, 3 with voltage scaled.",
            ),
            CheckpointEstimate(
                id="phi-min", symbol="φmin", name="Lowest clock the scheduler sets", value=PHI_MIN, unit="",
                basis="The twin's choice.",
            ),
            *(
                CheckpointEstimate(
                    id=f"work-{k}", symbol=f"m, u ({k})", name=f"Memory-bound share and duty of {k}",
                    value=m, unit=f"u {u}", basis=f"Estimate: {WORKLOAD_REASONS[k]}.",
                )
                for k, (m, u) in WORKLOAD_POWER.items()
            ),
        ],
        table_step=TABLE_STEP,
        table=[
            PowerTableRow(budget_pct=b, budget_w=round(full * b / 100, 2),
                          fractions=_results(gangs, idle, full * b / 100))
            for b in TABLE_BUDGETS
        ],
        caveats=[
            "Every memory-bound share and duty is an estimate, so the percentages are illustrative; the ranking of the policies is what the model is for.",
            "Real power capping takes tens of milliseconds and firmware boosts; the twin treats a cap as instantaneous.",
            "The inference service is held at full clock because its latency is a constraint, not a weight.",
            "The budget is one facility cap for the whole day: a share of what the pool draws at full clock at 11:00, when every GPU holds work. Earlier in the day it does not bind.",
        ],
    )
