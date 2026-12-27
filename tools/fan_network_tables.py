#!/usr/bin/env python3
"""Recompute the DCI-298 fan-wall tables without importing ``twinkit.fannetwork``.

    python3 tools/fan_network_tables.py            # the tables, as markdown
    python3 tools/fan_network_tables.py --sweep    # and the bands over alpha and k_d

A second implementation on purpose, with its own unknowns and its own method.
``twinkit.fannetwork`` solves for the duct flows by Newton's method. This
file solves for pressures: for a trial plenum pressure it finds, zone by
zone, the pressure rise across the wall at which the duct (read backwards,
``Q = sign(p) sqrt(|p| / k)``) takes exactly what the live fans deliver less
what the dead fans return, by regula falsi with the Illinois correction; then
it moves the plenum pressure by the same method until the inlet's own law is
met. ``twinkit/tests/test_fannetwork.py`` holds the two to each other.

Units are normalised: one fan's healthy design flow is 1, the pressure a fan
develops there is 1. Every constant below is an estimate (see
``PhysicsXR/spec_fan_network.md``).
"""

from __future__ import annotations

import sys

ALPHA = 1.7          # free-delivery flow / design flow
SPLIT = 0.5          # share of the design pressure dropped in front of the wall
K_DEAD = {"flap": 25.0, "stopped": 1.0, "empty": 0.3}

#: (name, fans, zones as (first fan, one past last), share of the healthy total)
SPEC_CHASSIS = (
    ("XR8610t, 4 fans", 4, ((0, 2), (2, 4)), (0.5, 0.5)),
    ("XR7620, 6 fans", 6, ((0, 3), (3, 6)), (0.5, 0.5)),
)
#: The sled as PhysicsXR's engine splits its air: 65 % to the processor lane.
ENGINE_SLED = ("XR8610t as the engine splits it", 4, ((0, 2), (2, 4)), (0.65, 0.35))


def illinois(f, a, b, tol=1e-14, limit=400):
    """Root of a monotone f between a and b (regula falsi, Illinois)."""
    fa, fb = f(a), f(b)
    if fa == 0:
        return a
    if fb == 0:
        return b
    assert fa * fb < 0, (a, b, fa, fb)
    side = 0
    c = a
    for _ in range(limit):
        c = (a * fb - b * fa) / (fb - fa)
        fc = f(c)
        if abs(fc) < tol or abs(b - a) < tol:
            return c
        if fc * fb > 0:
            b, fb = c, fc
            if side == -1:
                fa *= 0.5
            side = -1
        else:
            a, fa = c, fc
            if side == 1:
                fb *= 0.5
            side = 1
    return c


class Chassis:
    def __init__(self, n, zones, shares, alpha=ALPHA, split=SPLIT, k_dead=None):
        self.n, self.zones = n, zones
        self.k_dead = dict(K_DEAD if k_dead is None else k_dead)
        self.shut = 1.0 / (1.0 - alpha ** -2)   # shut-off pressure
        self.free = alpha                       # free-delivery flow
        self.k_inlet = split / n ** 2
        self.k_duct = []
        for (a, b), share in zip(zones, shares):
            per_fan = share * n / (b - a)
            rise = self.shut * (1.0 - (per_fan / self.free) ** 2)
            self.k_duct.append((rise - split) / (share * n) ** 2)

    def net_supply(self, zone, rise, state, speed):
        """Live flow into the duct less dead-fan flow out of it, at a
        pressure rise across the wall."""
        a, b = self.zones[zone]
        total = 0.0
        for i in range(a, b):
            if state[i] == "live":
                head = speed[i] ** 2 - rise / self.shut
                total += self.free * head ** 0.5 if head > 0 else 0.0
            elif state[i] != "blank":
                leak = (abs(rise) / self.k_dead[state[i]]) ** 0.5
                total -= leak if rise >= 0 else -leak
        return total

    def duct_flow(self, zone, p):
        q = (abs(p) / self.k_duct[zone]) ** 0.5
        return q if p >= 0 else -q

    def zone_rise(self, zone, plenum, state, speed, top):
        def gap(rise):
            return self.duct_flow(zone, plenum + rise) - self.net_supply(zone, rise, state, speed)
        return illinois(gap, -top, 2.0 * top)

    def solve(self, state, speed=1.0, inlet=1.0):
        """(duct flows, back-flows, plenum pressure)."""
        if isinstance(speed, (int, float)):
            speed = [float(speed)] * self.n
        live = [speed[i] for i in range(self.n) if state[i] == "live"]
        if not live or max(live) <= 0:
            return [0.0] * len(self.zones), [0.0] * len(self.zones), 0.0
        top = self.shut * max(live) ** 2

        def flows(plenum):
            out = []
            for z in range(len(self.zones)):
                rise = self.zone_rise(z, plenum, state, speed, top)
                out.append((self.duct_flow(z, plenum + rise), rise))
            return out

        def gap(plenum):
            q = sum(f for f, _ in flows(plenum))
            return plenum + inlet * self.k_inlet * q * abs(q)

        plenum = illinois(gap, -top, 0.0)
        ducts, backs = [], []
        for z, (q, rise) in enumerate(flows(plenum)):
            a, b = self.zones[z]
            back = 0.0
            for i in range(a, b):
                if state[i] not in ("live", "blank"):
                    leak = (abs(rise) / self.k_dead[state[i]]) ** 0.5
                    back += leak if rise >= 0 else -leak
            ducts.append(q)
            backs.append(back)
        return ducts, backs, plenum

    def shares(self, state, speed=1.0):
        base, _, _ = self.solve(["live"] * self.n)
        now, _, _ = self.solve(state, speed)
        return [q / b for q, b in zip(now, base)]

    def recovery_limit(self, state, zone, zone_only=True):
        """Highest healthy operating speed from which the zone still gets
        its healthy airflow with its survivors (or every fan) at full speed."""
        base, _, _ = self.solve(["live"] * self.n)
        a, b = self.zones[zone]

        def short(s0):
            speed = [1.0 if (not zone_only or a <= i < b) else s0 for i in range(self.n)]
            return base[zone] * s0 - self.solve(state, speed)[0][zone]

        if short(1.0) <= 0:
            return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            lo, hi = (lo, mid) if short(mid) > 0 else (mid, hi)
        return 0.5 * (lo + hi)


def one_dead(n, mode, index=0):
    state = ["live"] * n
    state[index] = mode
    return state


def share_rows(chassis_spec, alpha=ALPHA, k_dead=None, dead_index=0):
    """[(label, near %, far %, total %, linear model %, limit zone-only %,
    limit all-fans %)] for flap, stopped, empty and blank."""
    name, n, zones, shares = chassis_spec
    c = Chassis(n, zones, shares, alpha=alpha, k_dead=k_dead)
    near = next(z for z, (a, b) in enumerate(zones) if a <= dead_index < b)
    far = 1 - near
    base = c.solve(["live"] * n)[0]
    rows = []
    for mode in ("flap", "stopped", "empty", "blank"):
        state = one_dead(n, mode, dead_index)
        ducts = c.solve(state)[0]
        rows.append((
            f"{name}, {mode}",
            100 * ducts[near] / base[near], 100 * ducts[far] / base[far],
            100 * sum(ducts) / sum(base), 100 * (n - 1) / n,
            100 * c.recovery_limit(state, near), 100 * c.recovery_limit(state, near, False),
        ))
    return rows


def print_table(title, rows):
    print(f"\n{title}\n")
    print("| Chassis, fan state | Near zone | Far zone | Total | Linear model | "
          "Recovers from (zone's fans) | Recovers from (all fans) |")
    print("|---|---|---|---|---|---|---|")
    for label, near, far, total, linear, lim_zone, lim_all in rows:
        print(f"| {label} | {near:.1f} % | {far:.1f} % | {total:.1f} % | "
              f"{linear:.1f} % | {lim_zone:.1f} % | {lim_all:.1f} % |")


def sweep_rows(chassis_spec):
    """Near-zone share for a stopped rotor across alpha and a decade of k_d."""
    rows = []
    for alpha in (1.4, 1.55, 1.7, 1.85, 2.0):
        row = [alpha]
        for mult in (10 ** -0.5, 1.0, 10 ** 0.5):
            k = {m: v * mult for m, v in K_DEAD.items()}
            for mode in ("flap", "stopped", "empty"):
                r = [x for x in share_rows(chassis_spec, alpha, k) if x[0].endswith(mode)][0]
                row.append((r[1], r[3]))
        rows.append(row)
    return rows


def zone_first_rows(chassis_spec, mode="stopped", dead_index=0,
                    far_speeds=(1.0, 0.9, 0.8, 0.7, 0.6, 0.5)):
    """Zone-first control (DCI-298 §5), checked from the outside: the near
    zone's survivors at full speed, the far zone's fans slowed. Returns
    [(far speed, near %, far %, back-flow as % of the near duct, fan power
    as % of every fan at full speed)], shares against the healthy wall at
    full speed. Fan power is the fan laws' cube, per live fan."""
    name, n, zones, shares = chassis_spec
    c = Chassis(n, zones, shares)
    near = next(z for z, (a, b) in enumerate(zones) if a <= dead_index < b)
    far = 1 - near
    base = c.solve(["live"] * n)[0]
    state = one_dead(n, mode, dead_index)
    a, b = zones[near]
    rows = []
    for s in far_speeds:
        speed = [1.0 if a <= i < b else s for i in range(n)]
        ducts, backs, _ = c.solve(state, speed)
        power = sum(speed[i] ** 3 for i in range(n) if state[i] == "live")
        rows.append((s, 100 * ducts[near] / base[near], 100 * ducts[far] / base[far],
                     100 * backs[near] / ducts[near], 100 * power / n))
    return rows


def duct_split(chassis_spec, state, zone_speeds):
    """(near duct / far duct, back-flow / total) at one speed per zone: the
    unit-free figures the engine's zone-first trace is compared against."""
    name, n, zones, shares = chassis_spec
    c = Chassis(n, zones, shares)
    speed = [0.0] * n
    for z, (a, b) in enumerate(zones):
        for i in range(a, b):
            speed[i] = zone_speeds[z]
    ducts, backs, _ = c.solve(state, speed)
    return ducts[0] / ducts[1], sum(backs) / sum(ducts)


def main(argv):
    rows = []
    for spec in SPEC_CHASSIS:
        rows += share_rows(spec)
    print_table("Symmetric zones (the catalog item's table), one fan dead, "
                "every live fan at full speed", rows)
    print_table("The sled as the engine splits its air (65 % to the processor "
                "lane), a processor-lane fan dead", share_rows(ENGINE_SLED, dead_index=0))
    print_table("The same sled, a card-lane fan dead", share_rows(ENGINE_SLED, dead_index=2))
    if "--zone-first" in argv:
        print("\nZone-first, the sled as the engine splits it, processor-lane fan "
              "stopped: its survivor at full speed, the card lane slowed\n")
        print("| Card-lane speed | Processor lane | Card lane | Back-flow / processor "
              "lane | Fan power |")
        print("|---|---|---|---|---|")
        for s, near, far, back, power in zone_first_rows(ENGINE_SLED):
            print(f"| {100 * s:.0f} % | {near:.1f} % | {far:.1f} % | {back:.1f} % | "
                  f"{power:.1f} % |")
    if "--sweep" in argv:
        for spec in SPEC_CHASSIS:
            print(f"\nSweep, {spec[0]}: near zone % / total %, by alpha (rows) and "
                  "k_d x 0.32, x 1, x 3.2 (column groups: flap, stopped, empty)\n")
            print("| alpha | " + " | ".join(
                f"{m} x{mult}" for mult in ("0.32", "1", "3.2")
                for m in ("flap", "stopped", "empty")) + " |")
            print("|---|" + "---|" * 9)
            for row in sweep_rows(spec):
                print(f"| {row[0]:g} | " + " | ".join(
                    f"{near:.0f} / {total:.0f}" for near, total in row[1:]) + " |")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
