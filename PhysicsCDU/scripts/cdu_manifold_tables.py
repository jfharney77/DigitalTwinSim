#!/usr/bin/env python3
"""DCI-068: the manifold tables of ``PhysicsCDU/spec_manifold.md``, recomputed
without ``backend/app/manifold.py``.

The engine's solver is damped Newton on all ``N + 1`` unknowns. This script
uses a different method on purpose: an outer bisection on the manifold's
differential pressure ``Δ`` and, inside it, a fixed-point sweep for the
branch flows, ``Q_i = √((Δ − A_i(Q)) / K_i)``, under-relaxed until it stops
moving. Two methods that agree to 10⁻⁶ on every row are the check;
``tests/test_manifold.py`` imports ``table_rows()`` and compares it with the
engine's solver and with the figures printed in the spec.

    python3 PhysicsCDU/scripts/cdu_manifold_tables.py           # print the tables
    python3 PhysicsCDU/scripts/cdu_manifold_tables.py --json    # as JSON

Fluid and geometry are the spec's illustrative figures (ρ 1030 kg/m³,
c_p 3900 J/(kg·K), ν 2.0 × 10⁻⁶ m²/s, a 10 K design rise, K_tee 0.3, Blasius
friction evaluated once at the mid-header flow), not the twin's own: the
point is to reproduce the spec's arithmetic.
"""

from __future__ import annotations

import json
import math
import sys

RHO, CP, NU, RISE, K_TEE = 1030.0, 3900.0, 2.0e-6, 10.0, 0.3


def k_header(d: float, pitch: float, total: float) -> float:
    a = math.pi * d * d / 4.0
    re = (total / 2.0) / a * d / NU
    f = 0.316 * re ** -0.25
    return (f * pitch / d + K_TEE) * RHO / (2.0 * a * a)


def drives(layout: str, kh: float, q: list[float]) -> list[float]:
    """A_i: supply loss to tap i plus return loss from it."""
    n = len(q)
    s = [sum(q[j:]) for j in range(n)]
    sup = [sum(kh * s[j] ** 2 for j in range(i + 1)) for i in range(n)]
    if layout == "direct":
        return [2.0 * x for x in sup]
    c = [sum(q[: j + 1]) for j in range(n)]
    ret = [sum(kh * c[j] ** 2 for j in range(i, n)) for i in range(n)]
    return [sup[i] + ret[i] for i in range(n)]


def flows_at(layout: str, kh: float, kb: list[float], delta: float,
             q0: list[float]) -> list[float]:
    q = list(q0)
    for _ in range(20000):
        a = drives(layout, kh, q)
        new = [math.sqrt(max(delta - a[i], 0.0) / kb[i]) for i in range(len(q))]
        nxt = [0.5 * q[i] + 0.5 * new[i] for i in range(len(q))]
        if max(abs(nxt[i] - q[i]) for i in range(len(q))) < 1e-16:
            return nxt
        q = nxt
    return q


def solve(layout: str, kh: float, kb: list[float], total: float) -> tuple[list[float], float]:
    """Flow closure by bisection on Δ."""
    n = len(kb)
    q = [total / n] * n
    lo, hi = 0.0, 4.0 * (max(kb) * total ** 2 + kh * n ** 3 * total ** 2)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        q = flows_at(layout, kh, kb, mid, q)
        if sum(q) > total:
            hi = mid
        else:
            lo = mid
    return q, 0.5 * (lo + hi)


def bank(kw: float) -> float:
    return kw * 1000.0 / (RHO * CP * RISE)


def table_rows() -> dict[str, list[dict[str, float]]]:
    """Every figure the spec prints, recomputed."""
    out: dict[str, list[dict[str, float]]] = {"cdu": [], "tray": [], "fouled": [], "other": []}
    q = bank(40.0)
    tot = 6 * q
    for dp in (20.0, 50.0):
        for d in (0.050, 0.065, 0.080):
            kh = k_header(d, 0.30, tot)
            kb = dp * 1000.0 / q ** 2
            qu, du = solve("direct", kh, [kb] * 6, tot)
            qz, _ = solve("reverse", kh, [kb] * 6, tot)
            out["cdu"].append({
                "branch_kpa": dp, "header_mm": d * 1000.0,
                "epsilon": kh * 91.0 / kb,
                "u_qmin": min(qu) / q, "u_far_rise_k": RISE * q / qu[-1],
                "z_qmin": min(qz) / q, "u_power_w": du * tot,
            })
    qt = bank(6.0)
    tt = 18 * qt
    pitch = 2 * 0.04445
    for d in (0.050, 0.040, 0.032, 0.025):
        kh = k_header(d, pitch, tt)
        kb = 50e3 / qt ** 2
        qu, du = solve("direct", kh, [kb] * 18, tt)
        qz, _ = solve("reverse", kh, [kb] * 18, tt)
        out["tray"].append({"header_mm": d * 1000.0, "u_qmin": min(qu) / qt,
                            "z_qmin": min(qz) / qt, "u_dp_kpa": du / 1000.0})
    for m in (4.0, 9.0):
        kh = k_header(0.065, 0.30, tot)
        kb = [50e3 / q ** 2] * 6
        kb[2] *= m
        qz, dz = solve("reverse", kh, kb, tot)
        out["fouled"].append({"m": m, "q2": qz[2] / q,
                              "others_mean": (sum(qz) - qz[2]) / 5.0 / q,
                              "dp_kpa": dz / 1000.0, "rise_k": RISE * q / qz[2]})
    kh = k_header(0.032, pitch, tt)
    lo_u, dlo = solve("direct", kh, [10e3 / qt ** 2] * 18, tt)
    lo_z, _ = solve("reverse", kh, [10e3 / qt ** 2] * 18, tt)
    _, dhi = solve("direct", kh, [50e3 / qt ** 2] * 18, tt)
    out["other"].append({"case": "low-dp-32mm", "u_qmin": min(lo_u) / qt,
                         "z_qmin": min(lo_z) / qt, "power_w": dlo * tt,
                         "power_50kpa_w": dhi * tt})
    return out


def main() -> int:
    rows = table_rows()
    if "--json" in sys.argv:
        print(json.dumps(rows, indent=1))
        return 0
    for name, rs in rows.items():
        print(name)
        for r in rs:
            print("  " + ", ".join(f"{k} {v:.4g}" if isinstance(v, float) else f"{k} {v}"
                                   for k, v in r.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
