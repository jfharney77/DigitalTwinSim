#!/usr/bin/env python3
"""Check every slow-drain closed form against a seeded frame-level simulation.

    python3 DellConnectrixDCX7/scripts/slowdrain_tables.py           # 50 ms per run
    python3 DellConnectrixDCX7/scripts/slowdrain_tables.py --ms 10   # quicker

Prints each table row with its closed form (``backend/app/slowdrain.py``) and
the simulated value, and exits 1 if any row is off by more than 3 % (or, for
values the closed form puts at zero, by more than 3 % of the demand).

The simulator is deliberately small and separate from the closed forms. Time
moves in slots of one frame time at the line rate. A sender generates frames
at its offered rate with destinations drawn in proportion to demand (A1,
seeded), keeps a short backlog, and puts a frame on its link only against a
buffer-to-buffer credit of the pool it enters. The switch serves the pool in
FIFO order (only the head may leave) or per destination (VOQ: any
destination whose egress has a credit). A fast host returns credits at once;
the slow host has its own ``B`` receive buffers and drains at ``r``. A frame
for the slow host waiting longer than the hold time is discarded (stuck
regime). Nothing is ever sent without a credit; the simulator asserts it.
"""

from __future__ import annotations

import argparse
import random
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.engine import BASE_GBPS  # noqa: E402
from app.slowdrain import (  # noqa: E402
    F_PORT_CREDITS,
    LINE_GBPS,
    coupled_rates,
    engine_case,
    fps,
    isl_victim_case,
    round_robin_port_rate,
    stall_micros,
    victim_under_interleave,
    zero_credit_fraction,
)

VICTIM, SLOW = "host-h2", "host-h3"


def simulate(
    *,
    demands: dict[str, dict[str, float]],     # sender -> dest -> Gb/s
    drain: float,                             # slow host's drain, Gb/s
    credits: int = F_PORT_CREDITS,
    slow_credits: int = F_PORT_CREDITS,
    service: str = "fifo",                    # "fifo" | "voq"
    shared_vc: bool = False,                  # senders meet on one VC pool
    quarantine: bool = False,                 # slow-bound frames get their own VC
    cap: int | None = None,                   # outstanding frames for the slow host
    p_slow: float | None = None,              # override A1 for a single sender
    arbiter: str = "proportional",            # VC entry: "proportional" | "rr"
    ms: float = 50.0,
    warmup_ms: float = 5.0,
    seed: int = 148,
    line_gbps: float = LINE_GBPS,
) -> dict[str, float]:
    rng = random.Random(seed)
    slots = int(fps(line_gbps) * ms / 1000)
    warm = int(fps(line_gbps) * warmup_ms / 1000)
    senders = list(demands)
    # per sender: token accumulator, destination weights, backlog, link pool
    acc = {s: 0.0 for s in senders}
    rate = {s: sum(demands[s].values()) / line_gbps for s in senders}
    dests = {s: list(demands[s]) for s in senders}
    weights = {s: [demands[s][d] for d in dests[s]] for s in senders}
    if p_slow is not None:
        (only,) = senders
        weights[only] = [p_slow if d == SLOW else 1 - p_slow for d in dests[only]]
    backlog = {s: {d: deque() for d in dests[s]} for s in senders}  # dest -> seq numbers
    seq = 0
    rr = 0
    wrr = {s: {d: 0.0 for d in dests[s]} for s in senders}
    pool = {s: deque() for s in senders}            # frames in the port pool (dest)
    vc = deque()                                    # shared VC pool (dest)
    vc_slow = deque()                               # quarantined low-priority VC
    egress_credit = slow_credits                    # switch -> slow host
    device_buf = 0
    drain_acc = 0.0
    drain_per_slot = drain / line_gbps
    outstanding = 0
    delivered = {d: 0 for s in senders for d in dests[s]}
    zero_credit_slots = 0
    no_credit_sends = 0

    def forward_from(queue: deque, budget: set[str]) -> str | None:
        """Pick a frame that can leave ``queue`` this slot, or None."""
        nonlocal egress_credit
        if not queue:
            return None
        if service == "fifo":
            candidates = [0]
        else:
            seen, candidates = set(), []
            for i, d in enumerate(queue):
                if d not in seen:
                    seen.add(d)
                    candidates.append(i)
        for i in candidates:
            d = queue[i]
            if d in budget:
                continue
            if d == SLOW and egress_credit == 0:
                continue
            del queue[i]
            return d
        return None

    for t in range(slots):
        # the slow host drains
        drain_acc += drain_per_slot
        if drain_acc >= 1 and device_buf:
            drain_acc -= 1
            device_buf -= 1
            egress_credit += 1
            outstanding -= 1
            if t >= warm:
                delivered[SLOW] += 1
        elif not device_buf:
            drain_acc = min(drain_acc, 1.0)
        if egress_credit == 0 and t >= warm:
            zero_credit_slots += 1

        used: set[str] = set()   # one frame per egress per slot

        def deliver(d: str) -> None:
            nonlocal egress_credit, device_buf
            used.add(d)
            if d == SLOW:
                assert egress_credit > 0
                egress_credit -= 1
                device_buf += 1
            elif t >= warm:
                delivered[d] += 1

        if shared_vc:
            # VC -> egress, then ports -> VC (round robin, one frame per port)
            for q in (vc, vc_slow):
                d = forward_from(q, used)
                if d is not None:
                    deliver(d)
            # one VC credit at a time goes to a port with a frame waiting:
            # in proportion to port demand, or round robin
            while True:
                ready = [s for s in senders if pool[s] and (
                    (quarantine and pool[s][0] == SLOW and len(vc_slow) < credits)
                    or (not (quarantine and pool[s][0] == SLOW) and len(vc) < credits))]
                if not ready:
                    break
                if arbiter == "rr":
                    s = ready[rr % len(ready)]
                    rr += 1
                else:
                    s = rng.choices(ready, [sum(demands[x].values()) for x in ready])[0]
                d = pool[s].popleft()
                (vc_slow if quarantine and d == SLOW else vc).append(d)
        else:
            for s in senders:
                while True:
                    d = forward_from(pool[s], used)
                    if d is None:
                        break
                    deliver(d)

        # senders generate and send against a credit
        for s in senders:
            acc[s] += rate[s]
            while acc[s] >= 1:
                acc[s] -= 1
                d = rng.choices(dests[s], weights[s])[0]
                if len(backlog[s][d]) < 64:
                    backlog[s][d].append(seq)
                    seq += 1
            if len(pool[s]) >= credits:
                continue
            # A1: among destinations with a frame ready (and, with a cap, the
            # slow host only below it), pick in proportion to demand
            eligible = [d for d, q in backlog[s].items()
                        if q and (d != SLOW or cap is None or outstanding < cap)]
            if eligible:
                # smooth weighted round robin: proportional and deterministic
                w = {d: wt for d, wt in zip(dests[s], weights[s])}
                for x in eligible:
                    wrr[s][x] += w[x]
                d = max(eligible, key=lambda x: wrr[s][x])
                wrr[s][d] -= sum(w[x] for x in eligible)
                backlog[s][d].popleft()
                if len(pool[s]) >= credits:
                    no_credit_sends += 1
                pool[s].append(d)
                if d == SLOW:
                    outstanding += 1

    assert no_credit_sends == 0
    span = slots - warm
    out = {d: n / span * line_gbps for d, n in delivered.items()}
    out["zeroCreditFraction"] = zero_credit_slots / span
    return out


def stuck(*, credits: int = F_PORT_CREDITS, hold_ms: float, p: float, service: str = "voq",
          seconds: float = 20.0, seed: int = 148) -> dict[str, float]:
    """Drain zero: event-driven. Slow-bound frames leave only by discard at
    the hold time; everything else leaves at once if it can."""
    rng = random.Random(seed)
    hold = hold_ms / 1000
    pool: deque[tuple[str, float]] = deque()
    t = 0.0
    discards = passed = 0
    while t < seconds:
        # fill: the sender is saturated, one frame per free credit; frames
        # that can leave at once do (VOQ: any non-slow; FIFO: only from the head)
        while True:
            while len(pool) < credits:
                pool.append((SLOW if rng.random() < p else VICTIM, t))
            moved = False
            if service == "voq":
                for i, (d, _) in enumerate(pool):
                    if d != SLOW:
                        del pool[i]
                        passed += 1
                        moved = True
                        break
            elif pool[0][0] != SLOW:
                pool.popleft()
                passed += 1
                moved = True
            if not moved:
                break
        # jump to the next discard: the oldest slow frame
        i, (_, born) = min(((i, f) for i, f in enumerate(pool) if f[0] == SLOW), key=lambda x: x[1][1])
        t = max(t, born + hold)
        del pool[i]
        discards += 1
    return {"discardsPerSecond": discards / seconds, "passedPerSecond": passed / seconds}


def check(ms: float) -> list[tuple[str, float, float, bool]]:
    rows = []

    def row(label: str, expect: float, got: float, scale: float | None = None) -> None:
        tol = 0.03 * (scale if expect == 0 and scale else abs(expect))
        rows.append((label, expect, got, abs(got - expect) <= tol))

    single = {"stor-s2": {VICTIM: BASE_GBPS[(VICTIM, "stor-s2")], SLOW: BASE_GBPS[(SLOW, "stor-s2")]}}
    for r in (0.5, 1.0, 2.0, 3.0, 5.0, 10.0):
        expect = coupled_rates(engine_case(BASE_GBPS, SLOW, r))[f"{VICTIM}>stor-s2"]
        got = simulate(demands=single, drain=r, ms=ms)[VICTIM]
        row(f"victim, r = {r} Gb/s (FIFO, 8 credits)", expect, got)
        if r == 1.0:
            row("victim stall, r = 1 (µs/s)", stall_micros(30, expect), stall_micros(30, got), 1_000_000)
    for service in ("fifo", "voq"):
        for b in (8, 64):
            got = simulate(demands=single, drain=1.0, credits=b, service=service, ms=ms)[VICTIM]
            row(f"victim, r = 1, {service.upper()}, {b} credits", 3.0, got)
    sim = simulate(demands=single, drain=1.0, ms=ms)
    row("slow host's port at zero transmit credit (share)", zero_credit_fraction(1.0), sim["zeroCreditFraction"])
    got = simulate(demands={"stor-s2": {VICTIM: 30.0, SLOW: 1.0}}, drain=1.0, ms=ms)[VICTIM]
    row("victim, sender throttles h3 to r", 30.0, got)
    got = simulate(demands=single, drain=1.0, p_slow=0.5, ms=ms)[VICTIM]
    row("victim, equal interleave p = 0.5", victim_under_interleave(30, 10, 1.0, 0.5), got)
    # the outstanding-I/O corollary, VOQ: below the two pools' depth nothing fills
    got = simulate(demands=single, drain=1.0, service="voq", cap=F_PORT_CREDITS, ms=ms)[VICTIM]
    row("victim, VOQ, h3 outstanding capped at B", 30.0, got)
    got = simulate(demands=single, drain=1.0, service="voq", cap=993, ms=ms)[VICTIM]
    row("victim, VOQ, h3 outstanding 993 frames (32 x 64 KiB)", 3.0, got)
    # ISL / VC row of the remedy table
    isl = {"stor-s1": {VICTIM: 30.0}, "stor-s2": {SLOW: 10.0}}
    expect = coupled_rates(isl_victim_case(1.0))[f"{VICTIM}>stor-s1"]
    got = simulate(demands=isl, drain=1.0, shared_vc=True, ms=ms)[VICTIM]
    row("ISL victim, no action (arbiter by demand)", expect, got)
    got = simulate(demands=isl, drain=1.0, shared_vc=True, arbiter="rr", ms=ms)[VICTIM]
    row("ISL victim, no action (round-robin arbiter)", round_robin_port_rate(30.0, 1.0), got)
    expect = coupled_rates(isl_victim_case(1.0, "quarantine"))[f"{VICTIM}>stor-s1"]
    got = simulate(demands=isl, drain=1.0, shared_vc=True, quarantine=True, ms=ms)[VICTIM]
    row("ISL victim, quarantine", expect, got)
    # stuck regime
    for h in (220.0, 500.0):
        s = stuck(hold_ms=h, p=0.25)
        row(f"stuck, hold {h:.0f} ms: discards/s (VOQ)", F_PORT_CREDITS / (h / 1000), s["discardsPerSecond"])
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ms", type=float, default=50.0)
    args = ap.parse_args()
    rows = check(args.ms)
    bad = 0
    for label, expect, got, ok in rows:
        bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {label:58s} closed form {expect:>12.4f}  simulated {got:>12.4f}")
    print(f"{len(rows) - bad}/{len(rows)} rows within 3 %")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
