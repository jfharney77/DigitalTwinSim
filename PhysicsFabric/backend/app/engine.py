"""Pure flow-level fabric engine (physics_specs/03). No packets — per-
link utilization is computed from routed flow demand, and the two core
lessons are first-class mechanics:

1. **Oversubscription**: downlink ÷ uplink capacity per leaf; congestion
   appears exactly where the ratio predicts.
2. **Congestion → latency/loss**: past ~90% utilization the queue-delay
   curve rises on the same 1/(1−ρ) shape as the storage engine; past
   100% demand the three personalities diverge — Ethernet drops,
   lossless Ethernet pauses (and spreads), InfiniBand stalls senders by
   credit and *cannot* drop.

The gray-failure event is the adversarial bit, and since DCI-033 it is a
margin dial rather than a loss constant: the sick link is given an SNR margin
against the FEC's design threshold, and ``twinkit.linkphy`` carries that through PAM4
symbol errors, the RS(544,514) codeword failure probability and the frame loss
ratio to the goodput left after retransmission. Every status light stays
green; the FEC counters in ``link_health`` are the instrument that sees it.
"""

from __future__ import annotations

import math

from twinkit import linkphy

from . import buffer, polarization, rocecc
from . import ecmp as ecmp_model
from .constants import GRAY_LINK_LEAF, GRAY_LINK_SPINE
from .constants import value as C
from .models import (
    CongestionEpisode,
    DcqcnParams,
    DrainAdvice,
    EcmpState,
    EcnProfile,
    FabricConfig,
    JobState,
    PfcParams,
    PfcReadout,
    LinkHealthState,
    LogEntry,
    Scenario,
    SimState,
    Summary,
    Workload,
)

DT = 1.0


def oversub_ratio(cfg: FabricConfig) -> float:
    down = cfg.endpoints_per_leaf * cfg.downlink_gbps
    up = cfg.spines * cfg.uplink_gbps
    return down / up if up else 99.0


def poe_demand_w(cfg: FabricConfig) -> float:
    return (
        cfg.poe_aps * C("poe_ap_w")
        + cfg.poe_cameras * C("poe_camera_w")
        + cfg.poe_phones * C("poe_phone_w")
    )


def switch_power_w(cfg: FabricConfig, spines_alive: int) -> tuple[float, float, float]:
    """(total, optics, asic) fabric power."""
    if cfg.product == "e3200":
        base = (cfg.leaves + 1) * C("campus_switch_base_w")
        return base, 0.0, base
    switches = spines_alive + cfg.leaves
    ports = (
        spines_alive * cfg.leaves          # spine-side leaf links
        + cfg.leaves * spines_alive        # leaf uplinks
        + cfg.leaves * cfg.endpoints_per_leaf
    )
    if cfg.lag_members > 1:
        # DCI-393: a LAG is that many wires, each with an optic at both ends.
        ports += 2 * spines_alive * cfg.leaves * (cfg.lag_members - 1)
    optic_w = C("optic_cpo_w") if cfg.cpo_optics else C("optic_pluggable_w")
    optics = ports * optic_w
    asic = switches * C("asic_base_w")
    return optics + asic, optics, asic


# --- The gray link (DCI-033) ------------------------------------------------

MARGIN_MIN_DB = -3.0
MARGIN_MAX_DB = 3.0


def gray_margin_db(value: float | None) -> float:
    """The margin a gray-failure event sets: the event's value in dB, clamped
    to the modelled range and rounded to 0.01 dB (the resolution the trace
    reports, so the margin shown is the margin used), or the default when
    the event carries none (or carries something that is not a number)."""
    if value is None or value != value or value in (float("inf"), float("-inf")):
        return C("gray_margin_db")
    return round(max(MARGIN_MIN_DB, min(MARGIN_MAX_DB, float(value))), 2)


def fec_code() -> linkphy.FecCode:
    return linkphy.FecCode(
        n=int(C("fec_n")), k=int(C("fec_k")),
        bits_per_symbol=int(C("fec_symbol_bits")),
    )


def lane_phy() -> linkphy.LanePhy:
    return linkphy.LanePhy(
        line_rate_gbps=C("lane_line_rate_gbps"), ber_thr=C("ber_threshold"),
    )


def port_lanes(cfg: FabricConfig) -> int:
    """Electrical lanes on one uplink port, at 100 Gb/s per lane."""
    return max(1, round(cfg.uplink_gbps / C("lane_gbps")))


def window_frames(cfg: FabricConfig) -> float:
    """Frames in flight on the uplink: its bandwidth-delay product over the
    frame's payload. What go-back-N resends for each frame it loses."""
    bdp_bytes = cfg.uplink_gbps * 1e9 * C("gbn_window_rtt_us") * 1e-6 / 8.0
    return bdp_bytes / C("roce_payload_bytes")


def gray_link_health(cfg: FabricConfig, margin_db: float) -> linkphy.LinkHealth:
    return linkphy.link_health(
        margin_db, lane_phy(), fec_code(),
        frame_bytes=int(C("roce_payload_bytes") + C("roce_header_bytes")),
        window_frames=window_frames(cfg),
    )


def _sig(x: float, digits: int = 4) -> float:
    return float(f"{x:.{digits}g}")


def link_health_state(
    cfg: FabricConfig, margin_db: float, h: linkphy.LinkHealth
) -> LinkHealthState:
    lanes = port_lanes(cfg)
    selective = cfg.selective_retransmit
    return LinkHealthState(
        margin_db=round(margin_db, 2),
        pre_fec_ber=_sig(h.pre_fec_ber),
        mean_corrected_per_codeword=_sig(h.mean_corrected_per_cw),
        corrected_symbols_per_s=_sig(lanes * h.corrected_symbols_per_s),
        uncorrectable_codewords_per_s=_sig(lanes * h.hist_per_s[-1]),
        codeword_histogram_per_s=[_sig(lanes * v, 3) for v in h.hist_per_s],
        frame_loss_ratio=_sig(h.flr),
        goodput_go_back_n=round(h.goodput_gbn, 6),
        goodput_selective=round(h.goodput_sr, 6),
        goodput_factor=round(h.goodput_sr if selective else h.goodput_gbn, 6),
        retransmit="selective" if selective else "go-back-n",
        window_frames=round(window_frames(cfg), 1),
        lanes=lanes,
        state=linkphy.lane_state(
            margin_db, mu_watch=C("margin_watch_db"), mu_drain=C("margin_drain_db"),
        ),
    )


def _gray_log(margin_db: float, h: linkphy.LinkHealth) -> str:
    if h.flr < 1e-9:
        return (
            f"(nothing logged by the fabric: a link's margin fell to "
            f"{margin_db:+.2f} dB; FEC still corrects every codeword)"
        )
    return (
        f"(nothing logged by the fabric: a link fell to {margin_db:+.2f} dB "
        f"of margin and began silently losing {100.0 * h.flr:.2g}% of its frames)"
    )


# --- Where the gray link runs, and what a queue costs (DCI-106) -------------


def gray_link_spine(cfg: FabricConfig) -> int:
    """The spine the gray link lands on: the chosen one, or the last spine a
    smaller fabric has."""
    return min(GRAY_LINK_SPINE, cfg.spines - 1)


def gray_link_key(cfg: FabricConfig) -> str:
    """The ``link_load`` key of the link a gray failure makes sick. A fixed,
    deliberate choice (``constants.GRAY_LINK_KEY`` on any fabric with three or
    more spines): not the most loaded link, so load and health are seen to be
    independent."""
    return f"l{GRAY_LINK_LEAF}-s{gray_link_spine(cfg)}"


def queue_factor(util: float) -> float:
    """The engine's queue rule, the one behind ``latency_us``: 1/(1 - rho)
    past ``queue_onset``, 1 + 0.2 rho up to it, rho clamped at ``rho_clamp``.
    ``util`` is a fraction of the link, and may pass 1."""
    rho = min(util, C("rho_clamp"))
    return 1.0 / (1.0 - rho) if util > C("queue_onset") else 1.0 + rho * 0.2


def link_queue_factors(
    link_load: dict[str, float], gray_key: str | None, gray_factor: float,
) -> dict[str, float]:
    """``queue_factor`` for every link, from its drawn load. The gray link's
    load is divided by its goodput factor first: the frames it sends again
    ride the same wire."""
    out: dict[str, float] = {}
    for key, pct in link_load.items():
        util = pct / 100.0
        if key == gray_key:
            util /= max(gray_factor, C("gray_goodput_floor"))
        out[key] = round(queue_factor(util), 3)
    return out


# --- Drain or keep the gray link (DCI-109) ---------------------------------


def uses_slowest_flow_rule(wl: Workload) -> bool:
    """A synchronous step waits for its slowest flow, so all-to-all traffic
    and any collective share are judged by the sick link's own flows."""
    return wl.pattern == "alltoall" or wl.collective_pct > 0


def drain_advice(
    rho: float, spines: int, goodput: float, slowest: bool, drained: bool,
    drain_margin_db: float | None,
) -> DrainAdvice:
    """Keep the gray link or drain it, at this load and this goodput factor,
    under the engine's own queue rule. ``rho`` is the leaf's worst uplink as a
    fraction, before any drain; ``spines`` counts its live uplinks, the gray
    one included."""
    g = max(goodput, C("gray_goodput_floor"))
    keep_mean = linkphy.keep_cost_mean(rho, spines, g, queue_factor)
    keep_max = linkphy.keep_cost_slowest(rho, g, queue_factor)
    keep = keep_max if slowest else keep_mean
    survivor: float | None = None
    cost: float | None = None
    overloaded = False
    advice = "keep"
    if spines >= 2:
        survivor = linkphy.survivor_load(rho, spines)
        cost = linkphy.drain_cost(rho, spines, queue_factor)
        overloaded = survivor >= 1.0
        # What the drain would cost if the survivors stayed below the knee.
        quiet = 1.0 + 0.2 * min(survivor, C("rho_clamp"))
        if not overloaded and cost < keep:
            advice = "drain"
        elif keep > quiet:
            advice = "drain-later"
    return DrainAdvice(
        advice=advice,
        rule="slowest-flow" if slowest else "mean-flow",
        drained=drained,
        spines=spines,
        leaf_load_pct=round(100.0 * rho, 1),
        survivor_load_pct=None if survivor is None else round(100.0 * survivor, 1),
        survivors_overloaded=overloaded,
        goodput_factor=round(g, 6),
        keep_cost_mean=round(keep_mean, 3),
        keep_cost_max=round(keep_max, 3),
        keep_cost=round(keep, 3),
        drain_cost=None if cost is None else round(cost, 3),
        drain_margin_db=drain_margin_db,
    )


# --- Lossless Ethernet under overload (DCI-038) ---------------------------


def ecn_profile() -> EcnProfile:
    return EcnProfile(kmin_kb=C("ecn_kmin_kb"), kmax_kb=C("ecn_kmax_kb"), pmax=C("ecn_pmax"))


def dcqcn_params(cfg: FabricConfig) -> DcqcnParams:
    return DcqcnParams(
        cnp_interval_us=float(cfg.cnp_interval_us),
        alpha_timer_us=C("dcqcn_alpha_timer_us"),
        g=C("dcqcn_g"),
        rate_timer_us=C("dcqcn_rate_timer_us"),
        byte_counter_mb=C("dcqcn_byte_counter_mb"),
        fast_recovery_stages=int(C("dcqcn_fast_recovery_stages")),
        rai_mbps=C("dcqcn_rai_mbps"),
        feedback_delay_us=C("dcqcn_feedback_delay_us"),
    )


def pfc_params() -> PfcParams:
    return PfcParams(
        shared_buffer_mb=C("pfc_shared_buffer_mb"),
        cable_m=C("pfc_cable_m"),
        mtu_bytes=int(C("roce_payload_bytes") + C("roce_header_bytes")),
        response_us=C("pfc_response_us"),
        xon_fraction=C("pfc_xon_fraction"),
        signal_m_per_s=C("signal_m_per_s"),
    )


def lossless_ports(cfg: FabricConfig) -> int:
    """Lossless ports on one leaf: every endpoint port and every uplink."""
    return cfg.endpoints_per_leaf + cfg.spines


def incast_geometry(cfg: FabricConfig, spines_alive: int) -> tuple[float, int, float]:
    """(hot link Gb/s, ingress ports, ingress Gb/s) for N senders converging
    on one receiver on another leaf: the hot link is the receiver's port, and
    the burst enters the receiver's leaf through its live spine uplinks."""
    return float(cfg.downlink_gbps), max(1, spines_alive), float(cfg.uplink_gbps)


def buffer_alpha(cfg: FabricConfig) -> float:
    """The dynamic threshold's alpha: the build's, else the constant."""
    return float(C("pfc_dt_alpha") if cfg.buffer_alpha is None else cfg.buffer_alpha)


def pfc_readout(cfg: FabricConfig, spines_alive: int) -> PfcReadout:
    c, ingress, in_gbps = incast_geometry(cfg, spines_alive)
    ecn, dq, pfc = ecn_profile(), dcqcn_params(cfg), pfc_params()
    ports = lossless_ports(cfg)
    policy, alpha = cfg.buffer_policy, buffer_alpha(cfg)
    readout = PfcReadout(
        senders_until_pause=rocecc.senders_until_pause(
            c, ports, ecn, dq, pfc, ingress_cap=ingress, ingress_gbps=in_gbps,
            policy=policy, alpha=alpha,
        ),
        max_senders=rocecc.MAX_SENDERS,
        xoff_kb=round(rocecc.port_xoff_kb(in_gbps, ports, pfc, policy, alpha, ingress), 1),
        headroom_kb=round(rocecc.headroom_kb(in_gbps, pfc), 1),
        shared_buffer_mb=pfc.shared_buffer_mb,
        lossless_ports=ports,
        per_sender_kb=round(dq.cnp_interval_us * rocecc.kb_per_us(c), 1),
    )
    if policy == "dynamic":
        # DCI-139: the threshold with every live uplink hot, the buffer
        # still free then, and what that leaves a quiet port.
        pool = rocecc.pool_kb(in_gbps, ports, pfc)
        limit, reserve = buffer.dt_steady(pool, alpha, ingress)
        readout.alpha = alpha
        readout.hot_ports = ingress
        readout.xoff_mb = round(limit / 1000.0, 2)
        readout.reserve_mb = round(reserve / 1000.0, 2)
        readout.victim_xoff_mb = round(buffer.victim_xoff(pool, alpha, ingress) / 1000.0, 2)
        readout.victim_fill_mb = round(buffer.victim_fill(pool, alpha, ingress) / 1000.0, 2)
    return readout


def congestion_episode(
    cfg: FabricConfig, wl: Workload, spines_alive: int, worst_util: float,
    excess_fraction: float, hot_leaf_endpoints: int | None = None,
) -> CongestionEpisode:
    """The burst that opens an overloaded tick. Incast: the workload's
    senders on the receiver's port. Any other pattern: ceil(rho) senders' worth
    of line-rate traffic on the hot uplink, arriving through as many of the
    leaf's endpoint ports."""
    ecn, dq, pfc = ecn_profile(), dcqcn_params(cfg), pfc_params()
    ports = lossless_ports(cfg)
    if wl.pattern == "incast":
        n = wl.senders
        c, ingress, in_gbps = incast_geometry(cfg, spines_alive)
        ingress = min(n, ingress)
    else:
        n = max(2, min(rocecc.MAX_SENDERS, math.ceil(worst_util - 1e-9)))
        c = float(cfg.uplink_gbps)
        # A placed job (TI-068) has only its own endpoints on the hot leaf.
        ingress = min(n, hot_leaf_endpoints or cfg.endpoints_per_leaf)
        in_gbps = float(cfg.downlink_gbps)
    return rocecc.episode(
        n, c, ports, ecn, dq, pfc,
        ingress_ports=ingress, ingress_gbps=in_gbps,
        throttled_share=excess_fraction,
        policy=cfg.buffer_policy, alpha=buffer_alpha(cfg),
    )


# --- Job placement (TI-068) ------------------------------------------------


def job_active(cfg: FabricConfig, wl: Workload) -> bool:
    """A job size counts for all-to-all traffic on a leaf/spine fabric."""
    return (
        cfg.product != "e3200" and wl.pattern == "alltoall"
        and wl.job_endpoints is not None
    )


def job_leaf_endpoints(cfg: FabricConfig, wl: Workload) -> list[int]:
    """The job's endpoints on each leaf. Packed fills one leaf before the
    next; spread deals them as evenly as the count allows. A job larger than
    the fabric is clamped to it."""
    size = min(wl.job_endpoints or 0, cfg.leaves * cfg.endpoints_per_leaf)
    if wl.placement == "spread":
        base, extra = divmod(size, cfg.leaves)
        return [base + (1 if i < extra else 0) for i in range(cfg.leaves)]
    return [
        max(0, min(cfg.endpoints_per_leaf, size - i * cfg.endpoints_per_leaf))
        for i in range(cfg.leaves)
    ]


def leaf_uplink_demand(cfg: FabricConfig, wl: Workload) -> list[float]:
    """Gb/s each leaf sends up for one all-to-all job. Every endpoint sends at
    its line rate, evenly to its J - 1 peers; the n - 1 on its own leaf are
    reached without the spine, so its remote share is 1 - (n - 1)/(J - 1) =
    (J - n)/(J - 1)."""
    counts = job_leaf_endpoints(cfg, wl)
    job = sum(counts)
    return [
        n * cfg.downlink_gbps * ((job - n) / max(job - 1, 1)) for n in counts
    ]


def job_state(cfg: FabricConfig, wl: Workload, spines_alive: int) -> JobState:
    counts = job_leaf_endpoints(cfg, wl)
    up = leaf_uplink_demand(cfg, wl)
    job = sum(counts)
    remote = (job - max(counts)) / max(job - 1, 1)
    capacity = max(spines_alive, 1) * cfg.uplink_gbps
    return JobState(
        endpoints=job,
        placement=wl.placement or "packed",
        send_gbps=float(cfg.downlink_gbps),
        leaf_endpoints=counts,
        leaf_uplink_gbps=[round(v, 1) for v in up],
        crossing_gbps=round(sum(up), 1),
        remote_share_pct=round(100.0 * remote, 1),
        busiest_uplink_pct=round(100.0 * max(up) / capacity, 1),
    )


# --- Hash collisions (DCI-048) ---------------------------------------------


def flows_per_endpoint(cfg: FabricConfig, wl: Workload) -> int:
    """The workload's flows per endpoint, or the pattern's default."""
    if wl.flows_per_endpoint is not None:
        return wl.flows_per_endpoint
    if wl.pattern == "alltoall":
        return max(1, (cfg.leaves - 1) * cfg.endpoints_per_leaf)
    if wl.pattern == "elephant":
        return int(C("flows_per_endpoint_elephant"))
    return int(C("flows_per_endpoint_mice"))


def ecmp_state(
    cfg: FabricConfig, wl: Workload, spines_alive: int, adaptive: bool,
    flows: int | None = None,
) -> EcmpState:
    if flows is None:
        flows = cfg.endpoints_per_leaf * flows_per_endpoint(cfg, wl)
    s = max(1, spines_alive)
    groups = 2 * cfg.leaves
    if cfg.lag_members > 1:
        return lag_ecmp_state(cfg, s, adaptive, flows)
    static = ecmp_model.imbalance(flows, s, groups)
    imb = (
        min(static, ecmp_model.adaptive_imbalance(flows, s, int(C("adaptive_chunks"))))
        if adaptive else static
    )
    fair = flows / s
    return EcmpState(
        flows_per_group=flows,
        groups=groups,
        links_per_group=s,
        fair_flows=round(fair, 3),
        worst_link_flows=round(fair * (1.0 + static), 3),
        imbalance_static=round(static, 6),
        imbalance=round(imb, 6),
        adaptive=adaptive,
        p_no_collision=float(f"{ecmp_model.p_no_collision(flows, s, groups):.4g}"),
    )


def lag_ecmp_state(cfg: FabricConfig, s: int, adaptive: bool, flows: int) -> EcmpState:
    """DCI-393: every spine reached over a LAG of ``lag_members`` wires. A
    group's links are single wires; the leaf's LAG hash decides how many of
    them the L uplink groups can reach and the spine's how many the L
    downlink groups can. Fair share and imbalance are over all S x m wires,
    and since a wire carries uplink_gbps / m the imbalance feeds the same
    utilisation formula a single link does."""
    m = cfg.lag_members
    wires = s * m
    d_up = polarization.gcd_stage(s, m, cfg.lag_hash)
    d_down = polarization.gcd_stage(s, m, cfg.spine_lag_hash)
    n_up, n_down = wires // d_up, wires // d_down
    fair = flows / wires
    worst = polarization.expected_max(flows, n_up, n_down, cfg.leaves)
    static = worst / fair - 1.0 if flows > 0 else 0.0
    # Adaptive routing places chunks by measured load on every wire, so it
    # does not see the hash at all: the DCI-048 bound over all S x m wires.
    imb = (
        min(static, ecmp_model.adaptive_imbalance(flows, wires, int(C("adaptive_chunks"))))
        if adaptive else static
    )
    even = polarization.p_even(flows, wires, n_up, n_down, cfg.leaves)
    # What carries traffic now. Adaptive routing reaches every wire whatever
    # the hash is; ``polarization_gcd`` stays the hash's own figure.
    up_hash = "other-polynomial" if adaptive else cfg.lag_hash
    down_hash = "other-polynomial" if adaptive else cfg.spine_lag_hash
    used_up = 1.0 if adaptive else 1.0 / d_up
    used_down = 1.0 if adaptive else 1.0 / d_down
    return EcmpState(
        flows_per_group=flows,
        groups=2 * cfg.leaves,
        links_per_group=wires,
        fair_flows=round(fair, 3),
        worst_link_flows=round(worst, 3),
        imbalance_static=round(static, 6),
        imbalance=round(imb, 6),
        adaptive=adaptive,
        p_no_collision=float(f"{even:.4g}"),
        lag_members=m,
        lag_hash=cfg.lag_hash,
        spine_lag_hash=cfg.spine_lag_hash,
        polarization_gcd=d_up,
        downlink_polarization_gcd=d_down,
        wires_used_fraction=round(used_up, 6),
        downlink_wires_used_fraction=round(used_down, 6),
        effective_links_per_group=n_up,
        downlink_effective_links_per_group=n_down,
        approximate=(
            polarization.is_approximate(s, m, cfg.lag_hash)
            or polarization.is_approximate(s, m, cfg.spine_lag_hash)
        ),
        lit_members=[list(x) for x in polarization.lit_members(s, m, up_hash)],
        downlink_lit_members=[
            list(x) for x in polarization.lit_members(s, m, down_hash)],
    )


def lag_reach_note(cfg: FabricConfig, spines_alive: int) -> str:
    """DCI-393: what the leaf's LAG hash reaches with this many spines up, for
    the log. The count changes with the spine count because gcd(S, m) does."""
    m = cfg.lag_members
    wires = spines_alive * m
    d = polarization.gcd_stage(spines_alive, m, cfg.lag_hash)
    g = math.gcd(spines_alive, m)
    if d > 1:
        return (
            f"{spines_alive} spines, {m} wires each: the LAG hash reaches "
            f"{wires // d} of a leaf's {wires} wires, gcd({spines_alive}, {m}) = {g}"
        )
    if cfg.lag_hash in ("same", "affine-seed"):
        return (
            f"{spines_alive} spines, {m} wires each: gcd({spines_alive}, {m}) = {g}, "
            f"so the LAG hash reaches all {wires} of a leaf's wires"
        )
    return (
        f"{spines_alive} spines, {m} wires each: the LAG hash is independent "
        f"of the spine choice and reaches all {wires} of a leaf's wires"
    )


def fabric_worst_util(
    cfg: FabricConfig, wl: Workload, demand: float, fair: float, imb: float,
    link_demand_scale: float, spines_alive: int, lossless: bool, ib: bool,
    drain_scale: float = 1.0,
) -> tuple[float, float]:
    """(worst link, worst uplink) as fractions of their links. The two differ
    only under lossless incast, where the hot link is the receiver's port.
    ``drain_scale`` is S/(S - 1) while the gray link's leaf runs on one uplink
    fewer (DCI-109), otherwise 1."""
    worst_link_gbps = fair * (1.0 + imb) * link_demand_scale * drain_scale
    worst_util = worst_link_gbps / cfg.uplink_gbps
    uplink_util = worst_util
    if wl.pattern == "incast" and lossless and not ib:
        # DCI-038: the hot link is the receiver's port, offered the
        # workload's senders' per-endpoint rate each.
        per_endpoint = demand * link_demand_scale / max(
            cfg.leaves * cfg.endpoints_per_leaf, 1)
        worst_util = max(
            worst_util, wl.senders * per_endpoint / cfg.downlink_gbps,
        )
    elif wl.pattern == "incast":
        hot = demand * link_demand_scale / max(cfg.leaves, 1) \
            * C("incast_concentration")
        worst_link_gbps = max(
            worst_link_gbps,
            hot / max(spines_alive, 1),
        )
        worst_util = worst_link_gbps / cfg.uplink_gbps
    return worst_util, uplink_util


def simulate(scenario: Scenario) -> tuple[list[SimState], list[LogEntry], Summary]:
    cfg = scenario.config
    wl: Workload = scenario.workload.model_copy()
    events = sorted(scenario.events, key=lambda e: e.at_s)
    p = cfg.product
    ib = p == "x800"
    lossless = ib or (p == "sn6000" and cfg.lossless_roce)

    spines_alive = cfg.spines
    adaptive = cfg.adaptive_routing
    sharp_on = cfg.sharp
    # The gray link: its SNR margin in dB, or None while every link is well.
    gray_margin: float | None = None
    gray_health: linkphy.LinkHealth | None = None
    # DCI-109: the operator has taken the gray link out of service.
    gray_drained = False
    gray_spine = gray_link_spine(cfg)
    gray_key = gray_link_key(cfg)
    drain_lines: dict[tuple[float, int, bool], float | None] = {}
    uplink_dead_until = -1.0
    dead_uplinks = 0
    psu_alive = 2 if cfg.psu_redundant else 1
    devices_total = cfg.poe_aps + cfg.poe_cameras + cfg.poe_phones

    trace: list[SimState] = []
    log: list[LogEntry] = []
    ei = 0
    peak_worst = 0.0
    total_drops = 0.0
    min_ratio = 1.0
    seconds_congested = 0
    peak_lat = 0.0

    steps = int(scenario.duration_s / DT)
    for step in range(steps + 1):
        t = int(step * DT)

        while ei < len(events) and events[ei].at_s <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-workload" and ev.workload is not None:
                wl = ev.workload.model_copy()
                log.append(LogEntry(t=t, severity="info", message="Traffic changed"))
            elif ev.action == "kill-spine":
                if spines_alive > 1:
                    spines_alive -= 1
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message="Spine lost — flows rerouted over survivors",
                    ))
                    if cfg.lag_members > 1 and p != "e3200":
                        log.append(LogEntry(
                            t=t, severity="info", message=lag_reach_note(cfg, spines_alive)))
            elif ev.action == "restore-spine":
                if spines_alive < cfg.spines:
                    spines_alive += 1
                    log.append(LogEntry(t=t, severity="info",
                                        message="Spine restored"))
                    if cfg.lag_members > 1 and p != "e3200":
                        log.append(LogEntry(
                            t=t, severity="info", message=lag_reach_note(cfg, spines_alive)))
            elif ev.action == "kill-uplink":
                dead_uplinks = min(dead_uplinks + 1, 1)
                uplink_dead_until = t + C("stp_failover_s")
                log.append(LogEntry(
                    t=t, severity="warning",
                    message="Access uplink down — STP reconverging, then one wire carries the floor",
                ))
            elif ev.action == "gray-failure":
                if p == "e3200":
                    # 1, 10 and 25 Gb/s NRZ links: not PAM4, not RS(544,514).
                    log.append(LogEntry(
                        t=t, severity="info",
                        message="Gray-link model not applied: campus links are outside the PAM4 and RS(544,514) model",
                    ))
                else:
                    gray_margin = gray_margin_db(ev.value)
                    gray_health = gray_link_health(cfg, gray_margin)
                    log.append(LogEntry(
                        t=t, severity="info",
                        message=_gray_log(gray_margin, gray_health),
                    ))
            elif ev.action == "clear-gray":
                gray_margin = None
                gray_health = None
                gray_drained = False
                log.append(LogEntry(t=t, severity="info",
                                    message="Gray link replaced"))
            elif ev.action == "drain-gray":
                if gray_margin is None:
                    log.append(LogEntry(
                        t=t, severity="info",
                        message="Drain not applied: no gray link in this fabric",
                    ))
                elif gray_spine >= spines_alive or spines_alive < 2:
                    log.append(LogEntry(
                        t=t, severity="info",
                        message="Drain not applied: the gray link's leaf has no other live uplink",
                    ))
                elif not gray_drained:
                    gray_drained = True
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message=(
                            f"Gray link {gray_key} drained: its leaf's traffic "
                            f"moved to the {spines_alive - 1} surviving uplinks"
                        ),
                    ))
            elif ev.action == "undrain-gray":
                if gray_drained:
                    gray_drained = False
                    log.append(LogEntry(
                        t=t, severity="info",
                        message=f"Gray link {gray_key} back in service",
                    ))
            elif ev.action == "toggle-adaptive":
                adaptive = not adaptive
                log.append(LogEntry(
                    t=t, severity="info",
                    message=f"Adaptive routing {'ON' if adaptive else 'OFF'}",
                ))
            elif ev.action == "toggle-sharp":
                sharp_on = not sharp_on
                log.append(LogEntry(
                    t=t, severity="info",
                    message=f"SHARP in-network collectives {'ON' if sharp_on else 'OFF'}",
                ))
            elif ev.action == "kill-psu":
                if psu_alive > 0:
                    psu_alive -= 1
                    log.append(LogEntry(
                        t=t, severity="warning",
                        message="PSU lost — PoE budget halved; low-priority devices shed",
                    ))

        demand = float(wl.demand_gbps)
        # TI-068: a placed job derives the demand, and only the part that
        # leaves its leaf reaches the uplinks. ``crossing`` is that part as a
        # share of demand: 1 for every workload without a job.
        job: JobState | None = None
        leaf_up: list[float] = []
        crossing = 1.0
        if job_active(cfg, wl):
            job = job_state(cfg, wl, spines_alive)
            leaf_up = leaf_uplink_demand(cfg, wl)
            demand = float(job.endpoints * cfg.downlink_gbps)
            crossing = sum(leaf_up) / demand

        # --- Link math ----------------------------------------------------
        if p == "e3200":
            # Campus tree: leaves = access switches, a LAG uplink pair
            # each. Losing one wire halves the pair's capacity — the
            # survivor's utilization doubles.
            uplinks = max(2 - dead_uplinks, 1)
            per_access = demand / max(cfg.leaves, 1)
            worst_util = (
                per_access / (uplinks * cfg.uplink_gbps)
                if cfg.uplink_gbps else 9.9
            )
            mean_util = per_access / (2 * cfg.uplink_gbps) if cfg.uplink_gbps else 9.9
            in_stp_outage = dead_uplinks > 0 and t < uplink_dead_until
            ecmp_now: EcmpState | None = None
            base_worst_util = worst_util
            uplink_util = worst_util
            gray_carries = False
            drain_now = False
            drain_scale = 1.0
        else:
            if job is None:
                fair = demand / max(cfg.leaves, 1) / max(spines_alive, 1)
                ecmp_now = ecmp_state(cfg, wl, spines_alive, adaptive)
                imb = ecmp_now.imbalance
            else:
                # The busiest leaf feeds the link math. Under both
                # placements that is leaf 0 (ties included), the leaf the
                # worst link and the gray link are drawn on.
                fair = max(leaf_up) / max(spines_alive, 1)
                n = max(job.leaf_endpoints)
                if fair > 0:
                    per_endpoint = wl.flows_per_endpoint or max(1, job.endpoints - n)
                    ecmp_now = ecmp_state(
                        cfg, wl, spines_alive, adaptive, n * per_endpoint)
                    imb = ecmp_now.imbalance
                else:
                    ecmp_now = None
                    imb = 0.0
            # SHARP keeps a share of collective bytes off the links.
            link_demand_scale = 1.0
            if ib and sharp_on and wl.collective_pct:
                link_demand_scale = 1.0 - (
                    wl.collective_pct / 100.0
                ) * C("sharp_link_relief")
            # The gray link carries traffic while its spine is up; a drain
            # (DCI-109) takes it out and leaves its leaf S - 1 uplinks.
            gray_carries = gray_margin is not None and gray_spine < spines_alive
            drain_now = gray_drained and gray_carries and spines_alive >= 2
            drain_scale = spines_alive / (spines_alive - 1) if drain_now else 1.0
            base_worst_util, uplink_util = fabric_worst_util(
                cfg, wl, demand, fair, imb, link_demand_scale, spines_alive,
                lossless, ib,
            )
            worst_util = base_worst_util
            if drain_now:
                worst_util, _ = fabric_worst_util(
                    cfg, wl, demand, fair, imb, link_demand_scale, spines_alive,
                    lossless, ib, drain_scale,
                )
            mean_util = fair * link_demand_scale / cfg.uplink_gbps
            if job is not None:
                mean_util = (
                    sum(leaf_up) / cfg.leaves / max(spines_alive, 1)
                    * link_demand_scale / cfg.uplink_gbps
                )
            in_stp_outage = False

        rho = min(worst_util, C("rho_clamp"))
        congested = worst_util > C("queue_onset")

        # --- Delivery / loss per personality ------------------------------
        drops_gbps = 0.0
        pauses = 0.0
        stall_us = 0.0
        episode: CongestionEpisode | None = None
        if in_stp_outage:
            delivered = 0.0
            lost = demand
        elif worst_util <= 1.0:
            delivered = demand
            lost = 0.0
        else:
            excess_fraction = (worst_util - 1.0) / worst_util
            # Only traffic that crosses the spine meets the hot uplink.
            held = excess_fraction * crossing
            if ib:
                # Credit-based: the violation is unexpressible. Senders
                # stall; the excess waits at the source.
                delivered = demand * (1.0 - held)
                lost = 0.0
                stall_us = held * 1e6
            elif lossless:
                # DCI-038: DCQCN holds the excess at the senders; PFC fires
                # only if the burst's queue share per ingress port passes
                # XOFF, and the paused ports' time is not delivered either.
                episode = congestion_episode(
                    cfg, wl, spines_alive, worst_util, held,
                    None if job is None else max(job.leaf_endpoints))
                bursts = C("incast_bursts_per_s")
                paused_gbps = episode.paused_capacity_gbps * bursts
                delivered = max(0.0, demand * (1.0 - held) - paused_gbps)
                lost = 0.0
                pauses = episode.ports_paused * bursts
            else:
                delivered = demand * (1.0 - held)
                lost = demand - delivered
                drops_gbps = lost

        # Gray link: the flows crossing it keep the goodput the margin
        # leaves them after retransmission. The drop and status counters stay
        # clean; the FEC counters in link_health do not.
        goodput_penalty = 0.0
        affected_penalty = 0.0
        gray_factor = 1.0
        health_state: LinkHealthState | None = None
        # The share of all traffic that rides the gray link's leaf uplinks.
        gray_share = 1.0 / max(cfg.leaves, 1)
        if job is not None:
            gray_share = leaf_up[GRAY_LINK_LEAF] / demand
        if gray_margin is not None and gray_health is not None:
            health_state = link_health_state(cfg, gray_margin, gray_health)
            # Drained, the sick link carries no flow, so nothing pays for it.
            # Nor does anything if a placed job sends nothing up that leaf.
            if not drain_now and gray_share > 0:
                gray_factor = health_state.goodput_factor
            if delivered > 0 and not drain_now and gray_share > 0:
                affected_penalty = 100.0 * (1.0 - gray_factor)
                goodput_penalty = gray_share * affected_penalty
                delivered *= 1.0 - goodput_penalty / 100.0

        # --- Latency & FCT -------------------------------------------------
        hops = 2 if p != "e3200" else 3
        queue_mult = queue_factor(worst_util)
        latency = hops * C("base_hop_us") * queue_mult
        if episode is not None:
            # The burst's peak queue, drained at the hot link's rate.
            latency += episode.queue_delay_us
        flow_ratio = delivered / max(demand, 1e-9)
        if job is not None:
            # The proxy follows a flow that crosses the spine, if any does.
            flow_ratio = (
                1.0 - (demand - delivered) / sum(leaf_up) if sum(leaf_up) > 0 else 1.0
            )
        eff_rate_gbps = max(flow_ratio, 0.01) * cfg.uplink_gbps
        fct = (C("fct_flow_mb") * 8.0 / 1000.0) / max(eff_rate_gbps, 0.01) \
            * queue_mult * 1000.0
        if gray_margin is not None and gray_share > 0:
            # The proxy follows a flow on the sick link: the same bytes at
            # the goodput retransmission leaves it.
            fct /= max(gray_factor, C("gray_goodput_floor"))

        # --- Collectives ---------------------------------------------------
        coll_share = wl.collective_pct / 100.0
        allreduce = delivered * coll_share
        if ib and sharp_on and coll_share:
            allreduce *= C("sharp_speedup")

        # --- PoE (E3200) ---------------------------------------------------
        budget = cfg.poe_budget_w * (1.0 if psu_alive >= 1 else 0.0)
        if cfg.product == "e3200" and psu_alive == 1 and cfg.psu_redundant:
            budget = cfg.poe_budget_w / 2.0
        demand_w = poe_demand_w(cfg)
        powered = devices_total
        if cfg.product == "e3200" and demand_w > budget:
            # Shed lowest priority first: phones, then cameras, then APs.
            deficit = demand_w - budget
            shed_phones = min(cfg.poe_phones, int(deficit / C("poe_phone_w")) + 1)
            deficit -= shed_phones * C("poe_phone_w")
            shed_cams = 0
            if deficit > 0:
                shed_cams = min(cfg.poe_cameras, int(deficit / C("poe_camera_w")) + 1)
                deficit -= shed_cams * C("poe_camera_w")
            shed_aps = 0
            if deficit > 0:
                shed_aps = min(cfg.poe_aps, int(deficit / C("poe_ap_w")) + 1)
            powered = devices_total - shed_phones - shed_cams - shed_aps

        total_w, optics_w, asic_w = switch_power_w(cfg, spines_alive)
        if cfg.product == "e3200":
            total_w += min(demand_w, budget)

        status_green = not in_stp_outage and spines_alive == cfg.spines \
            and psu_alive >= 1
        # The gray link does NOT flip the status — that's the lesson.

        # --- Map coloring --------------------------------------------------
        wl_pct = min(200.0, worst_util * 100.0)
        ml_pct = min(100.0, mean_util * 100.0)
        # The worst link as it would be with no drain: the other leaves'
        # links are drawn from this, since a drain moves one leaf's traffic.
        base_pct = min(200.0, base_worst_util * 100.0)

        # V4: per-link utilization. Deterministic skew — link (0,0)
        # carries the worst load; the rest spread between mean and worst
        # on a fixed hash-like pattern (no randomness, ever).
        link_load: dict[str, float] = {}
        if p == "e3200":
            for a in range(cfg.leaves):
                for u in range(2):
                    if dead_uplinks and u == 1 and a == 0:
                        link_load[f"a{a}-u{u}"] = 0.0
                    elif dead_uplinks and a == 0:
                        link_load[f"a{a}-u{u}"] = round(wl_pct, 1)
                    else:
                        link_load[f"a{a}-u{u}"] = round(
                            min(wl_pct, ml_pct * 2), 1
                        )
        else:
            # DCI-393: with a polarized LAG a drawn link is its lit wires,
            # which carry d times the mean over all the wires bought.
            lit_scale = 1.0
            if ecmp_now is not None and ecmp_now.wires_used_fraction is not None:
                lit_scale = 1.0 / ecmp_now.wires_used_fraction
            for l_i in range(cfg.leaves):
                for s_i in range(cfg.spines):
                    if s_i >= spines_alive:
                        link_load[f"l{l_i}-s{s_i}"] = 0.0
                    elif drain_now and l_i == GRAY_LINK_LEAF and s_i == gray_spine:
                        link_load[f"l{l_i}-s{s_i}"] = 0.0
                    elif l_i == 0 and s_i == 0:
                        link_load[f"l{l_i}-s{s_i}"] = round(wl_pct, 1)
                    else:
                        w = ((l_i * 7 + s_i * 3) % 10) / 12.0
                        low, high = ml_pct, base_pct
                        if job is not None:
                            # Each leaf carries its own share of the job: a
                            # leaf with none of it has idle uplinks.
                            low = min(200.0, 100.0 * (
                                leaf_up[l_i] / max(spines_alive, 1)
                                * link_demand_scale / cfg.uplink_gbps))
                            high = min(200.0, low * (1.0 + imb))
                        if lit_scale != 1.0:
                            low = min(200.0, low * lit_scale)
                            high = max(high, low)
                        load = low + (high - low) * w * 0.6
                        if drain_now and l_i == GRAY_LINK_LEAF:
                            # Spread evenly: each survivor carries S/(S - 1)
                            # of what it did.
                            load = min(200.0, load * drain_scale)
                        link_load[f"l{l_i}-s{s_i}"] = round(load, 1)
        if p == "e3200":
            region_load = {
                "core": round(ml_pct, 1),
                "distribution": round(ml_pct, 1),
                "access": round(wl_pct, 1),
                "devices": round(100.0 * powered / devices_total if devices_total else 0.0, 1),
                "poe": round(100.0 * min(demand_w, budget) / budget if budget else 0.0, 1),
            }
        elif p == "sn6000":
            region_load = {
                "spines": round(ml_pct, 1),
                "worst-link": round(wl_pct, 1),
                "leaves": round(ml_pct, 1),
                "endpoints": round(min(100.0, demand / max(
                    cfg.leaves * cfg.endpoints_per_leaf * cfg.downlink_gbps, 1
                ) * 100.0), 1),
                "optics": round(100.0 * optics_w / max(total_w, 1), 1),
                "telemetry": round(goodput_penalty * 2, 1),
            }
        else:
            region_load = {
                "spines": round(ml_pct, 1),
                "worst-link": round(wl_pct, 1),
                "leaves": round(ml_pct, 1),
                "endpoints": round(min(100.0, stall_us / 1e4), 1),
                "manager": round(5.0, 1),
                "sharp": round(100.0 * coll_share if sharp_on else 0.0, 1),
            }

        # DCI-106: which link is sick, and the queue rule on every link.
        gray_on_map = gray_key if gray_margin is not None else None
        link_queue = link_queue_factors(
            link_load, gray_on_map if gray_carries and not drain_now else None,
            health_state.goodput_factor if health_state is not None else 1.0,
        )

        # DCI-109: keep the gray link or drain it, at this load and margin.
        advice: DrainAdvice | None = None
        if health_state is not None and gray_carries and (gray_share > 0 or drain_now):
            slowest = uses_slowest_flow_rule(wl)
            line_key = (round(uplink_util, 9), spines_alive, slowest)
            if line_key not in drain_lines:
                # No line when the survivors could not carry the leaf at all.
                carried = linkphy.survivor_load(uplink_util, spines_alive) < 1.0
                line = None if not carried else linkphy.drain_margin(
                    uplink_util, spines_alive,
                    "slowest-flow" if slowest else "mean-flow",
                    lambda mu: max(
                        link_health_state(
                            cfg, mu, gray_link_health(cfg, mu)).goodput_factor,
                        C("gray_goodput_floor"),
                    ),
                    queue=queue_factor, lo=MARGIN_MIN_DB, hi=MARGIN_MAX_DB,
                    iterations=16,
                )
                drain_lines[line_key] = None if line is None else round(line, 3)
            advice = drain_advice(
                uplink_util, spines_alive, health_state.goodput_factor,
                slowest, drain_now, drain_lines[line_key],
            )

        state = SimState(
            t=t,
            demanded_gbps=round(demand, 1),
            delivered_gbps=round(delivered, 1),
            lost_gbps=round(lost, 2),
            dropped_pps=round(drops_gbps * C("pps_per_gbps"), 0),
            pause_events_s=round(pauses, 1),
            stall_us_per_s=round(stall_us, 0),
            worst_link_pct=round(wl_pct, 1),
            mean_link_pct=round(ml_pct, 1),
            oversub_ratio=round(oversub_ratio(cfg), 2),
            latency_us=round(latency, 2),
            fct_ms=round(fct, 2),
            allreduce_gbps=round(allreduce, 1),
            spines_alive=spines_alive,
            fabric_power_w=round(total_w, 0),
            optics_power_w=round(optics_w, 0),
            asic_power_w=round(asic_w, 0),
            status_all_green=status_green,
            goodput_penalty_pct=round(goodput_penalty, 1),
            affected_flow_penalty_pct=round(affected_penalty, 1),
            poe_budget_w=round(budget, 0),
            poe_demand_w=round(demand_w, 0),
            devices_powered=powered,
            devices_total=devices_total,
            region_load=region_load,
            link_load=link_load,
            gray_link=gray_on_map,
            link_queue_mult=link_queue,
            drain_advice=advice,
            link_health=health_state,
            ecmp=ecmp_now,
            episode=episode,
            pfc=pfc_readout(cfg, spines_alive) if lossless and not ib else None,
            job=job,
        )
        trace.append(state)

        peak_worst = max(peak_worst, wl_pct)
        total_drops += drops_gbps * DT
        if demand > 0:
            min_ratio = min(min_ratio, delivered / demand)
        if congested:
            seconds_congested += 1
        peak_lat = max(peak_lat, latency)

    last = trace[-1]
    summary = Summary(
        peak_worst_link_pct=round(peak_worst, 1),
        total_drops=round(total_drops, 2),
        min_delivered_ratio=round(min_ratio, 3),
        seconds_congested=seconds_congested,
        peak_latency_us=round(peak_lat, 1),
        fabric_power_w=last.fabric_power_w,
    )
    return trace, log, summary
