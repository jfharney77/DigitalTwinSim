"""The rack manifold as a hydraulic network (DCI-068). Pure.

Until DCI-068 the twin carried the rack's coolant as one stream: every tray
bank saw the loop flow divided evenly. Real loops are networks. Coolant
leaves the CDU into a supply header, splits into the banks through
quick-disconnects and cold plates, and recombines in a return header. This
module solves that network:

* **Branch** ``i`` (quick-disconnect pair, hoses, cold plates, optional
  balancing orifice): ``Δp_i = K_i·Q_i·|Q_i|``.
* **Header segment** between adjacent taps carrying flow ``S``:
  ``Δp = (f·ℓ/D + K_tee)·ρ/(2A²)·S·|S|``, Darcy ``f`` from Blasius
  (``0.316·Re^−0.25``) at the segment's own Reynolds number, held at its
  ``Re = 4000`` value below that (a friction-only, turbulent first cut:
  no momentum recovery in the tees, see ``spec_manifold.md``).
* **Direct return** (U): supply and return both at the bottom; the far
  (top) bank has the longest path. **Reverse return** (Z): return leaves at
  the top, every path is the same length, and the worst bank is in the
  middle.
* One **closure**: a fixed total flow (the CDU's flow control), a fixed
  differential pressure, or a set of identical pumps on their curves.

Unknowns ``Q_0 … Q_{N−1}`` and ``Δ = p_in − p_out``; ``N + 1`` equations,
solved by damped Newton–Raphson with an analytic Jacobian. The system is the
stationarity condition of a strictly convex "content" function, so the
solution is unique and the damped iteration converges from the equal split
(``spec_manifold.md`` section 2 writes the argument out;
``tests/test_manifold.py`` checks it on random networks).

Units inside this module are SI (m³/s, Pa, m, kg/m³, m²/s). The engine
passes plain numbers in and reads plain numbers out: the module is not part
of the units check, and it imports only ``math``, ``typing`` and the shared
fluid table.
"""

from __future__ import annotations

import math
from typing import Literal, NamedTuple, Sequence

from twinkit import fluids

Layout = Literal["direct", "reverse"]
Closure = Literal["flow", "dp", "curve"]

#: Below this Reynolds number the friction factor is held at its value here.
#: Blasius is a turbulent smooth-pipe fit; a laminar 64/Re would put a jump
#: into the solver's residuals for segments carrying a trickle. Every header
#: segment of the twin's own presets runs above it.
RE_TURBULENT = 4000.0
LPM = 1.0 / 60000.0          # m³/s in one L/min
KPA = 1000.0                 # Pa in one kPa


class ManifoldError(ValueError):
    """The network solve did not converge (raised loudly, never hidden)."""


class Header(NamedTuple):
    """One header (supply and return are identical) and the fluid in it."""

    d_m: float                 # inner diameter, m
    pitch_m: float             # distance between adjacent taps, m
    k_tee: float               # run-through tee loss coefficient, —
    rho: float                 # kg/m³
    nu: float                  # kinematic viscosity, m²/s
    #: "blasius" evaluates f at each segment's own Reynolds number;
    #: "fixed" uses ``f_fixed`` everywhere (the spec's worked tables).
    friction: Literal["blasius", "fixed"] = "blasius"
    f_fixed: float = 0.0
    #: Multiplies every segment's loss. 0 gives a frictionless header (the
    #: one-stream limit the engine is pinned to).
    scale: float = 1.0


class PumpSet(NamedTuple):
    """``k`` identical pumps in parallel at speed fraction ``speed``.

    One pump's curve is ``H = H₀ − a·Q_pump²``; ``k`` of them in parallel
    share the flow, ``H = s²·H₀ − a·(Q/k)²`` (affinity: head goes with the
    speed squared). ``k_feed`` is the CDU's own piping, strainer and the
    exchanger's coolant side, in series with the manifold."""

    h0_pa: float
    a_pa_s2_m6: float
    k: int
    speed: float = 1.0
    k_feed: float = 0.0

    def head(self, q: float) -> float:
        return (self.speed ** 2 * self.h0_pa
                - self.a_pa_s2_m6 * (q / self.k) ** 2
                - self.k_feed * q * abs(q))

    def dhead(self, q: float) -> float:
        return (-2.0 * self.a_pa_s2_m6 * q / self.k ** 2
                - 2.0 * self.k_feed * abs(q))


class Network(NamedTuple):
    layout: Layout
    header: Header
    #: Branch resistance K_i (Pa per (m³/s)²), orifice included.
    k_branch: tuple[float, ...]


class Solution(NamedTuple):
    q: tuple[float, ...]       # m³/s, per branch, bottom tap first
    dp: float                  # Pa, p_in − p_out of the manifold
    iterations: int
    residual_pa: float         # largest branch residual at the answer
    #: Pressure drop from the inlet to each tap along the supply header and
    #: from each tap to the outlet along the return header, Pa.
    supply_loss: tuple[float, ...]
    return_loss: tuple[float, ...]

    @property
    def total(self) -> float:
        return math.fsum(self.q)


# --- Fluid -------------------------------------------------------------------

def coolant(t_c: float) -> tuple[float, float]:
    """(ρ kg/m³, ν m²/s) of the rack coolant at ``t_c`` °C, from the shared
    table (Dow's 30 % propylene glycol, ``twinkit.fluids``). Viscosity is
    the table's own column, interpolated in its logarithm."""
    lo, hi = fluids.t_range(fluids.DOWFROST_30V)
    t = min(max(t_c, lo), hi)
    rho = fluids.rho(fluids.DOWFROST_30V, t)
    mu = fluids.mu(fluids.DOWFROST_30V, t) / 1000.0      # mPa·s → Pa·s
    return rho, mu / rho


# --- Header segments -----------------------------------------------------------

def area(d_m: float) -> float:
    return math.pi * d_m * d_m / 4.0


def blasius(re: float) -> float:
    """Darcy friction factor, smooth turbulent pipe (held below 4000)."""
    return 0.316 * max(re, RE_TURBULENT) ** -0.25


def reynolds(h: Header, s: float) -> float:
    return abs(s) / area(h.d_m) * h.d_m / h.nu


def segment(h: Header, s: float) -> tuple[float, float]:
    """(Δp in Pa, dΔp/dS) for one header segment carrying ``s`` m³/s."""
    if h.scale == 0.0 or s == 0.0:
        return 0.0, 0.0
    c = h.rho / (2.0 * area(h.d_m) ** 2)
    ld = h.pitch_m / h.d_m
    mag = abs(s)
    sign = 1.0 if s > 0 else -1.0
    tee = h.k_tee * c * mag * mag
    if h.friction == "fixed":
        fric = h.f_fixed * ld * c * mag * mag
        dfric = 2.0 * fric / mag
    else:
        re = reynolds(h, s)
        f = blasius(re)
        fric = f * ld * c * mag * mag
        # f ∝ S^−0.25 above the floor, so the friction term goes as S^1.75.
        dfric = (1.75 if re > RE_TURBULENT else 2.0) * fric / mag
    dp = h.scale * (fric + tee) * sign
    return dp, h.scale * (dfric + 2.0 * tee / mag)


def header_k(h: Header, s_ref: float) -> float:
    """k_h, Pa per (m³/s)², of one segment at the reference flow ``s_ref``:
    the coefficient the closed forms use (Δp = k_h·S²)."""
    dp, _ = segment(h, s_ref)
    return dp / (s_ref * s_ref) if s_ref else 0.0


# --- The network ------------------------------------------------------------------

def _losses(net: Network, q: Sequence[float]) -> tuple[list[float], list[float],
                                                     list[float], list[float]]:
    """Supply and return losses to each tap, and the segment derivatives.

    Supply segment ``j`` (inlet to tap 0 for j = 0, tap j−1 to tap j after)
    carries ``S_j = Σ_{m≥j} Q_m``. Direct return mirrors it. Reverse return:
    segment ``j`` (tap j up to tap j+1, the last one up to the outlet)
    carries ``C_j = Σ_{m≤j} Q_m``."""
    n = len(q)
    s_seg = [0.0] * n
    acc = 0.0
    for j in range(n - 1, -1, -1):
        acc += q[j]
        s_seg[j] = acc
    sup_dp, sup_d = zip(*(segment(net.header, s) for s in s_seg)) if n else ((), ())
    supply = []
    run = 0.0
    for j in range(n):
        run += sup_dp[j]
        supply.append(run)
    if net.layout == "direct":
        ret = list(supply)
        ret_d = list(sup_d)
    else:
        c_seg = []
        acc = 0.0
        for j in range(n):
            acc += q[j]
            c_seg.append(acc)
        r_dp, ret_d = zip(*(segment(net.header, c) for c in c_seg)) if n else ((), ())
        ret = [0.0] * n
        run = 0.0
        for j in range(n - 1, -1, -1):
            run += r_dp[j]
            ret[j] = run
        ret_d = list(ret_d)
    return supply, ret, list(sup_d), ret_d


def _gauss(a: list[list[float]], b: list[float]) -> list[float]:
    """Solve a·x = b by Gaussian elimination with partial pivoting."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if m[piv][col] == 0.0:
            raise ManifoldError("singular Jacobian in the manifold solve")
        m[col], m[piv] = m[piv], m[col]
        for r in range(col + 1, n):
            f = m[r][col] / m[col][col]
            if f:
                for c in range(col, n + 1):
                    m[r][c] -= f * m[col][c]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][c] * x[c] for c in range(r + 1, n))) / m[r][r]
    return x


def _residuals(net: Network, q: Sequence[float], dp: float, closure: Closure,
               target: float, pump: PumpSet | None,
               ) -> tuple[list[float], list[float], list[float],
                          list[float], list[float]]:
    supply, ret, sd, rd = _losses(net, q)
    f = [dp - supply[i] - ret[i] - net.k_branch[i] * q[i] * abs(q[i])
         for i in range(len(q))]
    total = math.fsum(q)
    if closure == "flow":
        f.append(total - target)
    elif closure == "dp":
        f.append(dp - target)
    else:
        assert pump is not None
        f.append(dp - pump.head(total))
    return f, supply, ret, sd, rd


def solve(net: Network, closure: Closure = "flow", *, target: float = 0.0,
          pump: PumpSet | None = None, start: Sequence[float] | None = None,
          tol_pa: float = 1e-6, max_iter: int = 50) -> Solution:
    """Solve the network. ``target`` is the total flow (m³/s) for the
    ``flow`` closure or the differential pressure (Pa) for ``dp``; the
    ``curve`` closure takes ``pump``. ``start`` warm-starts the flows.

    Raises ``ManifoldError`` if the largest residual is not under
    ``max(tol_pa, 1 Pa)`` after ``max_iter`` iterations."""
    n = len(net.k_branch)
    if n == 0:
        return Solution((), 0.0, 0, 0.0, (), ())
    if any(k <= 0 for k in net.k_branch):
        raise ManifoldError("every branch needs a positive resistance")
    if closure == "flow" and target <= 0.0:
        return Solution(tuple([0.0] * n), 0.0, 0, 0.0,
                        tuple([0.0] * n), tuple([0.0] * n))
    if closure == "curve" and (pump is None or pump.speed <= 0 or pump.k <= 0):
        return Solution(tuple([0.0] * n), 0.0, 0, 0.0,
                        tuple([0.0] * n), tuple([0.0] * n))

    # Start: the equal split (or the warm start) at a guessed total.
    if start is not None and len(start) == n and all(x > 0 for x in start):
        q = list(start)
        if closure == "flow":
            scale = target / math.fsum(q)
            q = [x * scale for x in q]
    else:
        if closure == "flow":
            tot = target
        elif closure == "dp":
            kbar = n * n / sum(1.0 / math.sqrt(k) for k in net.k_branch) ** 2
            tot = math.sqrt(max(target, 0.0) / kbar) if target > 0 else 0.0
        else:
            kbar = n * n / sum(1.0 / math.sqrt(k) for k in net.k_branch) ** 2
            p = pump
            assert p is not None
            tot = math.sqrt(p.speed ** 2 * p.h0_pa
                            / (kbar + p.a_pa_s2_m6 / p.k ** 2 + p.k_feed))
        if tot <= 0:
            return Solution(tuple([0.0] * n), 0.0, 0, 0.0,
                            tuple([0.0] * n), tuple([0.0] * n))
        w = [1.0 / math.sqrt(k) for k in net.k_branch]
        sw = sum(w)
        q = [tot * x / sw for x in w]
    supply, ret, _, _ = _losses(net, q)
    dp = (sum(supply[i] + ret[i] + net.k_branch[i] * q[i] * q[i]
              for i in range(n)) / n)

    # The closure row's scale, so that the merit function weighs it in Pa.
    kq = 2.0 * sum(net.k_branch) / n * (math.fsum(q) / n)
    c_scale = kq if closure == "flow" else 1.0

    def merit(fv: list[float]) -> float:
        return max(max(abs(x) for x in fv[:n]), abs(fv[n]) * c_scale)

    fv, supply, ret, sd, rd = _residuals(net, q, dp, closure, target, pump)
    it = 0
    while merit(fv) > tol_pa and it < max_iter:
        it += 1
        # Jacobian.
        jac = [[0.0] * (n + 1) for _ in range(n + 1)]
        for i in range(n):
            for m in range(n):
                # Supply: segments j ≤ min(i, m) carry Q_m and lie on i's path.
                d = sum(sd[j] for j in range(min(i, m) + 1))
                if net.layout == "direct":
                    d *= 2.0
                else:
                    d += sum(rd[j] for j in range(max(i, m), n))
                jac[i][m] = -d
            jac[i][i] -= 2.0 * net.k_branch[i] * abs(q[i])
            jac[i][n] = 1.0
        if closure == "flow":
            jac[n] = [1.0] * n + [0.0]
        elif closure == "dp":
            jac[n] = [0.0] * n + [1.0]
        else:
            assert pump is not None
            g = -pump.dhead(math.fsum(q))
            jac[n] = [g] * n + [1.0]
        step = _gauss(jac, [-x for x in fv])
        lam = 1.0
        m0 = merit(fv)
        while True:
            q_try = [max(q[i] + lam * step[i], 1e-12 * (abs(q[i]) + 1e-12))
                     for i in range(n)]
            dp_try = dp + lam * step[n]
            f_try, s_t, r_t, sd_t, rd_t = _residuals(net, q_try, dp_try,
                                                     closure, target, pump)
            if merit(f_try) < (1.0 - 1e-4 * lam) * m0 or lam < 1e-6:
                break
            lam *= 0.5
        q, dp, fv, supply, ret, sd, rd = q_try, dp_try, f_try, s_t, r_t, sd_t, rd_t
    res = merit(fv)
    if res > max(tol_pa, 1.0):
        raise ManifoldError(
            f"manifold solve left {res:.3g} Pa after {it} iterations")
    return Solution(tuple(q), dp, it, res, tuple(supply), tuple(ret))


# --- Balancing ---------------------------------------------------------------------

def orifices_for_equal_split(net: Network, q_bank: float) -> tuple[list[float], float]:
    """Balancing-orifice resistances that give every branch ``q_bank``.

    At the equal split the header flows are known, so the drive each tap
    sees, ``A_i`` (supply loss to the tap plus return loss from it), is
    known. Every branch gets ``Δ* − A_i = (K_b,i + K_o,i)·q²``; the branch
    with the least slack gets no orifice, so
    ``Δ* = max_i (A_i + K_b,i·q²)`` and ``K_o,i = (Δ* − A_i)/q² − K_b,i``.
    (The spec printed ``(Δ* + A_i − K_b q²)/q²`` with
    ``Δ* = K_b q² − min A_i``: the signs are reversed there, and with them
    the far bank would get the largest orifice. ``spec_manifold.md``.)"""
    n = len(net.k_branch)
    q_bank = float(q_bank)
    supply, ret, _, _ = _losses(net, [q_bank] * n)
    need = [supply[i] + ret[i] + net.k_branch[i] * q_bank ** 2 for i in range(n)]
    star = max(need)
    return [(star - need[i]) / q_bank ** 2 for i in range(n)], star


# --- Closed forms the tests pin ---------------------------------------------------

def tap_loss_sums(layout: Layout, n: int) -> list[float]:
    """``A_i / (k_h·q²)`` at the equal split, both headers, exact sums."""
    sup = []
    run = 0
    for j in range(n):
        run += (n - j) ** 2
        sup.append(run)
    if layout == "direct":
        return [2.0 * s for s in sup]
    ret = [0] * n
    run = 0
    for j in range(n - 1, -1, -1):
        run += (j + 1) ** 2
        ret[j] = run
    return [float(sup[i] + ret[i]) for i in range(n)]


def sum_squares(n: int) -> float:
    return n * (n + 1) * (2 * n + 1) / 6.0


def epsilon(k_h: float, k_b: float, n: int) -> float:
    """Header-to-branch ratio: one header's total loss at the equal split
    over the branch loss, ``k_h·Σm²/K_b``."""
    return k_h * sum_squares(n) / k_b


def discrete_coefficient(layout: Layout, n: int) -> float:
    """Linear theory: ``1 − Q_min/q ≈ coefficient × ε``, exact sums."""
    a = tap_loss_sums(layout, n)
    return (max(a) - sum(a) / n) / (2.0 * sum_squares(n))


def continuum_coefficient(layout: Layout) -> float:
    """The many-bank limit: ¼ for direct return, ⅛ for reverse return."""
    return 0.25 if layout == "direct" else 0.125


def worst_tap(layout: Layout, n: int) -> int:
    """Where linear theory puts the starved bank: the top for direct
    return, the middle for reverse return (the lower middle on a tie)."""
    a = tap_loss_sums(layout, n)
    return max(range(n), key=lambda i: (a[i], -i))


def fouled_branch_split(n: int, m: float) -> tuple[float, float]:
    """(others, fouled) as fractions of the mean flow when one of ``n``
    equal branches has its resistance multiplied by ``m`` under flow
    control and the headers are frictionless: all share one Δ, so the
    fouled branch carries ``1/√m`` of an other's flow."""
    other = n / (n - 1 + 1.0 / math.sqrt(m))
    return other, other / math.sqrt(m)


def parallel_pump_ratio(k: float, r: float) -> float:
    """``Q(k)/Q(1)`` for ``k`` identical pumps ``H = H₀ − a(Q/k)²`` on a
    closed loop ``H = b·Q²`` with ``r = a/b``: ``√((1 + r)/(1 + r/k²))``."""
    return math.sqrt((1.0 + r) / (1.0 + r / (k * k)))


def ratio_matching_power_law(exponent: float, k: float = 2.0) -> float:
    """The ``r = a/b`` at which the pump-curve ratio equals ``k^exponent``
    at ``k`` pumps (3.80 for the twin's 0.65 at two pumps)."""
    big = k ** (2.0 * exponent)
    return (big - 1.0) / (1.0 - big / (k * k))


def pump_for(q1: float, b: float, r: float, k_feed: float = 0.0) -> tuple[float, float]:
    """(H₀, a) of a pump that alone delivers ``q1`` into ``H = b·Q²`` and
    has ``a = r·b``; ``k_feed`` is part of ``b``."""
    a = r * (b + k_feed)
    return (b + k_feed + a) * q1 * q1, a


# --- The twin's own rig ------------------------------------------------------------
# The engine calls these with plain numbers (or dimensionless quantities,
# which ``float`` here turns into plain numbers) and gets plain numbers back.

class Rig(NamedTuple):
    """Everything about the manifold that does not change tick to tick."""

    layout: Layout
    header_d_m: float
    pitch_m: float
    k_tee: float
    header_scale: float
    k_design: float            # one clean branch, Pa/(m³/s)²
    k_feed: float              # CDU internal path, Pa/(m³/s)²
    pump_ratio: float


def rig(layout: Layout, header_d_mm: float, pitch_m: float, k_tee: float,
        header_scale: float, branch_dp_kpa: float, bank_design_lpm: float,
        feed_dp_kpa: float, feed_ref_lpm: float, pump_ratio: float) -> Rig:
    qd = float(bank_design_lpm) * LPM
    qf = float(feed_ref_lpm) * LPM
    return Rig(layout, float(header_d_mm) / 1000.0, float(pitch_m),
               float(k_tee), float(header_scale),
               float(branch_dp_kpa) * KPA / (qd * qd),
               float(feed_dp_kpa) * KPA / (qf * qf), float(pump_ratio))


def network(r: Rig, n: int, t_c: float, factors: Sequence[float],
            orifices: Sequence[float] | None = None) -> Network:
    rho, nu = coolant(float(t_c))
    h = Header(r.header_d_m, r.pitch_m, r.k_tee, rho, nu, "blasius", 0.0,
               r.header_scale)
    ks = tuple(r.k_design * float(factors[i])
               + (float(orifices[i]) if orifices else 0.0) for i in range(n))
    return Network(r.layout, h, ks)


def pump_set(r: Rig, design: Network, q1_lpm: float, k: int,
             speed: float = 1.0) -> PumpSet:
    """The pump curve, calibrated once on ``design``: one pump alone
    delivers ``q1_lpm`` into the manifold plus the CDU's own path, and its
    droop is ``pump_ratio`` times that system's resistance."""
    q1 = float(q1_lpm) * LPM
    b = solve(design, "flow", target=q1).dp / (q1 * q1)
    h0, a = pump_for(q1, b, r.pump_ratio, r.k_feed)
    return PumpSet(h0, a, k, speed, r.k_feed)


def curve_flow(net: Network, pump: PumpSet, setpoint_lpm: float,
               start: Sequence[float] | None = None) -> tuple[float, float]:
    """(flow in L/min, speed fraction) of speed-controlled pumps holding
    ``setpoint_lpm`` if their full-speed curve can, else the full-speed
    intersection with the network."""
    full = solve(net, "curve", pump=pump._replace(speed=1.0), start=start)
    q_full = full.total
    q_set = float(setpoint_lpm) * LPM
    if q_full <= q_set:
        return q_full / LPM, 1.0 if q_full > 0 else 0.0
    at = solve(net, "flow", target=q_set, start=start)
    need = at.dp + pump.k_feed * q_set * q_set \
        + pump.a_pa_s2_m6 * (q_set / pump.k) ** 2
    return q_set / LPM, math.sqrt(need / pump.h0_pa)


class Split(NamedTuple):
    fractions: tuple[float, ...]   # of the total, per present bank
    dp_kpa: float
    epsilon: float
    q: tuple[float, ...]           # m³/s, for the next warm start


def split(net: Network, total_lpm: float,
          start: Sequence[float] | None = None,
          k_ref: float | None = None) -> Split:
    """The per-bank split of ``total_lpm`` under flow control. ``ε`` is
    stated against ``k_ref`` (a clean branch), else the mean branch."""
    total = float(total_lpm) * LPM
    n = len(net.k_branch)
    if n == 0 or total <= 0:
        return Split(tuple([1.0 / n] * n) if n else (), 0.0, 0.0, ())
    s = solve(net, "flow", target=total, start=start)
    tot = s.total
    kb = k_ref if k_ref else sum(net.k_branch) / n
    eps = epsilon(header_k(net.header, total / 2.0), kb, n)
    return Split(tuple(x / tot for x in s.q), s.dp / KPA, eps, s.q)
