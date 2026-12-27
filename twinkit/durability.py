"""Durability arithmetic: mean time to data loss, and the odds of losing data.

Pure (``math`` only), so an engine may import it and the static build can
run it in the browser (the Pyodide bundle carries ``twinkit/``). Lifted from
``PhysicsME5/backend/app/durability.py`` for DCI-008 on 2026-12-10; the RAID
chains are byte-for-byte what PhysicsME5 served before. The derivation, the
sources for each input and the list of what the model leaves out are in
``PhysicsME5/MODEL.md`` (RAID inside one enclosure) and
``DellPowerScale/MODEL.md`` (erasure coding across nodes); read those before
changing a rate here.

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

* **Erasure coding across nodes (OneFS ``+Nn``, ``+Md:Nn``).** Two failure
  domains. A stripe puts ``u`` of its units on each node it touches, one per
  drive, and carries ``m`` parity units. State ``(a, b)`` is ``a`` nodes and
  ``b`` drives (on other nodes) missing; it costs a stripe at most
  ``u*a + b`` units, and the group survives while that is ``<= m`` (and
  ``b`` is within the policy's stated drive limit). See ``node_chain``.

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


# --- Erasure coding across nodes ------------------------------------------------

LOSS_NODE = "loss:node"
LOSS_DRIVE = "loss:drive"


def node_chain(
    *, nodes: int, drives_per_node: int, units_per_node: int, parity: int,
    lam_node: float, lam_drive: float, mu_node: float, mu_drive: float,
    p_ure_node: float = 0.0, p_ure_drive: float = 0.0,
    drive_limit: int | None = None, stress: float = 1.0,
) -> Rates:
    """Transition rates for a stripe spread over nodes, with two failure domains.

    A node failure costs every stripe ``units_per_node`` units, a drive
    failure costs it one, and ``parity`` units may be lost. State ``(a, b)``
    is ``a`` failed nodes and ``b`` failed drives. Tolerated states satisfy
    ``units_per_node*a + b <= parity`` and ``b <= drive_limit`` (default
    ``parity``; OneFS's ``+3d:1n1d`` states three).

    Assumptions (DellPowerScale/MODEL.md says which way each one leans):

    * Every stripe touches every failed component. Pessimistic for a
      cluster wider than its stripes.
    * Failed drives sit on different nodes, so each costs one unit. Two on
      one node cost ``min(u, 2)``; counting two is pessimistic when ``u=1``.
    * A node failure lands on a node holding a failed drive with probability
      ``b / (nodes - a)``, and that drive then stops counting.
    * One node reprotect and one drive reprotect run at a time, side by side.
    * A reprotect that runs with no parity left (``u*a + b == parity``) meets
      an unreadable sector with probability ``p_ure_node`` or
      ``p_ure_drive``, and that is loss.
    * ``stress`` multiplies every failure rate once anything is down.

    With ``lam_drive = 0`` and ``units_per_node = 1`` this is
    ``parity_chain(nodes, parity, ...)``; with ``lam_node = 0`` it is
    ``parity_chain(nodes*drives_per_node, parity, ...)``. The tests hold it
    to both.
    """
    u, m = units_per_node, parity
    limit = m if drive_limit is None else drive_limit
    if nodes < 1 or drives_per_node < 1 or u < 1 or m < 0 or not 0 <= limit <= m \
            or nodes * drives_per_node <= limit:
        raise ValueError(
            f"bad layout: nodes={nodes} drives_per_node={drives_per_node} "
            f"units_per_node={u} parity={m} drive_limit={limit}")

    def ok(a: int, b: int) -> bool:
        return a < nodes and u * a + b <= m and b <= limit

    rates: Rates = {}
    for a in range(m // u + 1):
        for b in range(limit + 1):
            if not ok(a, b):
                continue
            out: dict[object, float] = {}
            s = stress if a + b >= 1 else 1.0

            def add(t: object, r: float) -> None:
                if r > 0.0:
                    out[t] = out.get(t, 0.0) + r

            up = nodes - a
            with_drive = min(b, up)
            # A node with one of the failed drives in it: that drive's loss
            # is folded into the node's.
            add((a + 1, b - 1) if ok(a + 1, b - 1) else LOSS_NODE,
                with_drive * lam_node * s)
            add((a + 1, b) if ok(a + 1, b) else LOSS_NODE,
                (up - with_drive) * lam_node * s)
            add((a, b + 1) if ok(a, b + 1) else LOSS_DRIVE,
                max(0, up * drives_per_node - b) * lam_drive * s)
            critical = u * a + b == m
            for gone, mu, p, back in (
                (a, mu_node, p_ure_node, (a - 1, b)),
                (b, mu_drive, p_ure_drive, (a, b - 1)),
            ):
                if gone < 1:
                    continue
                p = p if critical else 0.0
                if p < 1.0:
                    add(back, mu * (1.0 - p))
                if p > 0.0:
                    add(LOSS_URE, mu * p)
            rates[(a, b)] = out
    return rates


def cluster_durability(
    *, nodes: int, drives_per_node: int, units_per_node: int, parity: int,
    data_units: int, drive_tb: float, fill: float,
    afr_drive: float, afr_node: float, bits_per_error: float,
    drive_repair_hours: float, node_repair_hours: float,
    drive_limit: int | None = None, stress: float = 1.0,
) -> dict[str, float | str] | None:
    """MTTDL and the loss split for one erasure-coded node pool, or None.

    ``data_units`` is the stripe's data width: a reprotect reads that many
    units for every unit it rebuilds. ``fill`` is the fraction of each drive
    holding data, which is what a reprotect reads. Times are in years.
    """
    lam_d = failure_rate_per_hour(afr_drive)
    lam_n = failure_rate_per_hour(afr_node)
    if (lam_d <= 0.0 and lam_n <= 0.0) or drive_repair_hours <= 0.0 \
            or node_repair_hours <= 0.0 or data_units < 1:
        return None
    drive_bits = drive_tb * 1e12 * 8.0 * fill
    node_bits = drive_bits * drives_per_node
    # A drive holds at most one unit of a stripe; a node holds u of them.
    p_drive = ure_probability(drive_bits * data_units, bits_per_error)
    p_node = ure_probability(node_bits * data_units / units_per_node, bits_per_error)

    def build(pn: float, pd: float, s: float) -> Rates:
        return node_chain(
            nodes=nodes, drives_per_node=drives_per_node,
            units_per_node=units_per_node, parity=parity,
            lam_node=lam_n, lam_drive=lam_d,
            mu_node=1.0 / node_repair_hours, mu_drive=1.0 / drive_repair_hours,
            p_ure_node=pn, p_ure_drive=pd, drive_limit=drive_limit, stress=s)

    start = (0, 0)
    hours, split = absorb(build(p_node, p_drive, 1.0), start)
    hours_no_ure, _ = absorb(build(0.0, 0.0, 1.0), start)
    hours_stressed, _ = absorb(build(p_node, p_drive, stress), start)
    shares = {
        "ure": split.get(LOSS_URE, 0.0),
        "node": split.get(LOSS_NODE, 0.0),
        "drive": split.get(LOSS_DRIVE, 0.0),
    }
    return {
        "mttdl_years": hours / HOURS_PER_YEAR,
        "mttdl_years_no_ure": hours_no_ure / HOURS_PER_YEAR,
        "mttdl_years_correlated": hours_stressed / HOURS_PER_YEAR,
        "p_ure_drive_reprotect": p_drive,
        "p_ure_node_reprotect": p_node,
        "ure_share": shares["ure"],
        "node_share": shares["node"],
        "drive_share": shares["drive"],
        "dominant": max(shares, key=lambda k: shares[k]),
    }


# --- Node outages that end with the node back (DCI-008, 2026-12-26) -------------
#
# ``node_chain`` treats every node failure as permanent: the node's data is
# reprotected onto the others. An outage can also end: a
# node reboots, or a part is swapped, and it comes back with its drives and
# their data. ``node_chain_transient`` adds those outages as a third count, so
# the two kinds can be priced side by side. With no transient outages it is
# ``node_chain`` exactly (the tests hold it to that).


def node_chain_transient(
    *, nodes: int, drives_per_node: int, units_per_node: int, parity: int,
    lam_node: float, lam_transient: float, lam_drive: float,
    mu_node: float, mu_return: float, mu_drive: float,
    p_ure_node: float = 0.0, p_ure_drive: float = 0.0,
    drive_limit: int | None = None, stress: float = 1.0,
    max_out: int | None = None,
) -> Rates:
    """``node_chain`` with a second kind of node outage, one that ends.

    State ``(a, c, b)``: ``a`` nodes failed for good, ``c`` nodes out for a
    while (rebooting, waiting for a part), ``b`` drives failed. Units a
    stripe has lost for good: ``u*a + b``; units it cannot read right now:
    ``u*(a + c) + b``. The rules, and which way each leans:

    * Loss is only ever permanent units beyond parity (``u*a + b > m``, or
      ``b`` beyond the drive limit). A stripe that cannot be read while a
      node is out is unavailable, not lost: when the node returns, so do its
      units.
    * An outage ends at ``mu_return`` per node out, and needs no reprotect.
    * A reprotect runs only while every stripe can still be read
      (``u*(a + c) + b <= m``); otherwise it waits for a node to come back.
    * The URE term applies as in ``node_chain``, only to a reprotect with no
      parity left and nothing temporarily out: a sector that cannot be read
      while a node is out can be rebuilt once it returns.
    * At most ``max_out`` nodes are out at once (default ``m // u + 1``,
      enough to make every stripe unreadable); a further outage while that
      many are out is not modelled. Slightly optimistic, at order
      ``(lam_transient / mu_return)^(max_out + 1)``.
    * A node that is out still ages: its drives can fail, and it can turn
      out to be lost for good (``(a, c, b) -> (a+1, c-1, b)``). A drive that
      fails on a node already out is counted once more against parity,
      which is pessimistic.
    * ``stress`` multiplies every failure rate once anything is down.
    """
    u, m = units_per_node, parity
    limit = m if drive_limit is None else drive_limit
    if nodes < 1 or drives_per_node < 1 or u < 1 or m < 0 or not 0 <= limit <= m \
            or nodes * drives_per_node <= limit:
        raise ValueError(
            f"bad layout: nodes={nodes} drives_per_node={drives_per_node} "
            f"units_per_node={u} parity={m} drive_limit={limit}")
    cap = (m // u + 1) if max_out is None else max_out
    if lam_transient <= 0.0:
        cap = 0

    def ok(a: int, c: int, b: int) -> bool:
        return a + c < nodes and u * a + b <= m and b <= limit and 0 <= c <= cap

    rates: Rates = {}
    for a in range(m // u + 1):
        for c in range(cap + 1):
            for b in range(limit + 1):
                if not ok(a, c, b):
                    continue
                out: dict[object, float] = {}
                s = stress if a + b + c >= 1 else 1.0

                def add(t: object, r: float) -> None:
                    if r > 0.0:
                        out[t] = out.get(t, 0.0) + r

                up = nodes - a - c
                with_drive = min(b, up)
                add((a + 1, c, b - 1) if ok(a + 1, c, b - 1) else LOSS_NODE,
                    with_drive * lam_node * s)
                add((a + 1, c, b) if ok(a + 1, c, b) else LOSS_NODE,
                    (up - with_drive) * lam_node * s)
                # A node that is out can still turn out to be lost for good.
                add((a + 1, c - 1, b) if ok(a + 1, c - 1, b) else LOSS_NODE,
                    c * lam_node * s)
                if c < cap and a + c + 1 < nodes:
                    add((a, c + 1, b), up * lam_transient * s)
                # Drives fail on every node not lost for good, out or up.
                add((a, c, b + 1) if ok(a, c, b + 1) else LOSS_DRIVE,
                    max(0, (nodes - a) * drives_per_node - b) * lam_drive * s)
                if c >= 1:
                    add((a, c - 1, b), c * mu_return)
                readable = u * (a + c) + b <= m
                critical = c == 0 and u * a + b == m
                if readable:
                    for gone, mu, p, back in (
                        (a, mu_node, p_ure_node, (a - 1, c, b)),
                        (b, mu_drive, p_ure_drive, (a, c, b - 1)),
                    ):
                        if gone < 1:
                            continue
                        p = p if critical else 0.0
                        if p < 1.0:
                            add(back, mu * (1.0 - p))
                        if p > 0.0:
                            add(LOSS_URE, mu * p)
                rates[(a, c, b)] = out
    return rates


def unavailable_share(rates: Rates, *, units_per_node: int, parity: int,
                      start: object = (0, 0, 0)) -> float:
    """Long-run share of time some stripe cannot be read, on the way to loss.

    Of the expected time before absorption, the share spent in states
    ``(a, c, b)`` with ``u*(a + c) + b > m``: the cluster is up, but some
    files wait for a node to come back. Computed by solving the chain twice,
    once as it is and once with the unreadable states' holding time counted
    as zero, so it shares ``absorb`` and its exactness.
    """
    u, m = units_per_node, parity
    total, _ = absorb(rates, start)
    if not math.isfinite(total) or total <= 0.0:
        return 0.0
    # Expected time in the readable states: make each unreadable state pass
    # straight on by scaling its rates up enormously, which leaves the jump
    # probabilities unchanged and its holding time negligible.
    fast: Rates = {}
    for s, out in rates.items():
        a, c, b = s  # type: ignore[misc]
        k = 1e30 if u * (a + c) + b > m else 1.0
        fast[s] = {t: r * k for t, r in out.items()}
    readable, _ = absorb(fast, start)
    return max(0.0, 1.0 - readable / total)


def transient_cluster_durability(
    *, nodes: int, drives_per_node: int, units_per_node: int, parity: int,
    data_units: int, drive_tb: float, fill: float,
    afr_drive: float, afr_node: float, permanent_share: float,
    return_hours: float, bits_per_error: float,
    drive_repair_hours: float, node_repair_hours: float,
    drive_limit: int | None = None, stress: float = 1.0,
) -> dict[str, float | str] | None:
    """``cluster_durability`` with node outages split into two kinds.

    ``afr_node`` is every node outage a year; ``permanent_share`` of them
    need the node's data reprotected, the rest end after ``return_hours``
    with the node back. ``permanent_share = 1`` gives ``cluster_durability``'s
    answer. Times are in years.
    """
    if not 0.0 <= permanent_share <= 1.0 or return_hours <= 0.0:
        return None
    lam_d = failure_rate_per_hour(afr_drive)
    lam_all = failure_rate_per_hour(afr_node)
    lam_p = lam_all * permanent_share
    lam_t = lam_all - lam_p if permanent_share < 1.0 else 0.0
    if (lam_d <= 0.0 and lam_p <= 0.0) or drive_repair_hours <= 0.0 \
            or node_repair_hours <= 0.0 or data_units < 1:
        return None
    drive_bits = drive_tb * 1e12 * 8.0 * fill
    node_bits = drive_bits * drives_per_node
    p_drive = ure_probability(drive_bits * data_units, bits_per_error)
    p_node = ure_probability(node_bits * data_units / units_per_node, bits_per_error)

    def build(pn: float, pd: float, s: float) -> Rates:
        return node_chain_transient(
            nodes=nodes, drives_per_node=drives_per_node,
            units_per_node=units_per_node, parity=parity,
            lam_node=lam_p, lam_transient=lam_t, lam_drive=lam_d,
            mu_node=1.0 / node_repair_hours, mu_return=1.0 / return_hours,
            mu_drive=1.0 / drive_repair_hours,
            p_ure_node=pn, p_ure_drive=pd, drive_limit=drive_limit, stress=s)

    start = (0, 0, 0)
    chain = build(p_node, p_drive, 1.0)
    hours, split = absorb(chain, start)
    hours_no_ure, _ = absorb(build(0.0, 0.0, 1.0), start)
    hours_stressed, _ = absorb(build(p_node, p_drive, stress), start)
    shares = {
        "ure": split.get(LOSS_URE, 0.0),
        "node": split.get(LOSS_NODE, 0.0),
        "drive": split.get(LOSS_DRIVE, 0.0),
    }
    return {
        "mttdl_years": hours / HOURS_PER_YEAR,
        "mttdl_years_no_ure": hours_no_ure / HOURS_PER_YEAR,
        "mttdl_years_correlated": hours_stressed / HOURS_PER_YEAR,
        "unavailable_share": unavailable_share(
            chain, units_per_node=units_per_node, parity=parity, start=start),
        "ure_share": shares["ure"],
        "node_share": shares["node"],
        "drive_share": shares["drive"],
        "dominant": max(shares, key=lambda k: shares[k]),
    }
