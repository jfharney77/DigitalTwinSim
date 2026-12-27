"""The trace under the credit-flow model (DCI-148). Pure.

Takes the constant-model trace and rebuilds its traffic counters from
``app/slowdrain.py``: the steps up to the probe are unchanged apart from the
new fields, and the last three (slowdrain, quarantine, steady) carry the
victim's rate from Theorem 1, the remedy table's verdict, the per-port
transmit-credit-zero signal, and, in the ``stuck`` scenario, hold-time
discards. Served by ``GET /api/slowdrain`` only; ``GET /api/fabric`` and its
golden digests are untouched.

Prose here is written once, not leveled: it reads the same at every level.
"""

from __future__ import annotations

from .engine import BASE_GBPS, DEVICES, SLOW_DEVICE, SLOW_GBPS, VICTIM, _key
from .models import CreditFabricState, FabricState, SlowDrainModel
from .slowdrain import (
    F_PORT_CREDITS,
    HOLD_TIME_MS,
    LINE_GBPS,
    ZERO_CREDIT_TICK_US,
    coupled_rates,
    engine_case,
    gbps,
    hold_time_discards,
    stall_micros,
    zero_credit_fraction,
    zero_credit_ticks_per_s,
)

SCENARIOS = ("slow", "stuck")
TRAFFIC = ("io", "probe", "slowdrain", "quarantine", "steady")
SLOW_PHASES = ("slowdrain", "quarantine", "steady")
VICTIM_KEY = _key(VICTIM)
SLOW_KEY = _key((SLOW_DEVICE, VICTIM[1]))


def _rates(drain: float, remedy: str) -> dict[str, float]:
    rates = coupled_rates(engine_case(BASE_GBPS, SLOW_DEVICE, drain, remedy))
    if drain == 0.0:
        # Stuck: frames leave the shared port only by discard. Each discard
        # frees one credit, and the victim's frames that fill it pass.
        leak = hold_time_discards(engine_case(BASE_GBPS, SLOW_DEVICE, 0.0))
        rates[VICTIM_KEY] = gbps(leak["otherFramesPerSecond"])
        rates[SLOW_KEY] = 0.0
    return {k: round(v, 3) for k, v in rates.items()}


def _zero_credit(drain: float, slow: bool) -> tuple[dict[str, float], dict[str, int]]:
    pct = {d: 0.0 for d in DEVICES}
    if slow:
        pct[SLOW_DEVICE] = round(100 * zero_credit_fraction(drain), 1)
    ticks = {d: zero_credit_ticks_per_s(p / 100) for d, p in pct.items()}
    return pct, ticks


REMEDY = {
    "none": (
        "host-h2 meets the slow host at the PowerStore port itself, before any "
        "virtual channel. The switch returns a credit before it knows where the "
        "next frame goes, so no switch policy can keep host-h3's frames out of that "
        "port's buffers. Only the array offering host-h3 no more than it drains (an "
        "FPIN-driven throttle, a lower queue depth, or fencing the host) gives host-h2 "
        "its 30 Gb/s back."
    ),
    "quarantine": (
        "Quarantine moved host-h3's frames to a low-priority virtual channel past "
        "the first hop. host-h2 meets them before that, at the array's port, so it "
        "stays at the same rate. A victim that met the slow host only on an "
        "inter-switch or backplane VC would be whole again; this one needs the "
        "sender to slow down."
    ),
}


def _slow_prose(phase: str, rates: dict[str, float], stuck: bool, pct: float) -> tuple[str, str]:
    v = rates[VICTIM_KEY]
    stall = stall_micros(BASE_GBPS[VICTIM], v)
    if stuck:
        if phase == "slowdrain":
            return (
                "Stuck device: host-h3 stops returning credits, frames wait out the hold time",
                f"host-h3 stops draining altogether. Frames for it fill the {F_PORT_CREDITS} "
                f"buffer credits behind the PowerStore port and never leave, until each "
                f"one has waited the hold time ({HOLD_TIME_MS:.0f} ms, an estimate) and is "
                f"discarded. That is the only way out, so the port passes about "
                f"{F_PORT_CREDITS / (HOLD_TIME_MS / 1000):.0f} discards a second, and "
                f"host-h2 gets only the frames that slip in behind each one: {v} Gb/s. "
                f"Nothing was sent without a credit; frames were discarded only after "
                f"the hold time. host-h3's port sits at zero transmit credit {pct}% of "
                f"the time.",
            )
        return (
            "Quarantine: the stuck host's frames still fill the array's port"
            if phase == "quarantine" else "Steady: the stuck host still holds the array's port",
            f"Quarantine acts past the first hop. host-h3's frames still occupy every "
            f"credit of the PowerStore port and still leave only by discard, so host-h2 "
            f"stays at {v} Gb/s. Fencing the host, or the array no longer sending to "
            f"it, is what frees the port.",
        )
    if phase == "slowdrain":
        return (
            "Slow drain from credits: everyone behind the array's port runs at the drain over the demand",
            f"host-h3 drains at {SLOW_GBPS:g} Gb/s against a demand of "
            f"{BASE_GBPS[(SLOW_DEVICE, VICTIM[1])]:g}. The array's port stays full of "
            f"frames for it, and every flow through that port is scaled by the same "
            f"factor, the drain over the demand: host-h2 gets {v} Gb/s, not 9, and "
            f"waits {stall:,} µs of every second. No frame is discarded: a frame waits "
            f"about 34 µs in a full 8-credit buffer, far below any hold time. "
            f"host-h3's switch port sits at zero transmit credit {pct}% of the time; "
            f"host-h2's never does. host-h1, on the other array port, keeps 40 Gb/s.",
        )
    if phase == "quarantine":
        return (
            "Quarantine: the slow flow is moved aside, past the first hop",
            f"Slow-drain device quarantine moves host-h3's frames to a low-priority "
            f"virtual channel. That relieves victims on an inter-switch or backplane "
            f"VC. host-h2 shares the array's own port with host-h3, before any VC, so "
            f"it stays at {v} Gb/s. The array offering host-h3 only what it drains "
            f"would give host-h2 its 30 back.",
        )
    return (
        "Steady: zoned pairs only, a credit behind every frame; the victim still waits",
        f"Three zoned sessions, every frame sent against a credit, none outside a "
        f"zone. host-h3 stays quarantined, and host-h2 stays at {v} Gb/s until the "
        f"array slows what it sends to host-h3.",
    )


def credit_trace(constant: list[FabricState], scenario: str) -> list[CreditFabricState]:
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario!r}")
    stuck = scenario == "stuck"
    drain = 0.0 if stuck else SLOW_GBPS
    hold_s = HOLD_TIME_MS / 1000
    discards_per_s = F_PORT_CREDITS / hold_s
    out: list[CreditFabricState] = []
    hold_discards = 0
    stuck_since: int | None = None
    previous = 0
    for state in constant:
        data = state.model_dump()
        extra: dict = {}
        if state.phase in TRAFFIC:
            slow = state.phase in SLOW_PHASES
            pct, ticks = _zero_credit(drain, slow)
            extra.update(tx_credit_zero_pct=pct, tx_credit_zero_ticks_per_sec=ticks)
        if state.phase in SLOW_PHASES:
            remedy = "none" if state.phase == "slowdrain" else "quarantine"
            rates = _rates(drain, remedy)
            label, description = _slow_prose(state.phase, rates, stuck, extra["tx_credit_zero_pct"][SLOW_DEVICE])
            if stuck:
                if stuck_since is None:
                    stuck_since = previous
                # discards begin one hold time after the host stops
                held = max(0.0, state.elapsed_seconds - stuck_since - hold_s)
                hold_discards = int(held * discards_per_s)
            data.update(
                label=label,
                description=description,
                flow_gbps=rates,
                io_gbps=round(sum(rates.values()), 3),
                victim_stall_micros_per_sec=stall_micros(BASE_GBPS[VICTIM], rates[VICTIM_KEY]),
            )
            extra.update(
                remedy=REMEDY[remedy],
                flows_below_demand=sorted(
                    k for k, v in rates.items()
                    if v < BASE_GBPS[tuple(k.split(">"))] - 1e-9
                ),
                frames_discarded_hold_time=hold_discards,
            )
        previous = state.elapsed_seconds
        out.append(CreditFabricState(**data, **extra))
    return out


def model_info(scenario: str) -> SlowDrainModel:
    return SlowDrainModel(
        model="credits",
        scenario=scenario,
        line_gbps=LINE_GBPS,
        credits=F_PORT_CREDITS,
        hold_time_ms=HOLD_TIME_MS,
        zero_credit_tick_us=ZERO_CREDIT_TICK_US,
        drain_gbps=0.0 if scenario == "stuck" else SLOW_GBPS,
        interleave="proportional to demand (assumption A1)",
        notes=[
            "Line rate 57.8 Gb/s as the spec gives it from Dell's DS-7700B material: estimate here.",
            "8 F_Port credits: Fabric OS factory setting per a search excerpt of the admin guide: estimate.",
            "Hold time 500 ms: Fabric OS 8.0.1 default on 16G/32G per search excerpts; Gen 7 not stated: estimate.",
            "2.5 µs zero-credit tick: estimate.",
            "Backplane VCs keyed by destination, and the VC arbiter: this twin's reading.",
        ],
    )
