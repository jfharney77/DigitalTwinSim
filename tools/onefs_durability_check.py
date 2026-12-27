#!/usr/bin/env python3
"""DCI-008, second implementation: OneFS durability with outages that end.

Shares no code with ``twinkit/durability.py`` or ``DellPowerScale/backend``.
Where twinkit counts transitions by formula (``(nodes - a - c) * lam``...),
this file places every node and drive of a representative configuration and
adds each one's events up, then solves the chain exactly over the rationals
(Gauss-Jordan on ``(-Q) t = 1``). It also re-derives the neighborhood sizes
from the growth patterns the source lists, and the mirror reading.

    python3 tools/onefs_durability_check.py        # the default pool, every policy

``DellPowerScale/backend/tests/test_durability_views.py`` compares it with
the backend on ``CASES``.

Rules (DellPowerScale/MODEL.md, "Outages that end"): a stripe puts ``u``
units on each node it touches and has ``m`` parity units; a node lost for
good costs ``u`` units for good, a node that is out costs ``u`` units for
now, a failed drive costs one unit for good. Loss: units lost for good
exceed ``m``, or failed drives exceed the policy's drive limit. Reprotects
run only while every stripe can be read, and one that runs with no parity
left and nothing out meets an unreadable sector with probability ``p``.
"""

from __future__ import annotations

import math
import sys
from fractions import Fraction

LOSS = ("loss-node", "loss-drive", "loss-ure")

POLICIES = {   # id: (units per node, parity units, drive limit)
    "+1n": (1, 1, None), "+2d:1n": (2, 2, None), "+2n": (1, 2, None),
    "+3d:1n": (3, 3, None), "+3d:1n1d": (3, 4, 3), "+3n": (1, 3, None),
    "+4d:1n": (4, 4, None), "+4d:2n": (2, 4, None), "+4n": (1, 4, None),
    **{f"{k}x": (1, k - 1, None) for k in range(2, 9)},
}


def neighborhoods(nodes: int, style: str) -> list[int]:
    """Grown one node at a time from the source's patterns: stand-alone
    pools fill one neighborhood to 39 and split at 40 into (20, 20), then
    the last one grows; chassis pools split at 20 into two that grow in
    turn, and at 40 into four of ten."""
    if style == "stand-alone":
        hoods = [3]
        for _ in range(nodes - 3):
            hoods[-1] += 1
            if hoods[-1] == 40:
                hoods[-1:] = [20, 20]
        return hoods
    hoods = [4]
    for n in range(5, nodes + 1):
        if n == 20:
            hoods = [10, 10]
        elif n == 40:
            hoods = [10, 10, 10, 10]
        else:
            i = min(range(len(hoods)), key=lambda j: (hoods[j], j))
            hoods[i] += 1
    return sorted(hoods, reverse=True)


def per_hour(afr: float) -> float:
    return -math.log(1.0 - afr) / 8760.0


def unreadable_chance(bits: float, per_error: float) -> float:
    return 1.0 - math.exp(-bits / per_error)


def build(nodes, dpn, u, m, limit, lp, lt, ld, mn, mr, md, pn, pd, stress, cap=None):
    """{state: {next: rate}} by walking every component of one configuration."""
    limit = m if limit is None else limit
    cap = (m // u + 1) if cap is None else cap
    if lt == 0:
        cap = 0

    def kept(a, c, b):
        return a + c < nodes and u * a + b <= m and b <= limit and c <= cap

    chain = {}
    todo = [(0, 0, 0)]
    while todo:
        state = todo.pop()
        if state in chain:
            continue
        a, c, b = state
        k = stress if (a or b or c) else 1.0
        # One configuration: nodes 0..a-1 lost, a..a+c-1 out, the rest up;
        # failed drives on the first up nodes, one each, as far as they go.
        status = ["lost"] * a + ["out"] * c + ["up"] * (nodes - a - c)
        bad_drive = [False] * nodes
        placed = 0
        for i in range(nodes):
            if status[i] == "up" and placed < b:
                bad_drive[i] = True
                placed += 1
        out: dict = {}

        def go(target, rate):
            if rate <= 0:
                return
            if isinstance(target, tuple) and not kept(*target):
                target = "loss-node" if target[0] > a else "loss-drive"
            out[target] = out.get(target, 0.0) + rate

        for i in range(nodes):
            if status[i] == "up":
                go((a + 1, c, b - 1) if bad_drive[i] else (a + 1, c, b), lp * k)
                if c < cap and a + c + 1 < nodes:
                    go((a, c + 1, b), lt * k)
            elif status[i] == "out":
                go((a + 1, c - 1, b), lp * k)
                go((a, c - 1, b), mr)
            if status[i] != "lost":
                # Every drive still working on a node not lost fails at ld.
                for _ in range(dpn - bad_drive[i]):
                    go((a, c, b + 1), ld * k)
        # Failed drives that found no up node to sit on are still failed.
        if b > placed:
            t = (a, c, b + 1) if kept(a, c, b + 1) else "loss-drive"
            out[t] -= (b - placed) * ld * k
            if out[t] <= 0:
                del out[t]
        if u * (a + c) + b <= m:
            no_parity = c == 0 and u * a + b == m
            for gone, mu, p, back in ((a, mn, pn, (a - 1, c, b)), (b, md, pd, (a, c, b - 1))):
                if gone:
                    p = p if no_parity else 0.0
                    if p < 1:
                        go(back, mu * (1 - p))
                    if p > 0:
                        out["loss-ure"] = out.get("loss-ure", 0.0) + mu * p
        chain[state] = out
        todo += [t for t in out if isinstance(t, tuple)]
    return chain


def solve(chain, start=(0, 0, 0)) -> Fraction:
    states = list(chain)
    at = {s: i for i, s in enumerate(states)}
    n = len(states)
    rows = [[Fraction(0)] * (n + 1) for _ in range(n)]
    for s, out in chain.items():
        i = at[s]
        for t, r in out.items():
            r = Fraction(r)
            rows[i][i] += r
            if t in at:
                rows[i][at[t]] -= r
        rows[i][n] = Fraction(1)
    for col in range(n):
        piv = next(r for r in range(col, n) if rows[r][col] != 0)
        rows[col], rows[piv] = rows[piv], rows[col]
        lead = rows[col][col]
        rows[col] = [x / lead for x in rows[col]]
        for r in range(n):
            if r != col and rows[r][col] != 0:
                f = rows[r][col]
                rows[r] = [x - f * y for x, y in zip(rows[r], rows[col])]
    return rows[at[start]][n]


def pool(policy, nodes=6, dpn=20, drive_tb=5.0, fill=0.57, afr_drive=0.0157,
         afr_node=0.02, permanent=1.0, return_h=24.0, per_error=1e15,
         rate=5.0, wait_h=24.0, stress=1.0, ure=True):
    """The explorer's pool, priced from first principles: repair hours from
    the data held and the drives sharing the work, unreadable-sector odds
    from the bits a reprotect reads."""
    u, m, limit = POLICIES[policy]
    data = 1 if policy.endswith("x") else min(u * nodes - m, 16)
    drive_mb = drive_tb * 1e6 * fill
    drives = nodes * dpn
    drive_h = drive_mb / ((drives - 1) * rate) / 3600.0
    node_h = wait_h + drive_mb * dpn / ((drives - dpn) * rate) / 3600.0
    bits = drive_tb * 1e12 * 8 * fill
    pd = unreadable_chance(bits * data, per_error) if ure else 0.0
    pn = unreadable_chance(bits * dpn * data / u, per_error) if ure else 0.0
    lam_n = per_hour(afr_node)
    return dict(nodes=nodes, dpn=dpn, u=u, m=m, limit=limit,
                lp=lam_n * permanent, lt=lam_n * (1 - permanent), ld=per_hour(afr_drive),
                mn=1 / node_h, mr=1 / return_h, md=1 / drive_h, pn=pn, pd=pd, stress=stress)


def mttdl_hours(**case) -> float:
    return float(solve(build(**case)))


#: Small layouts with arbitrary rates, and the default pool under four
#: policies at the page's default split. The backend test runs both
#: implementations on each.
CASES = [
    dict(nodes=3, dpn=1, u=1, m=1, limit=None, lp=1e-3, lt=5e-3, ld=2e-3,
         mn=0.1, mr=0.4, md=0.5, pn=0.2, pd=0.1, stress=1.5),
    dict(nodes=5, dpn=2, u=2, m=2, limit=None, lp=2e-4, lt=3e-3, ld=1e-3,
         mn=0.05, mr=0.3, md=0.4, pn=0.3, pd=0.05, stress=2.0),
    dict(nodes=6, dpn=3, u=3, m=4, limit=3, lp=1e-4, lt=1e-3, ld=4e-4,
         mn=0.02, mr=0.2, md=0.3, pn=0.4, pd=0.2, stress=1.0),
    dict(nodes=7, dpn=2, u=1, m=3, limit=None, lp=3e-4, lt=2e-3, ld=5e-4,
         mn=0.03, mr=0.1, md=0.2, pn=0.0, pd=0.0, stress=1.2),
    *(pool(p, permanent=0.1) for p in ("+1n", "+2d:1n", "+2n", "3x")),
    *(pool(p, permanent=1.0) for p in ("+2d:1n", "2x")),
]


def main(argv: list[str]) -> int:
    print("Default pool: 6 nodes x 20 drives of 5 TB, 57 % full; node outages 2 %/yr.")
    print(f"{'policy':9s} {'every outage permanent':>28s} {'10 % permanent, back in 24 h':>32s}")
    for policy in POLICIES:
        u, m, _ = POLICIES[policy]
        mirror = policy.endswith("x")
        if (mirror and 6 < m + 1) or (not mirror and min(u * 6 - m, 16) <= m):
            print(f"{policy:9s} {'not on six nodes':>28s}")
            continue
        cells = []
        for share in (1.0, 0.1):
            lo = mttdl_hours(**pool(policy, permanent=share)) / 8760
            hi = mttdl_hours(**pool(policy, permanent=share, ure=False)) / 8760
            cells.append(f"{lo:10.3g} to {hi:9.3g} yr")
        print(f"{policy:9s} {cells[0]:>28s} {cells[1]:>32s}")
    print("neighborhoods, stand-alone 40:", neighborhoods(40, "stand-alone"),
          " chassis 21:", neighborhoods(21, "chassis"), " chassis 40:", neighborhoods(40, "chassis"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
