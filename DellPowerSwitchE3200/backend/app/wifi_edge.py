"""Which Multigig speed a Wi-Fi 7 access point fills on the E3248PXE, and how
many of them the uplinks carry (DCI-338).

Pure, like the engine. The physics is ``twinkit.wifi``; the derivation, what
was read and what is an estimate is ``../../spec_wifi.md``. The access point
is a generic dual-radio Wi-Fi 7 one: no maker is named and none of its figures
is Dell's. Every result is an estimate.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Literal

from pydantic import ConfigDict, Field

from twinkit.models import CamelModel
from twinkit.wifi import (
    DEFAULT_MAC,
    DUAL_RADIO,
    Cell,
    cell_goodput,
    cell_sample,
    ethernet_ip_goodput_gbps,
    fairness,
    link,
    mcs_for,
    phy_rate_mbps,
    port_verdict,
    rings,
    saturation_goodput,
    snr_db,
    uplink_overflow,
)

from .leveling import L

#: The E3248PXE-ON as this twin's catalog lists it (not re-read from Dell for
#: this page): 48 Multigig ports, four 25 GbE front uplinks, two 100 GbE rear.
PORTS = 48
PORT_SPEEDS_GBE = (2.5, 5.0, 10.0)
FRONT_UPLINK_GBPS = 4 * 25.0
REAR_UPLINK_GBPS = 2 * 100.0
LAYOUTS = 400
#: The sensitivity sweep's corners.
SWEEP_EXPONENTS = (3.0, 3.5, 4.0)
SWEEP_WINDOWS = (64, 256, 1024)
PREAMBLE_SWING = 0.2


class WifiRequest(CamelModel):
    # A body with a field this model does not know is refused, so a PoE
    # planner body is never read as an all-defaults Wi-Fi request.
    model_config = ConfigDict(**CamelModel.model_config, extra="forbid")

    radius_m: float = Field(12, ge=3, le=25)
    #: Clients on each radio.
    clients: int = Field(15, ge=1, le=40)
    window: Literal[64, 256, 1024] = 256
    fairness: Literal["frame", "airtime"] = "airtime"
    port_gbe: Literal[2.5, 5, 10] = 5
    #: Chance one access point is at its peak in the busy hour.
    q: float = Field(0.3, ge=0, le=1)
    #: How much the peaks move together (pairwise correlation).
    rho: float = Field(0, ge=0, le=0.9)
    rear_uplinks: bool = False
    seed: int = Field(338, ge=1, le=9999)


class RingOut(CamelModel):
    #: None where not even the lowest rate holds.
    mcs: int | None
    inner_m: float
    outer_m: float
    share_pct: float
    rate_mbps: float


class ClientDot(CamelModel):
    x_m: float
    y_m: float
    mcs: int | None


class RadioResult(CamelModel):
    band_ghz: int
    width_mhz: int
    frame_mbps: float
    airtime_mbps: float
    edge_snr_db: float
    edge_mcs: int | None
    rings: list[RingOut]
    #: One seeded layout, for the drawing.
    clients: list[ClientDot]


class PortRow(CamelModel):
    port_gbe: float
    ip_goodput_gbps: float
    fits: bool
    headroom_pct: float
    #: Share of the seeded layouts whose goodput is above this port.
    layouts_over_pct: float


class UplinkOut(CamelModel):
    capacity_gbps: float
    ip_goodput_gbps: float
    peak_gbps: float
    all_peaking_gbps: float
    k_max: int
    p_overflow: float
    #: The same with independent peaks, for comparison.
    p_overflow_independent: float
    mean_peaking: float


class OverflowPoint(CamelModel):
    q: float
    p_overflow: float


class SweepRow(CamelModel):
    path_exp: float
    window: int
    ap_mbps: float
    #: The slowest Multigig speed that carries it.
    smallest_port_gbe: float


class WifiReport(CamelModel):
    request: WifiRequest
    radios: list[RadioResult]
    ap_frame_mbps: float
    ap_airtime_mbps: float
    #: Under the requested scheduler.
    ap_mbps: float
    ports: list[PortRow]
    smallest_port_gbe: float
    uplink: UplinkOut
    overflow_by_q: list[OverflowPoint]
    sweep: list[SweepRow]
    #: ap_mbps with the preamble 20% shorter and 20% longer.
    preamble_low_mbps: float
    preamble_high_mbps: float


class ContentionRow(CamelModel):
    stations: int
    collision_p: float
    goodput_mbps: float
    share_of_phy: float


class WindowRow(CamelModel):
    window: int
    mpdus: int
    efficiency: float


class SlowClient(CamelModel):
    fast_clients: int
    frame_mbps: float
    airtime_mbps: float
    penalty_pct: float
    slowest_air_share_pct: float
    slowest_bit_share_pct: float


class WifiPreset(CamelModel):
    id: str
    title: str
    request: WifiRequest


class WifiExplain(CamelModel):
    id: str
    title: str
    equation: str
    text: str


class WifiSource(CamelModel):
    label: str
    url: str


class WifiPage(CamelModel):
    report: WifiReport
    presets: list[WifiPreset]
    contention: list[ContentionRow]
    windows: list[WindowRow]
    slow_client: SlowClient
    explains: list[WifiExplain]
    notes: list[str]
    sources: list[WifiSource]


EXPLAINS = [
    WifiExplain(
        id="phy",
        title="Distance sets the rate",
        equation="SNR = P_tx - PL(d) - noise;  PL(d) = 20 log10(4 pi f / c) + 10 n log10(d)",
        text=L(
            standard=(
                "Signal falls with distance, and the radio uses the densest coding "
                "the remaining signal-to-noise ratio supports. A 320 MHz channel "
                "carries twice the rate of a 160 MHz one at the same coding, and "
                "lets in twice the noise."
            ),
            novice=(
                "The farther a laptop sits from the access point, the weaker the "
                "signal it hears. A weak signal has to be sent more slowly to be "
                "understood. So the clients near the access point get the high "
                "speeds and the ones at the edge of the room get much lower ones."
            ),
            expert="Log-distance loss, n = 3.5; highest MCS whose minimum SNR is met.",
        ),
    ),
    WifiExplain(
        id="mac",
        title="One transmission and what it costs",
        equation="T = T_pre + k x 1544 x 8 / R + SIFS + T_BA + AIFS + backoff",
        text=L(
            standard=(
                "Each turn on the air sends k frames at once, up to the Block Ack "
                "window or 5.484 ms, behind a fixed preamble and ahead of an "
                "acknowledgement and a wait. The fixed part is the same at every "
                "rate, so it costs a fast link a larger share."
            ),
            novice=(
                "Every time the access point talks it spends a fixed moment on "
                "setup and on waiting for a reply. Sending many packets in one go "
                "spreads that fixed cost over more data. The fastest links finish "
                "their packets so quickly that the fixed part is a big slice."
            ),
            expert="A-MPDU of k = min(W_ba, floor(T_max R / 12,352)) plus fixed overhead.",
        ),
    ),
    WifiExplain(
        id="contention",
        title="Stations that all want to talk",
        equation="tau = 2(1-2p) / ((1-2p)(W+1) + pW(1-(2p)^m));  p = 1 - (1-tau)^(n-1)",
        text=L(
            standard=(
                "Bianchi's model of n saturated stations: each transmits in a slot "
                "with probability tau and collides with probability p, and the two "
                "fix each other. Downlink from one access point has no rival; "
                "uplink-heavy periods lose up to a third to collisions."
            ),
            novice=(
                "When many devices try to send at once they sometimes talk over "
                "each other and both have to try again. The more devices sending, "
                "the more air is wasted this way. The access point sending to "
                "everyone is one talker, so it loses almost none."
            ),
            expert="Bianchi 2000 fixed point, W = 16, m = 6, T_c = T_s (no RTS/CTS).",
        ),
    ),
    WifiExplain(
        id="fairness",
        title="The slow client",
        equation="per-frame: sum(bits) / sum(T)    airtime: mean(bits_i / T_i)",
        text=L(
            standard=(
                "If every client gets one transmission a round, a slow client's "
                "long transmission takes air from everyone. If every client gets "
                "equal air, each runs at its own rate. The 5.484 ms limit keeps "
                "the penalty far below the gap in rates."
            ),
            novice=(
                "A laptop far away needs more time to receive the same amount. If "
                "everyone takes turns by packets, that laptop's long turns slow "
                "the whole room. If everyone takes turns by time, it only slows "
                "itself."
            ),
            expert="Round-robin TXOPs against equal airtime; T_max bounds the anomaly.",
        ),
    ),
    WifiExplain(
        id="port",
        title="The port behind the access point",
        equation="IP goodput = port rate x 1500 / 1538",
        text=L(
            standard=(
                "Everything the access point sends arrives over one Ethernet port. "
                "A 1,500-byte packet occupies 1,538 bytes of wire, so 2.5, 5 and "
                "10 GbE carry 2.44, 4.88 and 9.75 Gb/s of it. A port below the "
                "radios' goodput is the limit."
            ),
            novice=(
                "The access point gets its data through one cable from the switch. "
                "If the radios could send more than that cable carries, the cable "
                "is what holds the Wi-Fi back, and a faster setting on the same "
                "socket fixes it."
            ),
            expert="Port caps the AP when radio goodput > rate x 1500/1538.",
        ),
    ),
    WifiExplain(
        id="uplink",
        title="Forty-eight of them on the uplinks",
        equation="P_over = P(more than floor(capacity / peak) of 48 peak together)",
        text=L(
            standard=(
                "Each access point is at its peak with probability q in the busy "
                "hour. Independent peaks give a binomial count; peaks that move "
                "together (a full lecture hall) are a beta-binomial with pairwise "
                "correlation rho, and overflow far sooner."
            ),
            novice=(
                "The switch's links to the rest of the network carry less than all "
                "48 sockets could ask for at once. That is fine while only some "
                "access points are busy at the same moment. When a whole building "
                "gets busy together it stops being fine."
            ),
            expert="Binomial tail; beta-binomial for common-mode load, correlation rho.",
        ),
    ),
]

NOTES = [
    L(
        standard=(
            "Estimates: the minimum signal-to-noise ratio for each rate, 20 dBm "
            "transmit power, a 7 dB noise figure, the path-loss exponent 3.5, the "
            "52 us preamble, the 32 us Block Ack and the 5.484 ms limit. The rate "
            "table, slot, SIFS and contention window are the published 802.11 "
            "values."
        ),
        novice=(
            "Many inputs here are informed guesses: how strong a signal each speed "
            "needs, how quickly walls and furniture weaken it, and a few timings. "
            "That is why the page also shows how the answer moves when those "
            "guesses move."
        ),
        expert="Estimates: SNR table, P_tx, NF, n, T_pre, T_BA, T_max. Sourced: rates, slot, SIFS, CW.",
    ),
    L(
        standard=(
            "Left out: MU-MIMO, OFDMA, multi-link operation, hidden nodes and "
            "rate-adaptation error. Queues are always full, which is the peak and "
            "not the average. The access point is a generic one, no maker's."
        ),
        novice=(
            "This is the most the access point could send with every client asking "
            "for as much as it can get. A normal office hour is far below that. "
            "Some newer tricks that share the air more cleverly are not modelled."
        ),
        expert="No MU-MIMO/OFDMA/MLO, no hidden nodes; saturated queues; generic AP.",
    ),
    L(
        standard=(
            "The port mix (48 Multigig, four 25 GbE, two 100 GbE) is this twin's "
            "catalog entry for the E3248PXE-ON and was not re-read from Dell for "
            "this page. The busy-hour probability q is a guess, so no overflow "
            "figure is shown without it."
        ),
        novice=(
            "How often an access point is truly busy is not known in advance, so "
            "the page asks you to choose it and shows how the answer changes. The "
            "switch's socket counts come from this app's own product list."
        ),
        expert="Port mix from the twin's catalog, not re-read. q is an input, not a finding.",
    ),
]

#: What was read for the constants (2026-12-19). The minimum-SNR table, the
#: path-loss exponent and the frame timings beyond slot and SIFS have no source
#: here and are estimates.
SOURCES = [
    WifiSource(
        label="Wi-Fi 6 (Wikipedia): rate table for MCS 0 to 11, 12.8 us symbol, 0.8 us guard interval",
        url="https://en.wikipedia.org/wiki/Wi-Fi_6",
    ),
    WifiSource(
        label="Wi-Fi 7 (Wikipedia): 4096-QAM rates for MCS 12 and 13 at 160 and 320 MHz",
        url="https://en.wikipedia.org/wiki/Wi-Fi_7",
    ),
    WifiSource(
        label="IEEE 802.11e-2005 (Wikipedia): best-effort CWmin 15, CWmax 1023, AIFSN 3",
        url="https://en.wikipedia.org/wiki/IEEE_802.11e-2005",
    ),
    WifiSource(
        label="Short Interframe Space (Wikipedia): SIFS 16 us for 802.11ax and 802.11be",
        url="https://en.wikipedia.org/wiki/Short_Interframe_Space",
    ),
    WifiSource(
        label="DCF Interframe Space (Wikipedia): 9 us slot at 5 GHz",
        url="https://en.wikipedia.org/wiki/DCF_Interframe_Space",
    ),
]

PRESETS = [
    WifiPreset(id="office-12m", title="12 m cells", request=WifiRequest()),
    WifiPreset(
        id="dense-8m",
        title="8 m cells, 1,024-frame window",
        request=WifiRequest(radius_m=8, window=1024),
    ),
    WifiPreset(
        id="older-clients",
        title="15 m cells, 64-frame window",
        request=WifiRequest(radius_m=15, window=64, port_gbe=2.5),
    ),
    WifiPreset(
        id="lecture-hall",
        title="Peaks that move together",
        request=WifiRequest(q=0.4, rho=0.3),
    ),
]


def _mac(request: WifiRequest, t_pre_scale: float = 1.0, window: int | None = None):
    return replace(
        DEFAULT_MAC,
        ba_window=window or request.window,
        t_pre_us=DEFAULT_MAC.t_pre_us * t_pre_scale,
    )


def ap_goodput(request: WifiRequest, path_exp: float | None = None,
               window: int | None = None, t_pre_scale: float = 1.0) -> tuple[float, float]:
    """(per-frame, airtime-fair) mean downlink goodput of both radios, Mb/s."""
    mac = _mac(request, t_pre_scale, window)
    cell = Cell(request.radius_m, request.clients, request.seed)
    frame = airtime = 0.0
    for radio in DUAL_RADIO:
        if path_exp is not None:
            radio = replace(radio, path_exp=path_exp)
        got = cell_goodput(cell, radio, mac)
        frame += got.frame_mbps
        airtime += got.airtime_mbps
    return frame, airtime


def _pick(request: WifiRequest, pair: tuple[float, float]) -> float:
    return pair[0] if request.fairness == "frame" else pair[1]


def smallest_port(ap_mbps: float) -> float:
    for speed in PORT_SPEEDS_GBE:
        if port_verdict(ap_mbps, speed).fits:
            return speed
    return PORT_SPEEDS_GBE[-1]


def uplink_capacity_gbps(request: WifiRequest) -> float:
    return FRONT_UPLINK_GBPS + (REAR_UPLINK_GBPS if request.rear_uplinks else 0.0)


def report(request: WifiRequest) -> WifiReport:
    mac = _mac(request)
    cell = Cell(request.radius_m, request.clients, request.seed)
    radios: list[RadioResult] = []
    per_layout = [0.0] * LAYOUTS
    for radio in DUAL_RADIO:
        got = cell_goodput(cell, radio, mac)
        sample = cell_sample(cell, radio, mac, LAYOUTS)
        drawn = sample.frame_mbps if request.fairness == "frame" else sample.airtime_mbps
        per_layout = [a + b for a, b in zip(per_layout, drawn)]
        radios.append(RadioResult(
            band_ghz=radio.band_ghz,
            width_mhz=radio.width_mhz,
            frame_mbps=got.frame_mbps,
            airtime_mbps=got.airtime_mbps,
            edge_snr_db=snr_db(request.radius_m, radio),
            edge_mcs=mcs_for(request.radius_m, radio),
            rings=[
                RingOut(mcs=r.mcs, inner_m=r.inner_m, outer_m=r.outer_m,
                        share_pct=100 * r.share, rate_mbps=r.rate_mbps)
                for r in rings(request.radius_m, radio)
            ],
            clients=[
                ClientDot(x_m=p.distance_m * math.cos(p.angle_rad), y_m=p.distance_m * math.sin(p.angle_rad), mcs=p.mcs)
                for p in sample.first
            ],
        ))
    frame = sum(r.frame_mbps for r in radios)
    airtime = sum(r.airtime_mbps for r in radios)
    ap = _pick(request, (frame, airtime))

    ports = []
    for speed in PORT_SPEEDS_GBE:
        verdict = port_verdict(ap, speed)
        over = sum(1 for v in per_layout if v / 1000 > verdict.ip_goodput_gbps)
        ports.append(PortRow(
            port_gbe=speed, ip_goodput_gbps=verdict.ip_goodput_gbps, fits=verdict.fits,
            headroom_pct=verdict.headroom_pct, layouts_over_pct=100 * over / LAYOUTS,
        ))

    # What one access point can put on the uplinks: its radios' goodput, or
    # its port's if that is lower. Both sides are counted in IP bytes.
    peak = min(ap / 1000, ethernet_ip_goodput_gbps(request.port_gbe))
    capacity = uplink_capacity_gbps(request)
    usable = ethernet_ip_goodput_gbps(capacity)
    up = uplink_overflow(PORTS, peak, request.q, usable, request.rho)
    alone = uplink_overflow(PORTS, peak, request.q, usable, 0.0)

    sweep = []
    for exponent in SWEEP_EXPONENTS:
        for window in SWEEP_WINDOWS:
            value = _pick(request, ap_goodput(request, exponent, window))
            sweep.append(SweepRow(path_exp=exponent, window=window, ap_mbps=value,
                                  smallest_port_gbe=smallest_port(value)))
    return WifiReport(
        request=request,
        radios=radios,
        ap_frame_mbps=frame,
        ap_airtime_mbps=airtime,
        ap_mbps=ap,
        ports=ports,
        smallest_port_gbe=smallest_port(ap),
        uplink=UplinkOut(
            capacity_gbps=capacity, ip_goodput_gbps=usable, peak_gbps=peak,
            all_peaking_gbps=PORTS * peak, k_max=up.k_max, p_overflow=up.p_overflow,
            p_overflow_independent=alone.p_overflow, mean_peaking=up.mean_peaking,
        ),
        overflow_by_q=[
            OverflowPoint(q=q / 10, p_overflow=uplink_overflow(PORTS, peak, q / 10, usable, request.rho).p_overflow)
            for q in range(1, 10)
        ],
        sweep=sweep,
        # A shorter preamble means more goodput, so "low" preamble is the high figure.
        preamble_low_mbps=_pick(request, ap_goodput(request, t_pre_scale=1 - PREAMBLE_SWING)),
        preamble_high_mbps=_pick(request, ap_goodput(request, t_pre_scale=1 + PREAMBLE_SWING)),
    )


# --- the fixed tables the page shows beside the planner ---------------------

_FAST = phy_rate_mbps(13, DUAL_RADIO[0])
_SLOW = phy_rate_mbps(0, DUAL_RADIO[0])


def contention() -> list[ContentionRow]:
    """Uplink, every station saturated at MCS 13 on 160 MHz."""
    out = []
    for n in (1, 5, 10, 20, 40):
        s = saturation_goodput(n, _FAST)
        out.append(ContentionRow(stations=n, collision_p=s.collision_p,
                                 goodput_mbps=s.goodput_mbps, share_of_phy=s.share_of_phy))
    return out


def windows() -> list[WindowRow]:
    """MCS 13 on 320 MHz, one access point to one client."""
    rate = phy_rate_mbps(13, DUAL_RADIO[1])
    out = []
    for window in SWEEP_WINDOWS:
        one = link(rate, replace(DEFAULT_MAC, ba_window=window))
        out.append(WindowRow(window=window, mpdus=one.mpdus, efficiency=one.efficiency))
    return out


def slow_client() -> SlowClient:
    """Nine clients at MCS 13 and one at MCS 0, 160 MHz, 256-frame window."""
    f = fairness([_FAST] * 9 + [_SLOW])
    return SlowClient(
        fast_clients=9, frame_mbps=f.frame_mbps, airtime_mbps=f.airtime_mbps,
        penalty_pct=100 * (1 - f.frame_mbps / f.airtime_mbps),
        slowest_air_share_pct=100 * f.slowest_air_share,
        slowest_bit_share_pct=100 * f.slowest_bit_share,
    )


def wifi_page() -> WifiPage:
    return WifiPage(
        report=report(WifiRequest()),
        presets=PRESETS,
        contention=contention(),
        windows=windows(),
        slow_client=slow_client(),
        explains=EXPLAINS,
        notes=NOTES,
        sources=SOURCES,
    )


# --- the boot trace's wifi-edge scenario ------------------------------------

class WifiShare(CamelModel):
    ap_goodput_mbps: float
    port_gbe: float
    port_headroom_pct: float
    uplink_k_max: int
    uplink_overflow_p: float
    busy_q: float


def boot_share() -> WifiShare:
    """The planner's opening answer, for the boot trace's last steps."""
    r = report(WifiRequest())
    port = next(p for p in r.ports if p.port_gbe == r.smallest_port_gbe)
    return WifiShare(
        ap_goodput_mbps=r.ap_mbps, port_gbe=port.port_gbe, port_headroom_pct=port.headroom_pct,
        uplink_k_max=r.uplink.k_max, uplink_overflow_p=r.uplink.p_overflow, busy_q=r.request.q,
    )
