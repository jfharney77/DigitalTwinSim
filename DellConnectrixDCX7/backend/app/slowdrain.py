"""Slow drain from credits (DCI-148). Pure: closed forms only.

The trace's slow-drain story used to be three constants (the slow host
trickles at 1 Gb/s, the victim waits 700,000 µs of every second, quarantine
gives the victim its 30 Gb/s back). This module derives the same quantities
from buffer-to-buffer credits; ``spec_slowdrain.md`` beside the component
README carries the proofs, and ``scripts/slowdrain_tables.py`` checks every
closed form here against a seeded frame-level simulation (FIFO and VOQ).

The three results:

1. **Coupling (Theorem 1).** A credit queue ``q`` that stays full passes
   ``R_q = A_q * s_q`` with ``s_q = min(1, min_j r_j / a_j)``: every flow in
   it, slow or not, is scaled by the same factor. Conservation and the
   interleave fraction are all the proof uses, so it holds for FIFO and VOQ
   service alike. With the engine's own numbers (``r = 1``, slow demand 10,
   victim demand 30) the victim gets 3 Gb/s, not 9.
2. **First hop (Lemma 1).** A switch returns a credit before it knows where
   the next frame is going, so no switch policy can keep a slow destination
   from filling the buffers behind the sender's own port. Quarantine acts
   past the first hop: it relieves a victim that meets the slow device on an
   ISL or backplane virtual channel, not one that shares the array's port.
   Only the sender offering the slow device less (an FPIN-driven throttle,
   a lower queue depth, fencing the host) relieves that victim.
3. **Two regimes, two detectors.** Slow (drain above zero) costs throughput
   and discards nothing; stuck (drain zero) turns waiting into hold-time
   discards. The slow device's switch port sits at zero transmit credit a
   fraction ``1 - r/λ`` of the time; the victim's port does not.

Figures and their status (see README and sources.json):

* ``LINE_GBPS = 57.8``: the 64G line rate as the spec gives it from Dell's
  DS-7700B material; not re-read for this item, so an estimate here. Frames
  per second use the engine's 2,148-byte frame.
* ``F_PORT_CREDITS = 8``: Fabric OS's factory F_Port buffer setting as a
  search excerpt of the administrator's guide quotes it (the mirror refused
  to open); an estimate.
* ``HOLD_TIME_MS = 500``: search excerpts of the Fabric OS 8.0.1 command
  reference give 500 ms as the default edge hold time on 16G and 32G
  platforms (80 to 500 allowed; 220 is one of the predefined values on older
  ones). Not opened, and Gen 7 not stated: an estimate.
* ``ZERO_CREDIT_TICK_US = 2.5``: the resolution of the transmit-credit-zero
  counter; an estimate, unchecked.
* Proportional interleave (assumption A1): the array sends frames to its
  hosts in proportion to their demand. ``p`` is a parameter.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

LINE_GBPS = 57.8
FRAME_BYTES = 2148
F_PORT_CREDITS = 8
HOLD_TIME_MS = 500.0
ZERO_CREDIT_TICK_US = 2.5

Remedy = str  # "none" | "quarantine" | "throttle"
REMEDIES = ("none", "quarantine", "throttle")


def fps(gbps: float) -> float:
    """Frames per second a rate carries (2,148-byte frames)."""
    return gbps * 1e9 / 8 / FRAME_BYTES


def gbps(frames_per_s: float) -> float:
    return frames_per_s * 8 * FRAME_BYTES / 1e9


@dataclass(frozen=True)
class Flow:
    """One sender-to-destination flow and the credit queues it crosses, in
    order (the first is the sender's own F_Port ingress)."""

    name: str
    src: str
    dst: str
    demand_gbps: float
    path: tuple[str, ...]


@dataclass(frozen=True)
class Case:
    flows: tuple[Flow, ...]
    drain_gbps: dict[str, float] = field(default_factory=dict)  # slow destinations
    remedy: Remedy = "none"
    line_gbps: float = LINE_GBPS
    credits: int = F_PORT_CREDITS
    hold_ms: float = HOLD_TIME_MS


# --- the engine's own fabric --------------------------------------------------

#: Read traffic flows from the array ports to the hosts. Two kinds of credit
#: pool sit on a path: the sender's own F_Port link (``port:<target>``), and
#: the backplane virtual channel toward the destination (``vc:<host>``). The
#: VC is keyed by destination: this twin's reading of Fabric OS mapping
#: frames to VCs by destination address, not a sourced figure. A director's
#: crossbar queues per egress port inside the ASIC, so flows to different
#: hosts share only the link credits of the port they enter by.
FIRST_HOP = {"stor-s1": "port:stor-s1", "stor-s2": "port:stor-s2"}


def engine_case(
    base: dict[tuple[str, str], float],
    slow_device: str,
    drain_gbps: float,
    remedy: Remedy = "none",
) -> Case:
    flows = []
    for (host, target), demand in base.items():
        flows.append(Flow(
            name=f"{host}>{target}", src=target, dst=host, demand_gbps=demand,
            path=(FIRST_HOP[target], f"vc:{host}"),
        ))
    return Case(tuple(flows), {slow_device: drain_gbps}, remedy)


def isl_victim_case(drain_gbps: float = 1.0, remedy: Remedy = "none") -> Case:
    """The other row of the remedy table: the victim reads from a different
    array port and meets the slow host only on a shared inter-switch VC
    (30 and 10 Gb/s, one VC, a 1 Gb/s drain)."""
    return Case(
        (
            Flow("host-h2>stor-s1", "stor-s1", "host-h2", 30.0, ("port:stor-s1", "vc:isl")),
            Flow("host-h3>stor-s2", "stor-s2", "host-h3", 10.0, ("port:stor-s2", "vc:isl")),
        ),
        {"host-h3": drain_gbps},
        remedy,
    )


# --- Theorem 1 and the fixed point --------------------------------------------


def _in_queue(f: Flow, queue: str, case: Case) -> bool:
    if queue not in f.path:
        return False
    # Quarantine moves slow-bound frames to a low-priority VC past the first
    # hop: they leave every shared pool except the sender's own port.
    if case.remedy == "quarantine" and f.dst in case.drain_gbps and queue != f.path[0]:
        return False
    return True


def _offered_demand(case: Case) -> dict[str, float]:
    """What each sender offers. With the throttle the sender offers a slow
    destination only its drain."""
    out = {}
    for f in case.flows:
        d = f.demand_gbps
        if case.remedy == "throttle" and f.dst in case.drain_gbps:
            d = min(d, case.drain_gbps[f.dst])
        out[f.name] = d
    return out


def queue_scale(queue: str, offered: dict[str, float], case: Case, skip: str | None = None) -> float:
    """Theorem 1: ``s_q = min(1, min_j r_j / a_j)`` over the slow flows in the
    pool (``skip`` leaves one out), and no more than a port link carries."""
    s = 1.0
    for f in case.flows:
        if not _in_queue(f, queue, case):
            continue
        a = offered[f.name]
        r = case.drain_gbps.get(f.dst)
        if r is not None and f.name != skip and a > 0:
            s = min(s, r / a)
    # A port link carries no more than its line rate: a cap on what the
    # senders offer, so it is taken from demand, not from the iterate.
    demand = sum(d for f, d in zip(case.flows, _offered_demand(case).values()) if _in_queue(f, queue, case))
    if queue.startswith("port:") and demand > case.line_gbps:
        s = min(s, case.line_gbps / demand)
    return max(0.0, s)


def _queues(case: Case) -> list[str]:
    return sorted({q for f in case.flows for q in f.path})


def fixed_point(case: Case) -> dict[str, float]:
    """Offered rates ``a``: each flow's demand times the tightest scale on its
    path that some *other* slow flow imposes (a slow flow's own drain limits
    what it gets, not what it offers). Iterated from ``a = d``; with one slow
    destination per pool it settles in two rounds; it must settle within
    ``|pools| * |slow| + 2`` rounds or this raises (spec_slowdrain.md, §4)."""
    demand = _offered_demand(case)
    queues = _queues(case)
    bound = len(queues) * max(1, len(case.drain_gbps)) + 2
    offered = dict(demand)
    for _ in range(bound):
        new = {}
        for f in case.flows:
            s = min(
                (queue_scale(q, offered, case, skip=f.name) for q in f.path if _in_queue(f, q, case)),
                default=1.0,
            )
            new[f.name] = demand[f.name] * s
        if all(abs(new[k] - offered[k]) < 1e-12 for k in offered):
            return offered
        offered = new
    raise ArithmeticError("offered rates did not settle within the bound")


def queue_scales(case: Case) -> dict[str, float]:
    offered = fixed_point(case)
    return {q: queue_scale(q, offered, case) for q in _queues(case)}


def coupled_rates(case: Case) -> dict[str, float]:
    """Each flow's delivered Gb/s: demand times the tightest pool scale on
    its path; a slow flow never more than its drain."""
    offered = fixed_point(case)
    demand = _offered_demand(case)
    scales = {q: queue_scale(q, offered, case) for q in _queues(case)}
    out = {}
    for f in case.flows:
        s = min((scales[q] for q in f.path if _in_queue(f, q, case)), default=1.0)
        rate = demand[f.name] * s
        if f.dst in case.drain_gbps:
            rate = min(rate, case.drain_gbps[f.dst])
        out[f.name] = round(rate, 9)
    return out


def stall_micros(demand_gbps: float, delivered_gbps: float) -> int:
    """Microseconds of each second a flow is held, by the engine's own
    definition (rate = demand x (1 - stall/1e6))."""
    if demand_gbps <= 0:
        return 0
    return int(round(1_000_000 * (1 - delivered_gbps / demand_gbps)))


# --- regimes and detectors ----------------------------------------------------


def fill_time_us(credits: int, p: float, drain_gbps: float, line_gbps: float = LINE_GBPS) -> float:
    """Time for a queue of ``credits`` to fill with slow-bound frames when the
    sender sends at line rate and a fraction ``p`` is slow-bound."""
    return credits / (p * fps(line_gbps) - fps(drain_gbps)) * 1e6


def full_queue_wait_us(credits: int, throughput_gbps: float) -> float:
    """Little's law: the wait in a full FIFO of ``credits`` passing
    ``throughput_gbps``."""
    return credits / fps(throughput_gbps) * 1e6


def zero_credit_fraction(drain_gbps: float, line_gbps: float = LINE_GBPS, backlogged: bool = True) -> float:
    """Share of time a switch egress port holds no transmit credit. A port
    with frames always waiting sends the moment a credit returns, and credits
    return at the device's drain, so it has credit only while sending:
    ``1 - r/λ``. A port whose device returns credits at once (the victim's)
    is never at zero."""
    if not backlogged:
        return 0.0
    return max(0.0, 1 - drain_gbps / line_gbps)


def zero_credit_ticks_per_s(fraction: float) -> int:
    return int(round(fraction * 1e6 / ZERO_CREDIT_TICK_US))


def hold_time_discards(case: Case, p: float | None = None) -> dict[str, float]:
    """The stuck regime (drain 0) at the sender's port, VOQ service: every
    slow-bound frame lives exactly the hold time, the pool is full of them,
    so they enter and are discarded at ``B / H`` per second (Little's law),
    and each one lets ``(1-p)/p`` other frames through on average."""
    stuck = [f for f in case.flows if case.drain_gbps.get(f.dst, None) == 0.0]
    if not stuck:
        return {"discardsPerSecond": 0.0, "portFramesPerSecond": None}
    first = stuck[0].path[0]
    sharing = [f for f in case.flows if f.path[0] == first]
    if p is None:
        total = sum(f.demand_gbps for f in sharing)
        p = sum(f.demand_gbps for f in stuck if f.path[0] == first) / total
    discards = case.credits / (case.hold_ms / 1000)
    return {
        "discardsPerSecond": discards,
        "portFramesPerSecond": discards / p,
        "otherFramesPerSecond": discards * (1 - p) / p,
    }


def victim_under_interleave(victim_gbps: float, slow_gbps: float, drain: float, p: float) -> float:
    """Theorem 1 with the interleave fraction ``p`` set directly (A1
    relaxed): the queue passes ``r/p`` in all, the victim ``r(1-p)/p``,
    never more than its demand."""
    if p <= 0:
        return victim_gbps
    total = drain / p
    return min(victim_gbps, total * (1 - p))


def with_remedy(case: Case, remedy: Remedy) -> Case:
    return replace(case, remedy=remedy)


def round_robin_port_rate(victim_demand: float, drain: float) -> float:
    """A shared VC whose arbiter takes frames from backlogged input ports in
    turn, not in proportion to demand. When the slow host's frames come from
    their own port, that port's entries equal its drain, and so do every
    other backlogged port's: the victim gets ``min(d, r)``. Theorem 1's
    proportional entry fraction is an assumption about the arbiter; this is
    the other common one, and neither is sourced for Gen 7 ASICs."""
    return min(victim_demand, drain)
