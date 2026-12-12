"""Staged rollouts: how wide each wave should be (DCI-083). Pure.

A bad release shows its first symptom on each updated node after an
exponential time with rate ``lam`` per node-day, independently. With
``n(t)`` nodes on the release, the first symptom anywhere is the first event
of a Poisson process of intensity ``lam n(t)``, so the evidence a rollout
gathers is its **exposure** ``E(t) = int_0^t n(s) ds`` (node-days):

    P(no symptom by t | bad) = S(E(t))

The **blast radius** is the number of nodes on the bad release when the
first symptom stops the rollout (plus those updated during a detection
delay), or every node if no symptom comes before the rollout completes:

    B = E[n(tau + d)] = int n(t + d) f(E(t)) n(t) dt + N S(E_end)

With the hazard unknown, a Gamma prior (shape ``a``, mean ``lam``) gives the
Lomax marginal ``S(E) = (1 + E/b)^-a``, ``b = a/lam``.

The derivations (Poisson first arrival, the change of variables, the
Euler-Lagrange step and why it is sufficient, the Gamma mixture) are in
``PhysicsFleet/spec_rollout.md``. Every hazard here is illustrative.

A *path* is a list of ``(t, n)`` points, ``t`` in days non-decreasing, ``n``
nodes on the release, linear between points (two points at one ``t`` are an
instant step). After the last point the rollout is complete at ``N``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

Path = list[tuple[float, float]]

# 8-point Gauss-Legendre on [-1, 1].
_GL = (
    (-0.9602898564975363, 0.1012285362903763),
    (-0.7966664774136267, 0.2223810344533745),
    (-0.5255324099163290, 0.3137066458778873),
    (-0.1834346424956498, 0.3626837833783620),
    (0.1834346424956498, 0.3626837833783620),
    (0.5255324099163290, 0.3137066458778873),
    (0.7966664774136267, 0.2223810344533745),
    (0.9602898564975363, 0.1012285362903763),
)


@dataclass(frozen=True)
class Risk:
    """``hazard``: symptoms per node-day if the release is bad (the mean,
    under a prior). ``shape``: None for a known hazard, else the Gamma
    prior's shape ``a``. ``p_bad``: prior probability the release is bad."""
    hazard: float
    shape: float | None = None
    p_bad: float = 0.05


def survival(E: float, risk: Risk) -> float:
    if risk.shape is None:
        return math.exp(-risk.hazard * E)
    b = risk.shape / risk.hazard
    return (1.0 + E / b) ** (-risk.shape)


def density(E: float, risk: Risk) -> float:
    """f(E) = -S'(E): the density of the exposure at the first symptom."""
    if risk.shape is None:
        return risk.hazard * math.exp(-risk.hazard * E)
    a = risk.shape
    b = a / risk.hazard
    return (a / b) * (1.0 + E / b) ** (-a - 1.0)


def median_exposure(risk: Risk) -> float:
    """E where S(E) = 1/2: where a deterministic trace places the symptom."""
    if risk.shape is None:
        return math.log(2.0) / risk.hazard
    b = risk.shape / risk.hazard
    return b * (2.0 ** (1.0 / risk.shape) - 1.0)


def posterior_bad(E: float, risk: Risk) -> float:
    """P(bad | no symptom after exposure E): odds(E) = odds0 S(E)."""
    s = risk.p_bad * survival(E, risk)
    return s / (s + 1.0 - risk.p_bad) if s + 1.0 - risk.p_bad > 0 else 1.0


# --- Discrete stage plans (instant updates) ----------------------------------

def blast_radius(plan: list[tuple[float, float]], risk: Risk, N: float) -> float:
    """Stages ``(cumulative nodes n_k, soak days T_k)``, each stage's nodes
    updated at its start; the rest of the fleet follows the last stage:

        B = sum_k n_k [S(E_{k-1}) - S(E_k)] + N S(E_K),  E_k = sum_{j<=k} n_j T_j
    """
    E = 0.0
    S_prev = 1.0
    out = 0.0
    for n, T in plan:
        E += n * T
        S = survival(E, risk)
        out += n * (S_prev - S)
        S_prev = S
    return out + N * S_prev


def plan_exposure(plan: list[tuple[float, float]]) -> float:
    return sum(n * T for n, T in plan)


def plan_path(plan: list[tuple[float, float]], N: float, rate: float | None = None) -> Path:
    """The path of a stage plan. With ``rate`` (nodes/day), each stage's new
    nodes are patched at that rate before its soak starts, and the final
    step to ``N`` takes its time too; without it every step is instant."""
    path: Path = [(0.0, 0.0)]
    t, cur = 0.0, 0.0
    for n, T in list(plan) + [(N, 0.0)]:
        if n > cur:
            t += (n - cur) / rate if rate else 0.0
            path.append((t, float(n)))
            cur = float(n)
        if T > 0:
            t += T
            path.append((t, cur))
    return path


def path_duration(path: Path) -> float:
    return path[-1][0]


def _n_at(path: Path, t: float, N: float) -> float:
    if t >= path[-1][0]:
        return N
    for (t0, n0), (t1, n1) in zip(path, path[1:]):
        if t0 <= t < t1:
            return n0 + (n1 - n0) * (t - t0) / (t1 - t0)
    return path[0][1]


def path_exposure(path: Path, t: float) -> float:
    """E(t) along the path (exact: trapezoids of a piecewise-linear n)."""
    E = 0.0
    for (t0, n0), (t1, n1) in zip(path, path[1:]):
        if t1 <= t0:
            continue
        if t <= t0:
            break
        hi = min(t, t1)
        n_hi = n0 + (n1 - n0) * (hi - t0) / (t1 - t0)
        E += (n0 + n_hi) / 2.0 * (hi - t0)
    return E


def time_at_exposure(path: Path, E: float, N: float) -> float:
    """The t where the path's exposure reaches E (past its end, n = N)."""
    acc = 0.0
    for (t0, n0), (t1, n1) in zip(path, path[1:]):
        if t1 <= t0:
            continue
        seg = (n0 + n1) / 2.0 * (t1 - t0)
        if acc + seg >= E:
            need = E - acc
            slope = (n1 - n0) / (t1 - t0)
            if abs(slope) < 1e-12:
                return t0 + need / n0
            # n0 x + slope x^2 / 2 = need
            x = (-n0 + math.sqrt(n0 * n0 + 2.0 * slope * need)) / slope
            return t0 + x
        acc += seg
    return path[-1][0] + (E - acc) / N


def blast_radius_path(path: Path, risk: Risk, N: float, delay: float = 0.0) -> float:
    """B = int n(t + d) f(E(t)) n(t) dt + N S(E_end), by 8-point
    Gauss-Legendre on every piece where both n(t) and n(t + d) are linear."""
    cuts = sorted({p[0] for p in path} | {p[0] - delay for p in path if p[0] - delay > 0})
    end = path[-1][0]
    cuts = [c for c in cuts if 0.0 <= c <= end]
    out = 0.0
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 1e-12:
            continue
        half = (b - a) / 2.0
        mid = (a + b) / 2.0
        for x, w in _GL:
            t = mid + half * x
            n = _n_at(path, t, N)
            out += w * half * _n_at(path, t + delay, N) * density(path_exposure(path, t), risk) * n
    return out + N * survival(path_exposure(path, end), risk)


# --- The continuous optimum ---------------------------------------------------

def optimal_continuous(N: float, D: float, risk: Risk) -> dict[str, float]:
    """Minimise B over increasing n(E) for a fixed duration D. Pointwise
    stationarity of n f + mu/n gives n*(E) = sqrt(mu / f(E)).

    Known hazard: n*(E) = c e^{lam E/2}, x = e^{lam E_D/2} = 1 + N lam D/2,
    c = N/x, B* = N (2x - 1)/x^2. Gamma prior: n*(E) = c y^{(a+1)/2},
    y = 1 + E/b, with the end y_D found by bisection on the duration."""
    if risk.shape is None:
        lam = risk.hazard
        x = 1.0 + N * lam * D / 2.0
        c = N / x
        return {"n0": c, "E_end": 2.0 / lam * math.log(x), "B": N * (2.0 * x - 1.0) / (x * x), "c": c}
    a = risk.shape
    b = a / risk.hazard
    g = (a + 1.0) / 2.0

    def duration(y: float) -> float:
        c = N / y ** g
        integral = math.log(y) if abs(a - 1.0) < 1e-12 else (1.0 - y ** (1.0 - g)) / (g - 1.0)
        return b / c * integral

    lo, hi = 1.0, 2.0
    while duration(hi) < D:
        hi *= 2.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if duration(mid) < D:
            lo = mid
        else:
            hi = mid
    y = (lo + hi) / 2.0
    c = N / y ** g
    # B = int_0^{E_D} n f dE + N S(E_D) = c a int_1^y u^{-g} du + N y^-a
    integral = math.log(y) if abs(g - 1.0) < 1e-12 else (1.0 - y ** (1.0 - g)) / (g - 1.0)
    return {"n0": c, "E_end": b * (y - 1.0), "B": c * a * integral + N * y ** (-a), "c": c}


def optimal_n_of_t(N: float, D: float, risk: Risk, t: float) -> float:
    """The known-hazard optimum in time: n*(t) = c / (1 - c lam t / 2)."""
    opt = optimal_continuous(N, D, Risk(risk.hazard, None, risk.p_bad))
    c = opt["c"]
    return min(N, c / (1.0 - c * risk.hazard * t / 2.0))


def known_plan_in_world(N: float, D: float, hazard: float, world: Risk, steps: int = 4000) -> float:
    """B of the known-hazard optimum n(E) = c e^{lam E/2} when the true
    exposure-to-symptom law is ``world`` (a Gamma prior with the same mean)."""
    opt = optimal_continuous(N, D, Risk(hazard))
    c, E_D = opt["c"], opt["E_end"]
    h = E_D / steps
    out = 0.0
    for i in range(steps):
        mid = (i + 0.5) * h
        for x, w in _GL:
            E = mid + h / 2.0 * x
            out += w * h / 2.0 * c * math.exp(hazard * E / 2.0) * density(E, world)
    return out + N * survival(E_D, world)


def constant_rate_path(N: float, D: float) -> Path:
    return [(0.0, 0.0), (D, float(N))]


# --- Discrete optimum ------------------------------------------------------------

def _plan_B(plan, risk, N, rate, delay):
    return blast_radius_path(plan_path(plan, N, rate), risk, N, delay)


def optimal_stages(N: int, D: float, K: int, risk: Risk, rate: float | None = None,
                   delay: float = 0.0, sweeps: int = 24) -> dict:
    """A K-stage plan ``[(cumulative nodes, soak days)]`` over duration D.

    Start: the continuous known-hazard optimum sampled at K equally spaced
    stage starts (rounded up). Then a fixed number of deterministic sweeps
    of coordinate descent on the integer stage sizes and a golden-section
    search moving soak time between neighbouring stages; a move is kept
    only if it lowers B, so the result is never worse than the start.

    ``rate`` (nodes/day, the patching budget) makes each step take
    ``(new nodes)/rate`` days inside D; if D cannot hold the patching at
    all, the plan is the constant rate at full speed."""
    if rate and D <= N / rate + 1e-9:
        path = constant_rate_path(N, N / rate)
        return {"plan": [], "path": path, "B": blast_radius_path(path, risk, N, delay),
                "B_start": None, "duration": N / rate, "budget_bound": True}
    ramp_total = N / rate if rate else 0.0
    soak_total = D - ramp_total
    # Sample the instant-patching optimum over the soak time at the stage starts.
    plan = []
    prev = 0
    for k in range(K):
        t = k * soak_total / K
        n = max(prev + 1, math.ceil(optimal_n_of_t(N, soak_total, risk, t) - 1e-9))
        n = min(n, N - (K - k))
        plan.append([n, soak_total / K])
        prev = n

    def score(p):
        return _plan_B([tuple(s) for s in p], risk, N, rate, delay)

    best = score(plan)
    start = best
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    for _ in range(sweeps):
        improved = False
        for k in range(K):
            lo_n = plan[k - 1][0] + 1 if k > 0 else 1
            hi_n = plan[k + 1][0] - 1 if k + 1 < K else N - 1
            for step in (max(1, plan[k][0] // 4), max(1, plan[k][0] // 16), 1):
                for sgn in (-1, 1):
                    cand = plan[k][0] + sgn * step
                    if lo_n <= cand <= hi_n:
                        old = plan[k][0]
                        plan[k][0] = cand
                        s = score(plan)
                        if s < best - 1e-12:
                            best, improved = s, True
                        else:
                            plan[k][0] = old
        for k in range(K - 1):
            total = plan[k][1] + plan[k + 1][1]

            def f(x, k=k, total=total):
                plan[k][1], plan[k + 1][1] = x, total - x
                return score(plan)

            old = (plan[k][1], plan[k + 1][1])
            lo, hi = 0.0, total
            x1, x2 = hi - gr * (hi - lo), lo + gr * (hi - lo)
            f1, f2 = f(x1), f(x2)
            for _ in range(30):
                if f1 < f2:
                    hi, x2, f2 = x2, x1, f1
                    x1 = hi - gr * (hi - lo)
                    f1 = f(x1)
                else:
                    lo, x1, f1 = x1, x2, f2
                    x2 = lo + gr * (hi - lo)
                    f2 = f(x2)
            x = (lo + hi) / 2.0
            s = f(x)
            if s < best - 1e-12:
                best, improved = s, True
            else:
                plan[k][1], plan[k + 1][1] = old
        if not improved:
            break
    final = [(int(n), T) for n, T in plan]
    return {"plan": final, "path": plan_path(final, N, rate), "B": best, "B_start": start,
            "duration": D, "budget_bound": False}
