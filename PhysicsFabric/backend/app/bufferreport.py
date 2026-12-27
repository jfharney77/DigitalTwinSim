"""Static slices against the dynamic threshold, as a table (DCI-139). Pure:
built from ``buffer``, ``rocecc`` and the constants for one leaf's build.

The table is for an incast: N senders into one receiver, arriving through the
leaf's spine uplinks. One row for static slices and one per alpha the UI's
slider can take."""

from __future__ import annotations

from . import buffer, rocecc
from .constants import CONSTANTS, value as C
from .engine import dcqcn_params, ecn_profile, incast_geometry, lossless_ports, pfc_params
from .models import BufferQuery, BufferReport, BufferRow, FabricConfig


def _mb(kb: float) -> float:
    return round(kb / 1000.0, 2)


def buffer_report(query: BufferQuery) -> BufferReport:
    cfg = FabricConfig(
        product="sn6000", lossless_roce=True,
        spines=query.spines, endpoints_per_leaf=query.endpoints_per_leaf,
        downlink_gbps=query.downlink_gbps, uplink_gbps=query.uplink_gbps,
        cnp_interval_us=query.cnp_interval_us,
    )
    c, hot, in_gbps = incast_geometry(cfg, cfg.spines)
    ecn, dq, pfc = ecn_profile(), dcqcn_params(cfg), pfc_params()
    ports = lossless_ports(cfg)
    headroom = rocecc.headroom_kb(in_gbps, pfc)
    b_kb = pfc.shared_buffer_mb * 1000.0
    pool = buffer.shared_pool(b_kb, ports, headroom)
    slice_kb = buffer.port_xoff("static", b_kb, ports, headroom, 1.0, hot)

    def first(policy: str, alpha: float) -> int | None:
        return buffer.first_pause(
            policy, b_kb, ports, headroom, alpha,
            lambda n: rocecc.incast_peak_kb(n, c, ecn, dq),
            ingress_cap=hot, max_senders=rocecc.MAX_SENDERS,
        )

    static = BufferRow(
        policy="static", alpha=None,
        xoff_mb=_mb(slice_kb), one_port_mb=_mb(slice_kb), reserve_mb=None,
        victim_fill_mb=_mb(slice_kb), first_pause=first("static", 1.0),
        crossover_ports=None,
    )
    dynamic = [
        BufferRow(
            policy="dynamic", alpha=a,
            xoff_mb=_mb(buffer.dt_xoff(pool, a, hot)),
            one_port_mb=_mb(buffer.dt_xoff(pool, a, 1)),
            reserve_mb=_mb(buffer.dt_steady(pool, a, hot)[1]),
            victim_fill_mb=_mb(buffer.victim_fill(pool, a, hot)),
            first_pause=first("dynamic", a),
            crossover_ports=round(buffer.crossover_ports(ports, a), 3),
        )
        for a in buffer.ALPHA_STEPS
    ]
    return BufferReport(
        shared_buffer_mb=pfc.shared_buffer_mb,
        buffer_estimated=CONSTANTS["pfc_shared_buffer_mb"].estimated,
        alpha_estimated=CONSTANTS["pfc_dt_alpha"].estimated,
        default_alpha=C("pfc_dt_alpha"),
        lossless_ports=ports,
        headroom_kb=round(headroom, 1),
        pool_mb=_mb(pool),
        hot_ports=hot,
        link_gbps=c,
        max_senders=rocecc.MAX_SENDERS,
        static=static,
        dynamic=dynamic,
    )
