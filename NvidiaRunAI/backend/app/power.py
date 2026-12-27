"""A power budget for the pool (DCI-128). Pure: no FastAPI, no IO, no clock,
no randomness.

The twin assumes the room can power every allocated GPU at full clock. Here
the pool may draw only ``budget`` watts, and the scheduler divides that as a
second resource. Per GPU of workload ``j`` at clock fraction ``phi``:

    power  p_j(phi) = PMAX (IDLE + (1 - IDLE) u_j phi**ALPHA)
    rate   r_j(phi) = 1 / ((1 - m_j)/phi + m_j)          (dvfs.step_time)
    work   n_j u_j r_j(phi)                               GPU-equivalents

Three results, proved in ``NvidiaRunAI/spec_power.md``:

1. **One clock per gang.** A synchronous gang steps at its slowest GPU, so
   lowering every clock to the minimum keeps the rate and saves watts.
   ``watts_wasted_at_barriers`` measures any uneven split; it is 0 for
   every policy here.
2. **Equal marginal throughput per watt.** Each gang's throughput is concave
   in its power, so the optimum is unique and found by bisection on a price
   ``lam``: every gang strictly inside its bounds has
   ``w_j r_j'(phi) / p_j'(phi) = lam``.
3. **Slow, don't evict.** By concavity, spreading a cut over every gang
   costs less throughput than taking it from one.

Every ``m`` and ``u`` and all four constants are estimates, served as such.
"""

from __future__ import annotations

import math

from .dvfs import step_time

# --- the constants (all estimates) ---------------------------------------------

#: Peak board power of one GPU, watts. An estimate for a GPU of an 8-GPU
#: server of the XE9680 class; no product figure was read for this twin.
PMAX_W = 700.0
#: Idle draw as a fraction of peak. The same estimate PhysicsAIFactory uses
#: (``gpu_idle_fraction``); a test keeps the two equal.
IDLE_FRACTION = 0.12
#: Power goes as clock**ALPHA. PhysicsAIFactory's ``dvfs_exponent`` (an
#: estimate between the voltage-pinned 1 and the voltage-scaled 3).
DVFS_ALPHA = 2.5
#: The lowest clock the scheduler will set, as a fraction of full.
PHI_MIN = 0.5

#: Per workload: (memory-bound share m, duty u: share of time computing).
#: Estimates with the reason for each in ``WORKLOAD_REASONS``.
WORKLOAD_POWER: dict[str, tuple[float, float]] = {
    "v-serve": (0.60, 0.70),
    "n-notebooks": (0.40, 0.25),
    "r-sim": (0.20, 0.95),
    "v-train": (0.25, 0.95),
    "v-sweep": (0.50, 0.90),
    "r-policy": (0.35, 0.95),
    "r-explore": (0.45, 0.90),
    "n-finetune": (0.30, 0.95),
}
WORKLOAD_REASONS = {
    "v-serve": "decode is memory-bound; pinned at full clock for its latency",
    "n-notebooks": "interactive, mostly idle",
    "r-sim": "simulation plus RL, compute-heavy",
    "v-train": "large-batch vision training",
    "v-sweep": "small models, input-bound",
    "r-policy": "policy training",
    "r-explore": "small model, environment-bound",
    "n-finetune": "language-model fine-tuning (not in the item's table; the twin's estimate)",
}
#: Categories held at full clock: an inference service's latency is a
#: constraint, not a weight.
PINNED_CATEGORIES = ("deploy",)

POLICIES = ("marginal", "equal", "cap", "borrowers", "weighted")
POLICY_NAMES = {
    "marginal": "Equal marginal throughput per watt",
    "equal": "Equal clocks",
    "cap": "Same watt cap per GPU",
    "borrowers": "Borrowers slow first",
    "weighted": "Equal marginal, borrowed work weighted 1/2",
}
BORROWED_WEIGHT = 0.5
LAMBDA_STEPS = 200
INNER_STEPS = 80


# --- the model -----------------------------------------------------------------


def gpu_power(u: float, phi: float) -> float:
    """Watts per GPU at clock fraction ``phi`` (0 means powered down)."""
    return PMAX_W * (IDLE_FRACTION + (1 - IDLE_FRACTION) * u * phi**DVFS_ALPHA)


def rate(m: float, phi: float) -> float:
    return 1.0 / step_time(phi, m)


def marginal(m: float, u: float, phi: float, weight: float = 1.0) -> float:
    """Useful work per extra watt, per GPU: ``w d(u r)/d phi / p'(phi)``.

    The GPU count cancels, and so does the duty ``u``: a GPU that computes a
    quarter of the time gains a quarter of the work from a faster clock and
    pays a quarter of the watts for it. (DCI-128 as proposed kept ``u`` in
    the denominator, which is the marginal of ``n r`` rather than of the
    ``n u r`` it maximises; ``spec_power.md`` records the correction.)
    ``u`` stays in the signature so the call sites read as the model."""
    del u
    return weight * (1 - m) / (
        PMAX_W * (1 - IDLE_FRACTION) * DVFS_ALPHA * phi ** (DVFS_ALPHA - 1)
        * ((1 - m) + m * phi) ** 2
    )


def phi_for_cap(u: float, cap_w: float) -> float:
    """The clock a per-GPU cap allows, clamped to [PHI_MIN, 1]."""
    if gpu_power(u, 1.0) <= cap_w:
        return 1.0
    v = (cap_w / PMAX_W - IDLE_FRACTION) / ((1 - IDLE_FRACTION) * u)
    return max(PHI_MIN, v ** (1 / DVFS_ALPHA)) if v > 0 else PHI_MIN


def gang(job_id: str, gpus: int, category: str, quota_status: str) -> dict:
    m, u = WORKLOAD_POWER[job_id]
    return dict(
        id=job_id, gpus=gpus, m=m, u=u, pinned=category in PINNED_CATEGORIES,
        quota_status=quota_status,
        weight=BORROWED_WEIGHT if quota_status == "over" else 1.0,
    )


def pool_power(gangs: list[dict], phis: dict[str, float], idle_gpus: int = 0,
               evicted: dict[str, bool] | None = None) -> float:
    """Watts: each gang at its clock; idle GPUs at the idle floor; an evicted
    gang's GPUs idle (``evicted[id] = True``) or powered down (False)."""
    evicted = evicted or {}
    total = idle_gpus * PMAX_W * IDLE_FRACTION
    for g in gangs:
        if g["id"] in evicted:
            total += g["gpus"] * PMAX_W * IDLE_FRACTION if evicted[g["id"]] else 0.0
        else:
            total += g["gpus"] * gpu_power(g["u"], phis[g["id"]])
    return total


def throughput(gangs: list[dict], phis: dict[str, float], evicted=()) -> float:
    return sum(
        g["gpus"] * g["u"] * rate(g["m"], phis[g["id"]]) for g in gangs if g["id"] not in evicted
    )


def full_power(gangs: list[dict], idle_gpus: int = 0) -> float:
    return pool_power(gangs, {g["id"]: 1.0 for g in gangs}, idle_gpus)


def _bisect_up(ok, lo: float, hi: float, steps: int = LAMBDA_STEPS) -> float:
    """The largest x in [lo, hi] with ok(x), for ok true at lo, monotone."""
    for _ in range(steps):
        mid = (lo + hi) / 2
        if ok(mid):
            lo = mid
        else:
            hi = mid
    return lo


def _phi_at_price(g: dict, lam: float, weight: float) -> float:
    if g["pinned"]:
        return 1.0
    if marginal(g["m"], g["u"], 1.0, weight) >= lam:
        return 1.0
    if marginal(g["m"], g["u"], PHI_MIN, weight) <= lam:
        return PHI_MIN
    lo, hi = PHI_MIN, 1.0
    for _ in range(INNER_STEPS):
        mid = (lo + hi) / 2
        if marginal(g["m"], g["u"], mid, weight) > lam:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def solve(gangs: list[dict], budget_w: float, policy: str = "marginal",
          idle_gpus: int = 0, evicted: dict[str, bool] | None = None) -> dict:
    """Clocks for every gang under one policy. Returns ``phis``, ``lam`` (the
    price, for the marginal policies), ``power_w``, ``feasible`` and, for
    ``cap``, ``cap_w``. Deterministic: fixed bisection counts."""
    evicted = evicted or {}
    live = [g for g in gangs if g["id"] not in evicted]
    full = {g["id"]: 1.0 for g in gangs}

    def power(phis):
        return pool_power(gangs, phis, idle_gpus, evicted)

    floor = {g["id"]: (1.0 if g["pinned"] else PHI_MIN) for g in gangs}
    if power(full) <= budget_w:
        return dict(phis=full, lam=0.0, power_w=power(full), feasible=True, cap_w=None)
    if power(floor) > budget_w:
        return dict(phis=floor, lam=None, power_w=power(floor), feasible=False, cap_w=None)

    if policy in ("marginal", "weighted"):
        def weight(g):
            return g["weight"] if policy == "weighted" else 1.0

        def at(log_lam):
            lam = math.exp(log_lam)
            return {g["id"]: _phi_at_price(g, lam, weight(g)) for g in gangs}

        lo, hi = math.log(1e-9), 0.0
        for _ in range(LAMBDA_STEPS):
            mid = (lo + hi) / 2
            if power(at(mid)) > budget_w:
                lo = mid
            else:
                hi = mid
        phis = at(hi)
        return dict(phis=phis, lam=math.exp(hi), power_w=power(phis), feasible=True, cap_w=None)

    if policy == "equal":
        def eq(x, which=None):
            return {
                g["id"]: 1.0 if g["pinned"] or (which is not None and g["id"] not in which) else x
                for g in gangs
            }
        x = _bisect_up(lambda x: power(eq(x)) <= budget_w, PHI_MIN, 1.0)
        return dict(phis=eq(x), lam=None, power_w=power(eq(x)), feasible=True, cap_w=None)

    if policy == "cap":
        def capped(c):
            return {g["id"]: 1.0 if g["pinned"] else phi_for_cap(g["u"], c) for g in gangs}
        c = _bisect_up(lambda c: power(capped(c)) <= budget_w, 0.0, PMAX_W)
        return dict(phis=capped(c), lam=None, power_w=power(capped(c)), feasible=True, cap_w=c)

    if policy == "borrowers":
        over = {g["id"] for g in live if g["quota_status"] == "over" and not g["pinned"]}

        def first(x):
            return {g["id"]: x if g["id"] in over else 1.0 for g in gangs}
        if over and power(first(PHI_MIN)) <= budget_w:
            x = _bisect_up(lambda x: power(first(x)) <= budget_w, PHI_MIN, 1.0)
            return dict(phis=first(x), lam=None, power_w=power(first(x)), feasible=True, cap_w=None)

        def then(x):
            return {
                g["id"]: PHI_MIN if g["id"] in over else (1.0 if g["pinned"] else x)
                for g in gangs
            }
        x = _bisect_up(lambda x: power(then(x)) <= budget_w, PHI_MIN, 1.0)
        return dict(phis=then(x), lam=None, power_w=power(then(x)), feasible=True, cap_w=None)

    raise ValueError(f"unknown power policy {policy!r}")


def watts_wasted_at_barriers(gangs: list[dict], gpu_phis: dict[str, list[float]]) -> float:
    """Lemma 1 as a counter: watts drawn above what the gang's slowest GPU
    lets it use. 0 whenever every GPU of a gang runs at one clock."""
    total = 0.0
    for g in gangs:
        phis = gpu_phis[g["id"]]
        slowest = min(phis)
        total += sum(gpu_power(g["u"], p) - gpu_power(g["u"], slowest) for p in phis)
    return total


def gang_rate_uneven(g: dict, phis: list[float]) -> float:
    """A synchronous gang's useful work with per-GPU clocks: it steps at the
    slowest GPU."""
    return g["gpus"] * g["u"] * rate(g["m"], min(phis))


def fraction(gangs: list[dict], result: dict, evicted=()) -> float:
    full = throughput(gangs, {g["id"]: 1.0 for g in gangs})
    return throughput(gangs, result["phis"], evicted) / full if full else 1.0
