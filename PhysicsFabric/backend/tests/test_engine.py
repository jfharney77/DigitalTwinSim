"""Full-trace invariants for the fabric engine — spec 03's mechanics as
pytest: flow conservation, the oversubscription prediction, ECMP vs
adaptive routing, the three congestion personalities, SHARP's crossing
counters, the gray-failure liar, and the PoE budget."""

from __future__ import annotations

from app.anatomy import MAPS
from app.constants import value as C
from app.engine import oversub_ratio, simulate
from app.models import FabricConfig, Scenario, SimEvent, Workload
from app.presets import (
    ALLREDUCE,
    CAMPUS,
    CAMPUS_DAY,
    ELEPHANTS,
    INCAST,
    SN6000_ADAPTIVE,
    SN6000_STATIC,
    STEADY,
    X800_FABRIC,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)


def run(s: Scenario):
    return simulate(s)


# Scenario-driven: one state per tick and no narrative phases, which the
# profile says out loud. What it does check on every tick: the named clock
# advances, and the map-colouring field paints exactly the map's regions — no
# id the map does not draw, no region left grey.
# One profile per product, because each product has its own map.
def profile_for(config) -> TraceProfile:
    return TraceProfile(
        no_phases="per-tick physics trace: one state per timestep, no narrative phases",
        anatomy=MAPS[config.product],
        painted=("region_load",),
        clock="t",
    )


PROFILED_SCENARIOS = [
    Scenario(config=SN6000_STATIC, workload=ALLREDUCE, duration_s=120),
    Scenario(config=CAMPUS, workload=STEADY, duration_s=30),
    Scenario(config=X800_FABRIC, workload=STEADY, duration_s=30),
]


def test_trace_invariants():
    for s in PROFILED_SCENARIOS:
        assert_trace_invariants(run(s)[0], profile_for(s.config))
    assert_deterministic(lambda: run(PROFILED_SCENARIOS[0]))


def test_every_product_map_is_profiled():
    """The profile is per product: a product no scenario above reaches would
    have its engine-to-map contract unchecked."""
    assert {s.config.product for s in PROFILED_SCENARIOS} == set(MAPS)


def test_flow_conservation_in_drop_mode():
    """demand = delivered + lost, every tick — the fabric's conservation
    identity (drop-mode Ethernet)."""
    cfg = SN6000_STATIC.model_copy(update={"lossless_roce": False})
    wl = ALLREDUCE.model_copy(update={"demand_gbps": 60000})
    trace, _, _ = run(Scenario(config=cfg, workload=wl, duration_s=120))
    for s in trace:
        assert abs(s.demanded_gbps - s.delivered_gbps - s.lost_gbps) <= max(
            2.0, s.demanded_gbps * 0.02
        ), f"t={s.t}"
    assert any(s.dropped_pps > 0 for s in trace), "this load must drop"


def test_uncongested_fabric_delivers_everything():
    trace, _, summary = run(
        Scenario(config=SN6000_ADAPTIVE, workload=STEADY, duration_s=120)
    )
    assert summary.min_delivered_ratio >= 0.999
    assert summary.total_drops == 0
    assert all(s.worst_link_pct < 90 for s in trace)


def test_oversubscription_predicts_congestion():
    """Congestion appears exactly where the ratio predicts: a 2:1
    fabric congests when endpoint demand reaches uplink capacity."""
    cfg = SN6000_ADAPTIVE.model_copy(update={"spines": 2, "uplink_gbps": 800})
    ratio = oversub_ratio(cfg)
    assert ratio > 1.5
    at_uplink_cap = cfg.leaves * cfg.spines * cfg.uplink_gbps
    wl = STEADY.model_copy(update={"demand_gbps": int(at_uplink_cap * 1.05)})
    trace, _, _ = run(Scenario(config=cfg, workload=wl, duration_s=60))
    assert trace[-1].worst_link_pct > 95


def test_adaptive_routing_flattens_the_worst_link():
    wl = ELEPHANTS.model_copy(update={"demand_gbps": 18000})
    static, _, _ = run(Scenario(config=SN6000_STATIC, workload=wl, duration_s=60))
    adaptive, _, _ = run(Scenario(config=SN6000_ADAPTIVE, workload=wl, duration_s=60))
    assert adaptive[-1].worst_link_pct < static[-1].worst_link_pct * 0.75
    assert adaptive[-1].delivered_gbps >= static[-1].delivered_gbps
    assert adaptive[-1].fct_ms <= static[-1].fct_ms


def test_mid_run_adaptive_toggle():
    wl = ELEPHANTS.model_copy(update={"demand_gbps": 18000})
    trace, log, _ = run(
        Scenario(
            config=SN6000_STATIC, workload=wl, duration_s=600,
            events=[SimEvent(at_s=300, action="toggle-adaptive")],
        )
    )
    assert trace[600].worst_link_pct < trace[290].worst_link_pct
    assert any("Adaptive routing ON" in e.message for e in log)


def test_spine_loss_concentrates_load():
    trace, _, _ = run(
        Scenario(
            config=SN6000_ADAPTIVE, workload=STEADY, duration_s=300,
            events=[SimEvent(at_s=120, action="kill-spine")],
        )
    )
    assert trace[-1].spines_alive == SN6000_ADAPTIVE.spines - 1
    assert trace[200].worst_link_pct > trace[100].worst_link_pct * 1.2


def test_lossless_roce_pauses_instead_of_dropping():
    """DCI-038: with 16 synchronized senders the burst's share per ingress
    port passes XOFF, so PFC pauses; nothing is dropped."""
    wl = INCAST.model_copy(update={"demand_gbps": 40000, "senders": 16})
    trace, _, summary = run(
        Scenario(config=SN6000_ADAPTIVE, workload=wl, duration_s=120)
    )
    assert summary.total_drops == 0, "PFC: no drops, ever"
    assert any(s.pause_events_s > 0 for s in trace), "the cost surfaces as pauses"
    assert summary.min_delivered_ratio < 1.0


def test_dcqcn_absorbs_a_small_incast_without_pausing():
    """DCI-038: the same overload from 8 senders is held at the senders by
    DCQCN and fits the buffer, so PFC never fires. PFC is the backstop."""
    wl = INCAST.model_copy(update={"demand_gbps": 40000, "senders": 8})
    trace, _, summary = run(
        Scenario(config=SN6000_ADAPTIVE, workload=wl, duration_s=60)
    )
    assert summary.total_drops == 0
    assert all(s.pause_events_s == 0 for s in trace)
    assert all(s.episode is not None and not s.episode.pfc_fired for s in trace)
    assert trace[0].pfc.senders_until_pause == 9


def test_infiniband_cannot_drop_and_stalls_instead():
    """The X800's constitution: drops are unexpressible on every step of
    every load; congestion is sender stall time."""
    wl = ALLREDUCE.model_copy(update={"demand_gbps": 60000, "collective_pct": 0})
    trace, _, summary = run(Scenario(config=X800_FABRIC, workload=wl, duration_s=120))
    assert summary.total_drops == 0
    assert all(s.dropped_pps == 0 for s in trace)
    assert any(s.stall_us_per_s > 0 for s in trace), (
        "over-demand must surface as stalls"
    )
    calm, _, _ = run(Scenario(config=X800_FABRIC, workload=STEADY, duration_s=60))
    assert all(s.stall_us_per_s == 0 for s in calm), (
        "and losslessness must be proven under stress, not asserted at idle"
    )


def test_sharp_counters_cross():
    """SHARP on: link bytes fall, effective all-reduce rate rises — the
    DellQuantumX800 twin's signature, continuous."""
    trace, log, _ = run(
        Scenario(
            config=X800_FABRIC.model_copy(update={"sharp": False}),
            workload=ALLREDUCE, duration_s=600,
            events=[SimEvent(at_s=300, action="toggle-sharp")],
        )
    )
    before = trace[290]
    after = trace[400]
    assert after.worst_link_pct < before.worst_link_pct, "link load must fall"
    assert after.allreduce_gbps > before.allreduce_gbps * 1.4, (
        "while the effective collective rate rises"
    )
    assert any("SHARP" in e.message for e in log)


def test_gray_failure_green_and_wrong():
    """The adversarial invariant: after the gray event the status stays
    all-green AND goodput/FCT demonstrably degrade — both halves
    asserted, because silence proves nothing unless damage is shown.
    Since DCI-033 the damage is computed from the link's margin."""
    trace, _, _ = run(
        Scenario(
            config=SN6000_ADAPTIVE, workload=STEADY, duration_s=600,
            events=[SimEvent(at_s=180, action="gray-failure")],
        )
    )
    before = trace[170]
    after = trace[400]
    assert before.link_health is None
    assert after.status_all_green, "nothing may look down"
    assert after.goodput_penalty_pct > 0
    assert after.delivered_gbps < before.delivered_gbps
    assert after.fct_ms > before.fct_ms * 1.1
    assert after.dropped_pps == 0, "the loss is silent — no counter admits it"
    h = after.link_health
    assert h is not None and h.margin_db == C("gray_margin_db")
    assert 0.9e-3 < h.frame_loss_ratio < 1.1e-3, "the default margin is the 0.1% point"
    assert h.uncorrectable_codewords_per_s > 0, "the FEC counters do admit it"
    assert h.state == "drain"


def test_gray_loss_is_a_margin_dial_with_a_cliff():
    """The same event at different margins: above the threshold nothing is
    lost though millions of symbols are corrected; 1.2 dB lower the link is
    losing a frame in a thousand; go-back-N multiplies that by the window and
    selective repeat does not."""
    def at(margin, **cfg):
        config = SN6000_ADAPTIVE.model_copy(update=cfg)
        trace, _, _ = run(Scenario(
            config=config, workload=STEADY, duration_s=20,
            events=[SimEvent(at_s=5, action="gray-failure", value=margin)],
        ))
        return trace[-1]

    healthy = at(1.0)
    assert healthy.goodput_penalty_pct == 0 and healthy.affected_flow_penalty_pct == 0
    assert healthy.link_health.corrected_symbols_per_s > 1e7, "a healthy port corrects millions"
    assert healthy.link_health.state == "healthy"
    assert at(0.3).link_health.state == "watch"
    penalties = [at(m).affected_flow_penalty_pct for m in (1.0, 0.0, -0.5, -1.0, -1.11, -1.25, -1.5)]
    assert penalties == sorted(penalties), "less margin never hurts less"
    assert penalties[2] == 0 and penalties[-1] > 85, "the cliff is about a decibel wide"
    gbn, sr = at(-1.25), at(-1.25, selective_retransmit=True)
    assert round(gbn.affected_flow_penalty_pct, 1) == 40.8
    assert round(sr.affected_flow_penalty_pct, 1) == 0.6
    assert gbn.link_health.frame_loss_ratio == sr.link_health.frame_loss_ratio
    # A value outside the modelled range is clamped, and nonsense is the default.
    assert at(-50).link_health.margin_db == -3.0
    assert at(float("nan")).link_health.margin_db == C("gray_margin_db")


def test_gray_event_is_not_applied_to_the_campus_tree():
    trace, log, _ = run(Scenario(
        config=CAMPUS, workload=CAMPUS_DAY, duration_s=30,
        events=[SimEvent(at_s=5, action="gray-failure")],
    ))
    assert all(s.link_health is None and s.goodput_penalty_pct == 0 for s in trace)
    assert any("outside the PAM4" in e.message for e in log)


def test_cpo_cuts_the_optics_line():
    pluggable, _, _ = run(Scenario(config=SN6000_ADAPTIVE, workload=STEADY, duration_s=10))
    cpo_cfg = SN6000_ADAPTIVE.model_copy(update={"cpo_optics": True})
    cpo, _, _ = run(Scenario(config=cpo_cfg, workload=STEADY, duration_s=10))
    a, b = pluggable[-1], cpo[-1]
    assert b.optics_power_w < a.optics_power_w * 0.4
    assert a.optics_power_w > a.asic_power_w * 0.5, (
        "at scale, pluggable optics rival the ASIC — the lesson"
    )
    assert b.fabric_power_w < a.fabric_power_w


def test_poe_budget_binds_and_sheds_by_priority():
    over = CAMPUS.model_copy(update={"poe_aps": 30, "poe_cameras": 10,
                                     "poe_phones": 20})
    trace, _, _ = run(Scenario(config=over, workload=CAMPUS_DAY, duration_s=30))
    s = trace[-1]
    assert s.poe_demand_w > s.poe_budget_w
    assert s.devices_powered < s.devices_total
    # The deficit fits inside the phone class: no AP or camera sheds.
    assert s.devices_powered >= over.poe_aps + over.poe_cameras


def test_psu_loss_halves_poe_and_sheds():
    trace, log, _ = run(
        Scenario(
            config=CAMPUS, workload=CAMPUS_DAY, duration_s=300,
            events=[SimEvent(at_s=120, action="kill-psu")],
        )
    )
    before = trace[110]
    after = trace[200]
    assert after.poe_budget_w < before.poe_budget_w * 0.6
    assert after.devices_powered < before.devices_powered
    assert any("PoE budget halved" in e.message for e in log)


def test_uplink_loss_outage_then_concentration():
    wl = CAMPUS_DAY.model_copy(update={"demand_gbps": 60})
    trace, _, _ = run(
        Scenario(
            config=CAMPUS, workload=wl, duration_s=300,
            events=[SimEvent(at_s=120, action="kill-uplink")],
        )
    )
    during = trace[121]
    assert during.delivered_gbps == 0, "the STP reconvergence is a real outage"
    after = trace[200]
    before = trace[110]
    assert after.delivered_gbps > 0
    assert after.worst_link_pct > before.worst_link_pct * 1.8, (
        "the survivor carries both wires' load"
    )


def test_region_load_matches_maps():
    for cfg in (CAMPUS, SN6000_ADAPTIVE, X800_FABRIC):
        region_ids = {r.id for r in MAPS[cfg.product].regions}
        trace, _, _ = run(Scenario(config=cfg, workload=STEADY, duration_s=10))
        for s in trace:
            assert set(s.region_load.keys()) == region_ids, cfg.product


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_link_load_vector_matches_the_topology():
    """V4: one load entry per drawn link; the worst entry equals the
    worst-link instrument; dead spines' links read zero."""
    trace, _, _ = run(
        Scenario(
            config=SN6000_ADAPTIVE, workload=STEADY, duration_s=200,
            events=[SimEvent(at_s=100, action="kill-spine")],
        )
    )
    before = trace[50]
    assert len(before.link_load) == SN6000_ADAPTIVE.leaves * SN6000_ADAPTIVE.spines
    assert abs(max(before.link_load.values()) - before.worst_link_pct) < 0.2
    after = trace[150]
    dead = [v for k, v in after.link_load.items()
            if k.endswith(f"-s{SN6000_ADAPTIVE.spines - 1}")]
    assert all(v == 0.0 for v in dead), "the dead spine's links go slack"
    campus, _, _ = run(Scenario(config=CAMPUS, workload=CAMPUS_DAY, duration_s=30))
    assert len(campus[-1].link_load) == CAMPUS.leaves * 2


def test_gray_failure_narration_matches_the_screen():
    """The guided scenario quotes numbers; they must be the ones the
    instruments show. -1.11 dB at t=180: FCT 0.68 -> 0.78 ms, affected flows
    -11.4%, fabric-wide -1.4% at eight leaves. -1.25 dB at t=400: FLR 0.56%,
    -40.8%, -5.1%, FCT 1.21 ms."""
    from app.presets import GUIDED_SCENARIOS

    guided = next(g for g in GUIDED_SCENARIOS if g.id == "gray-failure")
    trace, log, _ = run(guided.scenario)
    before, first, second = trace[100], trace[300], trace[500]
    assert before.affected_flow_penalty_pct == 0 and before.fct_ms == 0.68
    assert first.link_health.margin_db == -1.11
    assert (first.affected_flow_penalty_pct, first.goodput_penalty_pct, first.fct_ms) == (11.4, 1.4, 0.78)
    assert second.link_health.margin_db == -1.25
    assert (second.affected_flow_penalty_pct, second.goodput_penalty_pct, second.fct_ms) == (40.8, 5.1, 1.21)
    assert round(100 * second.link_health.frame_loss_ratio, 2) == 0.56
    assert round(first.link_health.window_frames) == 122
    assert guided.scenario.config.leaves == 8
    assert all(s.status_all_green and s.dropped_pps == 0 for s in trace)
    assert any("0.1% of its frames" in e.message for e in log)
    assert trace[-1] == trace[500].model_copy(update={"t": 600})
