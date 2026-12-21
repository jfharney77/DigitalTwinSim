"""The price of per-packet spraying on this fabric (DCI-293). Pure.

Adaptive routing sprays one flow's frames over both spines. They queue behind
different traffic, so they arrive out of order, and a gap in the sequence
numbers is usually a frame still in flight. The receiving NIC therefore waits
a reorder timeout T before it calls a gap a loss. This module computes, for
every step of a trace, what the fabric's own loads make T and what T then
costs when a frame really is lost:

    link loads (linkloads.py, or the trace's peak) -> two path loads
    two path loads -> skew tail -> the 1e-3 and 1e-5 timeouts (twinkit.spray)
    timeout, the gray member's frame loss -> goodput by recovery policy
    goodput -> fabric Tb/s and all-reduce time, the way the gray trace does it

Nothing here changes a trace. ``GET /api/spray`` serves it beside the trace,
and its default case (go-back-N, no wait) reproduces the gray trace's 17 Tb/s
and 205 ms exactly: that trace is this model's T = 0 limit, a receiver that is
told of every loss at once.

Every NIC-side value is an option, never a claim about a product: no public
page read for this item states a reorder or loss-detection timer, a window
cap, or which recovery a shipping NIC uses under spraying. The derivations,
the second implementation's results and the differences from the catalog
spec are in ``spec_spray_reorder.md``.
"""

from __future__ import annotations

import math

from twinkit import spray as sp

from .engine import HOT_LINK, simulate
from .leveling import L
from .linkloads import DEMAND_LEAF, loads_for
from .models import (
    FabricState,
    GoodputPoint,
    SkewRow,
    SourceLink,
    SprayCase,
    SprayResponse,
    SprayStep,
)
from .scenarios import (
    FRAME_BYTES,
    GRAY_LINK,
    HEALTHY,
    HEALTHY_STEADY_TBPS,
    MARGIN_HEALTHY_DB,
    PORT_GBPS,
    SICK_LINK,
    SURVIVOR_LINK,
    TRACES,
    WINDOW_FRAMES,
    _collective_ms,
    _health,
)

RATE_BPS = PORT_GBPS * 1e9
FRAME_S = FRAME_BYTES * 8 / RATE_BPS          # 41.58 ns
WINDOW = int(WINDOW_FRAMES)                   # 122 frames in flight
RTT_S = WINDOW * FRAME_S                      # 5.07 µs

POLICIES = ("gbn", "sr")
TIMEOUTS = ("none", "auto", "fixed")
# Estimates: the selective-repeat sender's window cap, in frames.
WINDOW_CAPS = (244, 512, 1024)
# Estimates: how long one PFC pause holds the slow path, µs. The last is the
# longest a single pause frame can ask for at 800 Gb/s (IEEE 802.1Qbb).
MAX_PAUSE_US = float(f"{sp.max_pause_s(RATE_BPS) * 1e6:.4g}")
PAUSES_US = (0.0, 5.0, MAX_PAUSE_US)
# Estimate: frames one collective message puts on the slow member.
MESSAGE_FRAMES = 256
TARGET = 1e-5

DEFAULT_POLICY = "gbn"
DEFAULT_TIMEOUT = "none"

_CURVE_US = tuple(float(f"{0.05 * 10 ** (i / 8):.3g}") for i in range(25))  # 0.05..50

SOURCES = [
    SourceLink(
        label=(
            "Mittal et al. — Revisiting Network Support for RDMA (IRN, SIGCOMM "
            "2018): go-back-N discards out-of-order packets; selective "
            "retransmission tracks them in a bitmap; in-flight packets bounded "
            "by the bandwidth-delay product"
        ),
        url="https://arxiv.org/abs/1806.08159",
    ),
    SourceLink(
        label=(
            "NVIDIA Cumulus Linux 5.14 — Adaptive routing forwards to the "
            "less loaded path on a per packet basis"
        ),
        url="https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-514/Layer-3/Routing/Equal-Cost-Multipath-Load-Sharing/",
    ),
    SourceLink(
        label="Wikipedia — M/D/1 queue (mean wait of a fixed-service queue)",
        url="https://en.wikipedia.org/wiki/M/D/1_queue",
    ),
    SourceLink(
        label="Wikipedia — Pollaczek–Khinchine formula (waiting-time transform)",
        url="https://en.wikipedia.org/wiki/Pollaczek%E2%80%93Khinchine_formula",
    ),
    SourceLink(
        label=(
            "Wikipedia — Ethernet flow control (pause time: 0 to 65,535 "
            "quanta of 512 bit times)"
        ),
        url="https://en.wikipedia.org/wiki/Ethernet_flow_control",
    ),
]

INTRO = L(
    novice=(
        "This fabric sends one job's packets over both upper switches at "
        "once. They wait in different queues, so they can arrive out of "
        "order. When the receiving network card sees a gap it cannot tell a "
        "lost packet from a late one, so it waits a short time before asking "
        "for the packet again. The busier the slower route, the longer that "
        "wait has to be, and every packet that really is lost then costs "
        "that much more."
    ),
    plain=(
        "Adaptive routing sprays one flow's frames over both spines. They "
        "queue behind different traffic and arrive out of order, so a gap in "
        "the sequence numbers is usually a late frame, not a lost one. The "
        "receiving NIC waits a reorder timeout before it treats the gap as a "
        "loss. The slow path's queue sets how long that must be, and a real "
        "loss then costs the wait as well."
    ),
    standard=(
        "Spraying makes reordering normal, so the receiver cannot tell a "
        "lost frame from a late one until a reorder timeout has passed. The "
        "slowest path's queue sets that timeout: well under a microsecond "
        "when the fabric is balanced, about 12 µs while spine 1's link sits "
        "at 98 %, and at least one pause where PFC is holding the path. The "
        "same timeout is added to every real loss, so it, and not the loss "
        "rate alone, decides what the gray link costs."
    ),
    technical=(
        "Per-packet spraying over two M/D/1 bottlenecks: the skew tail sets "
        "the reorder timeout T (1e-5 target), sub-microsecond balanced, "
        "about 12 µs at 98 % / 44 %, at least the pause where PFC holds the "
        "path. A loss then costs W + T/τ frames under go-back-N, and "
        "stretches the selective-repeat window to W + (T + RTT)/τ."
    ),
    expert=(
        "Reorder timeout T from the two-path skew tail (M/D/1, 1e-5). GBN "
        "loss cost W + T/τ; SR needs window W + (T + RTT)/τ, else stalls."
    ),
)

ESTIMATE_NOTE = L(
    novice=(
        "Everything about the network card here is a setting you choose, not "
        "a fact about a product: how long it waits, how many packets it may "
        "have outstanding, and whether it resends one packet or everything "
        "after it. The loads are this twin's own illustrative numbers."
    ),
    plain=(
        "The NIC's timeout, window cap and recovery policy are options, not "
        "product facts: none is published. Pause length and message size are "
        "estimates. The loads are the trace's own illustrative figures."
    ),
    standard=(
        "Options, not product claims: the reorder timeout, the window cap "
        "and the recovery policy. Estimates: the pause length, a 256-frame "
        "message, and the per-link loads. The queue model is M/D/1 with "
        "independent paths, which errs long."
    ),
    technical=(
        "NIC timeout, window cap and policy are options. Pause length, "
        "256-frame message and link loads are estimates. M/D/1, independent "
        "paths (conservative against a seeded two-queue simulation)."
    ),
    expert=(
        "NIC parameters are options; loads, pause length and message size "
        "estimates; M/D/1, independent paths."
    ),
)


def _r(x: float, digits: int = 5) -> float:
    return float(f"{x:.{digits}g}")


def _us(seconds: float) -> float:
    """Microseconds, to five figures and never finer than a picosecond."""
    return round(_r(seconds * 1e6), 6)


def _congestion_loads() -> tuple[float, float, float]:
    """The healthy trace's worst step: (slow load, fast load, pauses a second)."""
    state = next(s for s in simulate() if s.hot_link == HOT_LINK)
    loads = loads_for(state.phase)
    pair = sorted((v for k, v in loads.items() if k.startswith(f"{DEMAND_LEAF}:")), reverse=True)
    return pair[0] / 100, pair[1] / 100, float(state.pfc_pauses_per_sec)


def fixed_timeout_s(pause_us: float) -> float:
    """One NIC setting for the whole fabric: the congestion step's 1e-5
    timeout, with the pauses that step carries."""
    slow, fast, rate = _congestion_loads()
    return sp.skew_quantile(
        TARGET, sp.PathLoad(slow, rate, pause_us * 1e-6), sp.PathLoad(fast), FRAME_S
    )


def _paths(scenario: str, state: FabricState) -> dict | None:
    """The two paths a leaf-2 flow is sprayed over on this step, or None."""
    survivor = SURVIVOR_LINK
    if scenario == HEALTHY:
        loads = {k: v for k, v in loads_for(state.phase).items() if k.startswith(f"{DEMAND_LEAF}:")}
        if not loads:
            return None
        slow = max(loads, key=lambda k: (loads[k], k == SICK_LINK))
        fast = next(k for k in loads if k != slow)
        return {
            "slow": slow, "fast": fast, "rho_s": loads[slow], "rho_f": loads[fast],
            "pause_rate": float(state.pfc_pauses_per_sec),
            "loss": _health(MARGIN_HEALTHY_DB).flr, "lossy": False,
        }
    if scenario == GRAY_LINK:
        if state.link_margin_db is None or state.traffic_steered or state.sick_link_status != "up":
            return None
        lossy = state.retransmits_per_sec > 0
        if lossy:
            # Documented fallback: the gray trace has no per-link split, so
            # both members carry the trace's peak.
            rho_s = rho_f = state.peak_link_percent
        else:
            steady = loads_for("steady")
            rho_s, rho_f = steady[SICK_LINK], steady[survivor]
        return {
            "slow": SICK_LINK, "fast": survivor, "rho_s": rho_s, "rho_f": rho_f,
            "pause_rate": float(state.pfc_pauses_per_sec),
            "loss": _health(state.link_margin_db).flr, "lossy": lossy,
        }
    return None


def _reason(scenario: str, state: FabricState) -> str:
    if scenario not in (HEALTHY, GRAY_LINK):
        return "Not modelled: the pause storm stops flows; it does not reorder them."
    if scenario == GRAY_LINK and state.fabric_tbps > 0:
        return "Leaf 2 has one uplink carrying its traffic, so nothing can overtake."
    return "No traffic is crossing the fabric yet."


def case(
    paths: dict,
    state: FabricState,
    policy: str,
    kind: str,
    timeout_s: float,
    window_max: int,
    pause_us: float,
    message_frames: int = MESSAGE_FRAMES,
) -> SprayCase:
    """One NIC choice on one step."""
    p = paths["loss"]
    slow = sp.PathLoad(paths["rho_s"] / 100, paths["pause_rate"], pause_us * 1e-6)
    fast = sp.PathLoad(paths["rho_f"] / 100)
    n_fps = (slow.rho + fast.rho) / FRAME_S
    k = message_frames
    clean_s = k * FRAME_S
    if policy == "gbn":
        goodput = sp.goodput_gbn(p, WINDOW, timeout_s, FRAME_S)
        spurious_frames = WINDOW + timeout_s / FRAME_S
        bandwidth_s = clean_s * p * (1 + WINDOW) / (1 - p)
        recovery_s = clean_s * p * (timeout_s / FRAME_S) / (1 - p)
        extra_s = 0.0                      # all of it is already in goodput
        need = None
    else:
        goodput = sp.goodput_sr(p, WINDOW, window_max, timeout_s, RTT_S, FRAME_S)
        spurious_frames = 1.0
        stall = sp.sr_stall_frames(WINDOW, window_max, timeout_s, RTT_S, FRAME_S)
        stall_s = clean_s * p * stall / (1 + p * window_max)
        tail_s = sp.loss_in_message(p, k) * (timeout_s + RTT_S)
        bandwidth_s = clean_s * p / (1 - p)
        recovery_s = max(stall_s, tail_s)
        extra_s = max(0.0, tail_s - stall_s)   # the wait goodput does not hold
        need = math.ceil(sp.window_needed(WINDOW, timeout_s, RTT_S, FRAME_S) - 1e-9)
    if timeout_s > 0:
        late = 0.5 * sp.skew_tail(timeout_s, slow, fast, FRAME_S)
        spurious = round(late * n_fps)
        goodput_all = 1.0 / (1.0 / goodput + late * spurious_frames)
    else:
        spurious = None
        goodput_all = goodput
    base = HEALTHY_STEADY_TBPS if paths["lossy"] else state.fabric_tbps
    tbps = round(base * goodput_all)
    if state.collective_ms and tbps:
        ms = _collective_ms(tbps) if paths["lossy"] else state.collective_ms
        ms = round(ms * (1 + extra_s / (clean_s / goodput_all)))
    else:
        ms = 0
    floor = 1e-3 * clean_s
    if bandwidth_s < floor and recovery_s < floor:
        dominant = "neither"
    else:
        dominant = "bandwidth" if bandwidth_s >= recovery_s else "recovery"
    return SprayCase(
        policy=policy,
        timeout=kind,
        window_max=window_max,
        pause_us=pause_us,
        timeout_us=_us(timeout_s),
        goodput=_r(goodput),
        spurious_retx_per_sec=spurious,
        goodput_all=_r(goodput_all),
        fabric_tbps=tbps,
        collective_ms=ms,
        window_needed=need,
        bitmap_bytes=sp.bitmap_bytes(need) if need is not None else None,
        bandwidth_us=_us(bandwidth_s),
        recovery_us=_us(recovery_s),
        dominant=dominant,
    )


def best_timeout_s(paths: dict, policy: str) -> float:
    """T* on this step: a spurious resend costs the window under go-back-N
    and one frame under selective repeat. Queue tail only."""
    slow, fast = sp.PathLoad(paths["rho_s"] / 100), sp.PathLoad(paths["rho_f"] / 100)
    n_fps = (slow.rho + fast.rho) / FRAME_S
    loss_fps = paths["loss"] * slow.rho / FRAME_S
    cost = (WINDOW if policy == "gbn" else 1) * FRAME_S
    return sp.best_timeout(n_fps, loss_fps, slow, fast, FRAME_S, cost)


def _timeout_s(paths: dict, policy: str, kind: str, pause_us: float) -> float:
    if kind == "none":
        return 0.0
    if kind == "auto":
        return best_timeout_s(paths, policy)
    return fixed_timeout_s(pause_us)


def _step(scenario: str, state: FabricState, custom: dict | None) -> SprayStep:
    paths = _paths(scenario, state)
    if paths is None:
        return SprayStep(step=state.step, phase=state.phase, reason=_reason(scenario, state))
    fast = sp.PathLoad(paths["rho_f"] / 100)
    plain_slow = sp.PathLoad(paths["rho_s"] / 100)
    c, m = sp.skew_params(plain_slow, fast, FRAME_S)
    skew = []
    for pause_us in PAUSES_US:
        slow = sp.PathLoad(paths["rho_s"] / 100, paths["pause_rate"], pause_us * 1e-6)
        skew.append(
            SkewRow(
                pause_us=pause_us,
                loose_us=_us(sp.skew_quantile(1e-3, slow, fast, FRAME_S)),
                strict_us=_us(sp.skew_quantile(TARGET, slow, fast, FRAME_S)),
            )
        )
    cases = []
    for policy in POLICIES:
        for kind in TIMEOUTS:
            for pause_us in PAUSES_US:
                for cap in (WINDOW_CAPS if policy == "sr" else (0,)):
                    t = _timeout_s(paths, policy, kind, pause_us)
                    cases.append(case(paths, state, policy, kind, t, cap, pause_us))
    curve = []
    if paths["lossy"]:
        for t_us in _CURVE_US:
            def at(policy: str, cap: int) -> float:
                return case(paths, state, policy, "custom", t_us * 1e-6, cap, 0.0).goodput_all
            curve.append(
                GoodputPoint(
                    timeout_us=t_us, gbn=at("gbn", 0),
                    sr244=at("sr", 244), sr512=at("sr", 512), sr1024=at("sr", 1024),
                )
            )
    extra = None
    if custom is not None:
        extra = case(
            paths, state, custom["policy"], "custom", custom["timeout_us"] * 1e-6,
            custom["window_max"] if custom["policy"] == "sr" else 0,
            custom["pause_us"], custom["frames"],
        )
    return SprayStep(
        step=state.step,
        phase=state.phase,
        sprayed=True,
        slow_link=paths["slow"],
        fast_link=paths["fast"],
        slow_load_percent=paths["rho_s"],
        fast_load_percent=paths["rho_f"],
        pause_rate_hz=paths["pause_rate"],
        loss_ratio=_r(paths["loss"], 4),
        tail_prefactor=_r(c),
        tail_mean_us=_us(m),
        skew=skew,
        heavy_strict_us=_us(sp.skew_quantile(TARGET, plain_slow, fast, FRAME_S, "heavy")),
        best_timeout_gbn_us=_us(best_timeout_s(paths, "gbn")),
        best_timeout_sr_us=_us(best_timeout_s(paths, "sr")),
        cases=cases,
        custom=extra,
        curve=curve,
    )


def spray(scenario: str = HEALTHY, custom: dict | None = None) -> SprayResponse:
    """The reorder model over one scenario's trace. ``custom`` adds one more
    case per step (keys policy, timeout_us, window_max, pause_us, frames)."""
    trace = TRACES[scenario]()
    slow, fast, rate = _congestion_loads()
    fixed = [
        SkewRow(
            pause_us=pause_us,
            loose_us=_us(
                sp.skew_quantile(
                    1e-3, sp.PathLoad(slow, rate, pause_us * 1e-6), sp.PathLoad(fast), FRAME_S
                )
            ),
            strict_us=_us(fixed_timeout_s(pause_us)),
        )
        for pause_us in PAUSES_US
    ]
    return SprayResponse(
        scenario=scenario,
        frame_ns=_r(FRAME_S * 1e9),
        rtt_us=_us(RTT_S),
        window_frames=WINDOW,
        max_pause_us=MAX_PAUSE_US,
        message_frames=custom["frames"] if custom else MESSAGE_FRAMES,
        fixed_timeout_us=fixed,
        policies=list(POLICIES),
        timeouts=list(TIMEOUTS),
        window_caps=list(WINDOW_CAPS),
        pauses_us=list(PAUSES_US),
        intro=INTRO,
        estimate_note=ESTIMATE_NOTE,
        steps=[_step(scenario, s, custom) for s in trace],
        sources=SOURCES,
    )
