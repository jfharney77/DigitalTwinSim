"""Durability arithmetic: mean time to data loss, and the odds of losing data.

Pure (``math`` only), so the engine may import it and the static build can
run it in the browser. The derivation, the sources for each input and the
list of what this model leaves out are in ``PhysicsME5/MODEL.md``; read that
before changing a rate here.

The model is a continuous-time Markov chain over one protection group:

* **Parity (RAID 5, RAID 6, any k+m group).** State ``i`` is the number of
  members currently missing, ``0..f`` where ``f`` is the number the group
  tolerates. A member fails at rate ``lam``, so state ``i`` moves to ``i+1``
  at ``(n-i)*lam`` (times ``stress`` once a member is already out). One
  rebuild runs at a time, as in this engine, so state ``i`` moves back to
  ``i-1`` at ``mu``. A failure in state ``f`` is data loss.
* **Mirrors (RAID 1, RAID 10).** State ``k`` is the number of pairs running
  on one drive. A whole pair degrades at ``2*(pairs-k)*lam``; the partner of
  an already degraded pair fails at ``k*lam`` and that is data loss.
* **Unreadable sectors.** A rebuild that runs with no redundancy left (state
  ``f`` for parity, every mirror rebuild) must read every bit it needs
  without one unrecoverable read error. With probability ``p_ure`` it does
  not, and the completion of that rebuild is counted as data loss instead of
  a return to the state below.

``absorb`` solves any such chain for the mean time to absorption and the
split between the absorbing states. It is a state-elimination method that
only ever adds, multiplies and divides positive numbers, so it stays exact
to rounding when the answer is 10^12 hours and the rates differ by eight
orders of magnitude. (A textbook linear solve subtracts nearly equal numbers
there.)
"""

from __future__ import annotations

import math

HOURS_PER_YEAR = 8760.0

LOSS_FAILURE = "loss:failure"
LOSS_URE = "loss:ure"


# --- Inputs -----------------------------------------------------------------

def failure_rate_per_hour(afr: float) -> float:
    """Constant hazard that gives an annualized failure rate of ``afr``.

    AFR is the fraction of drives that fail in a year, so with a constant
    hazard ``lam``, ``afr = 1 - exp(-8760*lam)``.
    """
    if not 0.0 <= afr < 1.0:
        raise ValueError(f"AFR must be in [0, 1), got {afr}")
    return -math.log1p(-afr) / HOURS_PER_YEAR


def ure_probability(bits_read: float, bits_per_error: float) -> float:
    """Chance of at least one unrecoverable read error in ``bits_read``.

    A drive specified at one error per ``bits_per_error`` bits read fails
    each bit independently with probability ``1/bits_per_error``; the chance
    that all ``bits_read`` succeed is ``(1 - 1/B)^bits``, which for any real
    B is ``exp(-bits/B)`` to twelve digits.
    """
    if bits_read <= 0.0 or bits_per_error <= 0.0 or math.isinf(bits_per_error):
        return 0.0
    return -math.expm1(-bits_read / bits_per_error)


def loss_probability(years: float, mttdl_years: float) -> float:
    """``1 - exp(-t/MTTDL)``: the chance of data loss within ``years``.

    Exact if the time to loss is exponential. It nearly is whenever a
    rebuild is short beside the time between failures, which is every case
    this app can build (MODEL.md, "From MTTDL to a probability").
    """
    if mttdl_years <= 0.0:
        return 1.0
    if math.isinf(mttdl_years):
        return 0.0
    return -math.expm1(-years / mttdl_years)


# --- The chains ---------------------------------------------------------------

Rates = dict[object, dict[object, float]]


def parity_chain(
    n: int, tolerance: int, lam: float, mu: float,
    p_ure: float = 0.0, stress: float = 1.0,
) -> Rates:
    """Transition rates for ``n`` members that tolerate ``tolerance`` missing.

    RAID 5 is ``tolerance=1``, RAID 6 is ``tolerance=2``, a k+m erasure-coded
    group is ``n=k+m, tolerance=m``.
    """
    if n < 1 or tolerance < 0 or tolerance >= n:
        raise ValueError(f"need 0 <= tolerance < n, got n={n} tolerance={tolerance}")
    rates: Rates = {}
    for i in range(tolerance + 1):
        out: dict[object, float] = {}
        fail = (n - i) * lam * (stress if i >= 1 else 1.0)
        out[i + 1 if i < tolerance else LOSS_FAILURE] = fail
        if i >= 1:
            p = p_ure if i == tolerance else 0.0
            if p < 1.0:
                out[i - 1] = mu * (1.0 - p)
            if p > 0.0:
                out[LOSS_URE] = mu * p
        rates[i] = out
    return rates


def mirror_chain(
    pairs: int, lam: float, mu: float,
    p_ure: float = 0.0, stress: float = 1.0,
) -> Rates:
    """Transition rates for ``pairs`` two-way mirrors (RAID 1 is one pair)."""
    if pairs < 1:
        raise ValueError(f"need at least one pair, got {pairs}")
    rates: Rates = {}
    for k in range(pairs + 1):
        out: dict[object, float] = {}
        s = stress if k >= 1 else 1.0
        if k < pairs:
            out[k + 1] = 2 * (pairs - k) * lam * s
        if k >= 1:
            out[LOSS_FAILURE] = k * lam * s
            if p_ure < 1.0:
                out[k - 1] = mu * (1.0 - p_ure)
            if p_ure > 0.0:
                out[LOSS_URE] = mu * p_ure
        rates[k] = out
    return rates


def absorb(rates: Rates, start: object = 0) -> tuple[float, dict[object, float]]:
    """Mean time to absorption from ``start``, and where the chain absorbs.

    ``rates[s][t]`` is the rate from transient state ``s`` to state ``t``;
    any ``t`` that is not a key of ``rates`` is absorbing. Returns the mean
    time and ``{absorbing state: probability}``.

    Method: turn each state into (mean holding time, jump probabilities),
    then remove the transient states other than ``start`` one at a time.
    Removing ``k`` reroutes every path ``i -> k -> j`` to ``i -> j`` and
    adds the time spent in ``k`` to ``i``'s holding time; a path
    ``i -> k -> i`` is a self-loop, removed by dividing by the probability
    of not looping, which is computed as a sum of the other probabilities
    and never as ``1 - loop``. Nothing is ever subtracted.
    """
    hold: dict[object, float] = {}
    jump: dict[object, dict[object, float]] = {}
    for s, out in rates.items():
        live = {t: r for t, r in out.items() if r > 0.0 and t != s}
        total = math.fsum(live.values())
        if total <= 0.0:
            # A transient state nothing leaves: the chain never absorbs.
            hold[s] = math.inf
            jump[s] = {}
        else:
            hold[s] = 1.0 / total
            jump[s] = {t: r / total for t, r in live.items()}
    if start not in jump:
        raise ValueError(f"start state {start!r} is not a transient state")

    for k in [s for s in jump if s != start]:
        out_k = jump.pop(k)
        hold_k = hold.pop(k)
        for i, out_i in jump.items():
            via = out_i.pop(k, 0.0)
            if via <= 0.0:
                continue
            if math.isinf(hold_k):
                hold[i] = math.inf
                continue
            hold[i] += via * hold_k
            for j, p in out_k.items():
                if j != i:
                    out_i[j] = out_i.get(j, 0.0) + via * p
            stay = math.fsum(out_i.values())     # 1 - P(i -> k -> i), by addition
            if stay <= 0.0:
                hold[i] = math.inf
                continue
            hold[i] /= stay
            for j in out_i:
                out_i[j] /= stay
    return hold[start], dict(jump[start])


# --- Closed forms, kept for the tests and the derivation -----------------------

def birth_death_time(births: list[float], deaths: list[float]) -> float:
    """Mean time for a birth-death chain to climb from 0 past its last state.

    ``births[i]`` is the rate ``i -> i+1`` (the last one is absorption) and
    ``deaths[i]`` is the rate ``i -> i-1`` (``deaths[0]`` is unused). The
    standard result: ``sum_k sum_{j<=k} (1/b_j) * prod_{i=j+1..k} d_i/b_i``.
    """
    total = 0.0
    for k in range(len(births)):
        for j in range(k + 1):
            term = 1.0 / births[j]
            for i in range(j + 1, k + 1):
                term *= deaths[i] / births[i]
            total += term
    return total


def raid5_mttdl_exact(n: int, lam: float, mu: float) -> float:
    """((2n-1)*lam + mu) / (n*(n-1)*lam^2): the canonical single-parity form."""
    return ((2 * n - 1) * lam + mu) / (n * (n - 1) * lam * lam)


def raid5_mttdl_approx(n: int, lam: float, mu: float) -> float:
    """mu / (n*(n-1)*lam^2): the same, for rebuilds much shorter than lifetimes."""
    return mu / (n * (n - 1) * lam * lam)


def raid6_mttdl_approx(n: int, lam: float, mu: float) -> float:
    """mu^2 / (n*(n-1)*(n-2)*lam^3): the usual dual-parity shortcut."""
    return mu * mu / (n * (n - 1) * (n - 2) * lam ** 3)


def raid5_mttdl_with_ure(n: int, lam: float, mu: float, p: float, stress: float = 1.0) -> float:
    """(b0 + b1 + mu) / (b0 * (b1 + mu*p)), b0 = n*lam, b1 = (n-1)*lam*stress.

    Derived in MODEL.md by solving the two-state chain by hand.
    """
    b0 = n * lam
    b1 = (n - 1) * lam * stress
    return (b0 + b1 + mu) / (b0 * (b1 + mu * p))


# --- One group, summarised -----------------------------------------------------

def group_durability(
    *, raid_level: str, members: int, drive_tb: float,
    afr: float, bits_per_error: float, repair_hours: float,
    stress: float = 1.0,
) -> dict[str, float | str] | None:
    """MTTDL and the loss split for one RAID group, or None if it cannot be built.

    ``members`` is the group size without spares. ``repair_hours`` is the
    mean time from a failure to redundancy restored (any wait for a drive
    plus the rebuild). Returned times are in years.
    """
    lam = failure_rate_per_hour(afr)
    if lam <= 0.0 or repair_hours <= 0.0:
        return None
    mu = 1.0 / repair_hours
    drive_bits = drive_tb * 1e12 * 8.0
    if raid_level in ("1", "10"):
        pairs = members // 2
        if pairs < 1 or members % 2:
            return None
        drives_read = 1
        p_ure = ure_probability(drives_read * drive_bits, bits_per_error)
        build = lambda p, s: mirror_chain(pairs, lam, mu, p, s)  # noqa: E731
    else:
        tolerance = {"5": 1, "6": 2}[raid_level]
        if members < tolerance + 2:
            return None
        drives_read = members - tolerance
        p_ure = ure_probability(drives_read * drive_bits, bits_per_error)
        build = lambda p, s: parity_chain(members, tolerance, lam, mu, p, s)  # noqa: E731

    hours, split = absorb(build(p_ure, 1.0))
    hours_no_ure, _ = absorb(build(0.0, 1.0))
    hours_stressed, _ = absorb(build(p_ure, stress))
    share_ure = split.get(LOSS_URE, 0.0)
    return {
        "mttdl_years": hours / HOURS_PER_YEAR,
        "mttdl_years_no_ure": hours_no_ure / HOURS_PER_YEAR,
        "mttdl_years_correlated": hours_stressed / HOURS_PER_YEAR,
        "p_ure_per_rebuild": p_ure,
        "ure_share": share_ure,
        "drives_read": float(drives_read),
        "dominant": "ure" if share_ure > 0.5 else "failure",
    }
