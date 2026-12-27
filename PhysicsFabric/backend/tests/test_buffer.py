"""DCI-139: static slices against the dynamic threshold. The spec's table
from the engine's own burst peak, the fixed point against a byte-stepped
admission simulation, the crossover as a property, and the engine and wire
behaviour under either policy."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient
from hypothesis import assume, given
from hypothesis import strategies as st
from pydantic import ValidationError

from app import buffer, bufferreport, engine, rocecc
from app.constants import CONSTANTS
from app.engine import simulate
from app.main import app
from app.models import BufferQuery, FabricConfig, PfcParams, Scenario
from app.presets import GUIDED_SCENARIOS, INCAST, SN6000_ADAPTIVE, SN6000_STATIC
from app.validation import validate
from tests.check_buffer import fill_from_empty, step_admission
from twinkit.proptest import property_settings
from twinkit.testing import assert_engine_is_pure

GUIDED = {g.id: g.scenario for g in GUIDED_SCENARIOS}

# The SN6000 preset's leaf: 16 endpoint ports and 4 uplinks, 64 MB (estimate).
CFG = SN6000_STATIC
C, HOT, IN_GBPS = engine.incast_geometry(CFG, CFG.spines)
PFC = engine.pfc_params()
PORTS = engine.lossless_ports(CFG)
H = rocecc.headroom_kb(IN_GBPS, PFC)
B = PFC.shared_buffer_mb * 1000.0
POOL = buffer.shared_pool(B, PORTS, H)


def q_peak(n: int) -> float:
    return rocecc.incast_peak_kb(n, C, engine.ecn_profile(), engine.dcqcn_params(CFG))


def first(policy: str, alpha: float = 1.0) -> int | None:
    return buffer.first_pause(policy, B, PORTS, H, alpha, q_peak, ingress_cap=HOT)


# alpha: (XOFF with 4 hot, one hot port's limit, reserve with 4 hot, first
# pause), sizes in kB to the nearest kB. DCI-139's table printed these in MB
# to two places; three of its cells were 0.01 MB high (see MODEL.md 2.5).
TABLE = {
    0.5: (10206, 20411, 20411, 20),
    1.0: (12247, 30617, 12247, 24),
    2.0: (13607, 40822, 6804, 26),
    4.0: (14408, 48987, 3602, 27),
    8.0: (14845, 54430, 1856, 28),
}


def test_the_preset_geometry_is_the_documented_one():
    assert (PORTS, HOT, C, IN_GBPS) == (20, 4, 400.0, 800.0)
    assert H == pytest.approx(138.3, abs=0.05)
    assert POOL / 1000 == pytest.approx(61.23, abs=0.005)
    # The burst peaks the spec quotes.
    assert q_peak(8) / 1000 == pytest.approx(11.6, abs=0.005)
    assert q_peak(9) / 1000 == pytest.approx(13.99, abs=0.005)
    assert q_peak(24) / 1000 == pytest.approx(51.05, abs=0.005)


def test_static_slices_reproduce_the_documented_nine_senders():
    assert buffer.static_xoff(B, PORTS, H) / 1000 == pytest.approx(3.06, abs=0.005)
    assert first("static") == 9


def test_static_xoff_is_bit_for_bit_what_the_pfc_code_computed():
    old = (PFC.shared_buffer_mb * 1000.0 - PORTS * rocecc.headroom_kb(IN_GBPS, PFC)) / PORTS
    assert rocecc.xoff_kb(IN_GBPS, PORTS, PFC) == old
    assert rocecc.port_xoff_kb(IN_GBPS, PORTS, PFC, "static", 7.0, 3) == old


@pytest.mark.parametrize("alpha", sorted(TABLE))
def test_the_alpha_table(alpha):
    xoff4, one, reserve, pause = TABLE[alpha]
    limit, free = buffer.dt_steady(POOL, alpha, HOT)
    assert round(limit) == xoff4
    assert round(buffer.dt_xoff(POOL, alpha, 1)) == one
    assert round(free) == reserve
    assert first("dynamic", alpha) == pause


def test_alpha_one_headline():
    limit, free = buffer.dt_steady(POOL, 1.0, HOT)
    assert limit / 1000 == pytest.approx(12.25, abs=0.005)
    assert free / 1000 == pytest.approx(12.25, abs=0.005)
    assert first("dynamic", 1.0) == 24
    # 23 senders stay under the threshold and 24 pass it.
    assert q_peak(23) / HOT < limit < q_peak(24) / HOT


def test_raising_alpha_past_one_buys_four_senders_and_costs_most_of_the_reserve():
    assert first("dynamic", 8.0) - first("dynamic", 1.0) == 4
    assert buffer.dt_steady(POOL, 8.0, HOT)[1] < 0.16 * buffer.dt_steady(POOL, 1.0, HOT)[1]


# --- The fixed point --------------------------------------------------------


@pytest.mark.parametrize("alpha", buffer.ALPHA_STEPS)
@pytest.mark.parametrize("hot", (1, 4, 20))
def test_fixed_point_residual(alpha, hot):
    limit, free = buffer.dt_steady(POOL, alpha, hot)
    assert limit == pytest.approx(alpha * (POOL - hot * limit), rel=1e-12)
    assert free == pytest.approx(POOL - hot * limit, rel=1e-12)


@pytest.mark.parametrize("alpha", buffer.ALPHA_STEPS)
@pytest.mark.parametrize("hot", (1, 4, 12))
def test_admission_simulation_from_empty_rests_on_the_closed_form(alpha, hot):
    """Bytes admitted one kB at a time under q < alpha (pool - total): the
    queues stop at alpha B_s / (1 + alpha S). One round of S ports moves the
    threshold by alpha S quanta, which is the band the queues ride in."""
    q = fill_from_empty(POOL, alpha, hot)
    limit = buffer.dt_xoff(POOL, alpha, hot)
    for qi in q:
        assert qi == pytest.approx(limit, abs=2.0 + alpha * hot)


def test_the_simulations_band_shrinks_with_its_quantum():
    """The widest case above (12 ports, alpha 8): a quarter of the quantum
    leaves about a quarter of the distance, so the gap is the step and not
    the formula."""
    limit = buffer.dt_xoff(POOL, 8.0, 12)
    coarse = max(abs(q - limit) for q in fill_from_empty(POOL, 8.0, 12, 1.0))
    fine = max(abs(q - limit) for q in fill_from_empty(POOL, 8.0, 12, 0.25))
    assert fine < 0.4 * coarse and fine < 0.003 * limit


@pytest.mark.parametrize("alpha", (0.5, 1.0, 4.0))
def test_admission_simulation_from_above_drains_to_the_same_point(alpha):
    """Stability: queues that start over the limit are refused until they
    have drained to it, and then hold there."""
    hot = 4
    limit = buffer.dt_xoff(POOL, alpha, hot)
    start = min(1.5 * limit, 0.95 * POOL / hot)
    q = step_admission(POOL, alpha, [start] * hot, [2] * hot, [1] * hot, int(POOL))
    for qi in q:
        assert qi == pytest.approx(limit, abs=3.0 + 2.0 * alpha)


def test_unequal_starts_converge_to_equal_shares():
    q = step_admission(POOL, 1.0, [0.0, 5000.0, 20000.0, 9000.0], [2] * 4, [1] * 4, int(POOL))
    for qi in q:
        assert qi == pytest.approx(buffer.dt_xoff(POOL, 1.0, 4), abs=5.0)


@given(
    alpha=st.sampled_from(buffer.ALPHA_STEPS),
    hot=st.integers(1, 32),
    share=st.floats(0.0, 1.0),
)
@property_settings()
def test_the_share_test_is_the_threshold_itself(alpha, hot, share):
    """q / S > Q* is the same inequality as q / S > alpha (B_s - q): the
    engine's comparison is the dynamic threshold at that instant."""
    q = share * POOL
    limit = buffer.dt_xoff(POOL, alpha, hot)
    assume(abs(q / hot - limit) > 1e-6)
    assert (q / hot > limit) == (q / hot > alpha * (POOL - q))


@given(alpha=st.floats(0.05, 64.0), ports=st.integers(1, 128))
@property_settings()
def test_any_alpha_is_lossless(alpha, ports):
    """Every port at its limit, each then taking its headroom, still fits."""
    b = ports * H + 1000.0
    pool = buffer.shared_pool(b, ports, H)
    assert ports * buffer.dt_xoff(pool, alpha, ports) + ports * H < b


# --- The crossover ----------------------------------------------------------


@given(
    alpha=st.floats(0.05, 64.0),
    ports=st.integers(1, 128),
    hot=st.integers(1, 128),
)
@property_settings()
def test_static_gives_more_exactly_when_more_than_p_minus_one_over_alpha_are_hot(
        alpha, ports, hot):
    assume(hot <= ports)
    assume(abs(hot - buffer.crossover_ports(ports, alpha)) > 1e-9)
    pool = 50000.0
    dynamic = buffer.dt_xoff(pool, alpha, hot)
    static = pool / ports
    assert (dynamic < static) == (hot > buffer.crossover_ports(ports, alpha))


def test_crossover_on_the_preset():
    assert buffer.crossover_ports(PORTS, 1.0) == 19
    assert buffer.dt_xoff(POOL, 1.0, 19) == pytest.approx(POOL / PORTS)
    assert buffer.dt_xoff(POOL, 1.0, 20) < POOL / PORTS < buffer.dt_xoff(POOL, 1.0, 18)


def test_monotone_in_alpha_and_in_hot_ports():
    for hot in (1, 4, 20):
        limits = [buffer.dt_xoff(POOL, a, hot) for a in buffer.ALPHA_STEPS]
        frees = [buffer.dt_steady(POOL, a, hot)[1] for a in buffer.ALPHA_STEPS]
        assert limits == sorted(limits) and frees == sorted(frees, reverse=True)
    for a in buffer.ALPHA_STEPS:
        by_hot = [buffer.dt_xoff(POOL, a, s) for s in range(1, 21)]
        assert by_hot == sorted(by_hot, reverse=True)
        pauses = [first("dynamic", a)]
        assert pauses[0] is not None
    assert [first("dynamic", a) for a in buffer.ALPHA_STEPS] == [16, 20, 24, 26, 27, 28]


# --- The quiet port ---------------------------------------------------------


@pytest.mark.parametrize("alpha", buffer.ALPHA_STEPS)
def test_the_quiet_ports_threshold_is_the_hot_ports_limit(alpha):
    assert buffer.victim_xoff(POOL, alpha, HOT) == pytest.approx(buffer.dt_xoff(POOL, alpha, HOT))


@pytest.mark.parametrize("alpha", buffer.ALPHA_STEPS)
def test_a_quiet_port_fills_to_alpha_r_over_one_plus_alpha_while_the_hot_ports_hold(alpha):
    """Hot ports held at their limit (offered what they drain); a fifth port
    starts from empty with nothing draining it."""
    limit, free = buffer.dt_steady(POOL, alpha, HOT)
    q = step_admission(
        POOL, alpha, [limit] * HOT + [0.0], [0] * HOT + [1], [0] * HOT + [0], int(free) + 10)
    assert q[-1] == pytest.approx(buffer.victim_fill(POOL, alpha, HOT), abs=2.0 + alpha)
    assert q[-1] == pytest.approx(alpha * free / (1 + alpha), abs=2.0 + alpha)


def test_once_the_hot_ports_give_back_all_five_share_equally():
    limit = buffer.dt_xoff(POOL, 1.0, HOT)
    q = step_admission(POOL, 1.0, [limit] * HOT + [0.0], [2] * 5, [1] * 5, int(POOL))
    for qi in q:
        assert qi == pytest.approx(buffer.dt_xoff(POOL, 1.0, HOT + 1), abs=5.0)


def test_a_large_alpha_leaves_the_quiet_port_less_than_its_static_slice():
    """The victim: with 4 ports hot the quiet port's first fill beats the
    3.06 MB slice up to alpha = 2 and falls under it from alpha = 4."""
    static = buffer.static_xoff(B, PORTS, H)
    fills = {a: buffer.victim_fill(POOL, a, HOT) for a in buffer.ALPHA_STEPS}
    assert all(fills[a] > static for a in (0.25, 0.5, 1.0, 2.0))
    assert all(fills[a] < static for a in (4.0, 8.0))
    assert fills[1.0] / 1000 == pytest.approx(6.12, abs=0.005)
    assert fills[8.0] / 1000 == pytest.approx(1.65, abs=0.005)


# --- Guards -----------------------------------------------------------------


def test_bad_inputs_are_refused():
    with pytest.raises(ValueError):
        buffer.dt_steady(POOL, 0.0, 4)
    with pytest.raises(ValueError):
        buffer.dt_steady(0.0, 1.0, 4)
    with pytest.raises(ValueError):
        buffer.port_xoff("shared", B, PORTS, H, 1.0, 4)
    with pytest.raises(ValueError):
        buffer.shared_pool(B, 0, H)
    for policy in buffer.POLICIES:
        with pytest.raises(ValueError):
            rocecc.port_xoff_kb(IN_GBPS, PORTS, PfcParams(shared_buffer_mb=0.1), policy, 1.0, 4)
    with pytest.raises(ValidationError):
        FabricConfig(buffer_alpha=0.1)
    with pytest.raises(ValidationError):
        FabricConfig(buffer_alpha=16)
    with pytest.raises(ValidationError):
        FabricConfig(buffer_policy="shared")


def test_the_modules_are_pure():
    assert_engine_is_pure(buffer)
    assert_engine_is_pure(bufferreport)


def test_alpha_and_the_buffer_are_flagged_as_estimates():
    assert CONSTANTS["pfc_dt_alpha"].estimated and CONSTANTS["pfc_dt_alpha"].value == 1
    assert CONSTANTS["pfc_shared_buffer_mb"].estimated
    assert engine.buffer_alpha(CFG) == 1.0
    assert engine.buffer_alpha(CFG.model_copy(update={"buffer_alpha": 4})) == 4.0


# --- Engine and wire --------------------------------------------------------


def _dump(scenario: Scenario) -> str:
    trace, log, summary = simulate(scenario)
    return json.dumps(
        [[s.model_dump(by_alias=True) for s in trace],
         [e.model_dump(by_alias=True) for e in log],
         summary.model_dump(by_alias=True)],
        sort_keys=True,
    )


def test_the_default_build_carries_no_new_key():
    """Byte-identical defaults: the two settings stay off the wire at their
    defaults, and a static trace's PFC readout has the keys it always had."""
    wire = SN6000_STATIC.model_dump(by_alias=True)
    assert "bufferPolicy" not in wire and "bufferAlpha" not in wire
    assert "buffer_policy" not in SN6000_STATIC.model_dump()
    trace, _, _ = simulate(GUIDED["lossless-vs-drop"])
    assert set(trace[0].pfc.model_dump(by_alias=True)) == {
        "sendersUntilPause", "maxSenders", "xoffKb", "headroomKb",
        "sharedBufferMb", "losslessPorts", "perSenderKb",
    }
    text = _dump(GUIDED["lossless-vs-drop"])
    for key in ("reserveMb", "victimXoffMb", "xoffMb", "hotPorts", "bufferPolicy"):
        assert key not in text


def test_the_settings_survive_a_round_trip_when_set():
    cfg = SN6000_STATIC.model_copy(update={"buffer_policy": "dynamic", "buffer_alpha": 2.0})
    wire = cfg.model_dump(by_alias=True)
    assert wire["bufferPolicy"] == "dynamic" and wire["bufferAlpha"] == 2.0
    assert FabricConfig.model_validate(wire) == cfg
    assert FabricConfig.model_validate(SN6000_STATIC.model_dump(by_alias=True)) == SN6000_STATIC


def test_static_named_explicitly_is_the_default_trace():
    base = GUIDED["lossless-vs-drop"]
    named = Scenario.model_validate(
        {**base.model_dump(by_alias=True),
         "config": {**base.config.model_dump(by_alias=True), "bufferPolicy": "static"}})
    assert _dump(named) == _dump(base)
    # Alpha is ignored under static slices.
    with_alpha = base.model_copy(
        update={"config": base.config.model_copy(update={"buffer_alpha": 8.0})})
    assert _dump(with_alpha) == _dump(base)


def test_dt_incast_never_pauses_at_sixteen_and_reads_twenty_four():
    scenario = GUIDED["dt-incast"]
    assert scenario.config.buffer_policy == "dynamic" and scenario.config.buffer_alpha is None
    assert scenario.workload == GUIDED["lossless-vs-drop"].workload
    trace, _, _ = simulate(scenario)
    assert all(s.pause_events_s == 0 for s in trace)
    assert all(s.lost_gbps == 0 and s.dropped_pps == 0 for s in trace)
    assert {s.pfc.senders_until_pause for s in trace} == {24}
    s = trace[300]
    assert s.episode is not None and not s.episode.pfc_fired
    assert s.episode.per_port_kb == pytest.approx(7675.0)
    assert s.episode.xoff_kb == pytest.approx(12246.7, abs=0.05)
    assert (s.pfc.alpha, s.pfc.hot_ports) == (1.0, 4)
    assert (s.pfc.xoff_mb, s.pfc.reserve_mb) == (12.25, 12.25)
    assert (s.pfc.victim_xoff_mb, s.pfc.victim_fill_mb) == (12.25, 6.12)
    # The static twin of this scenario pauses four ports every burst.
    static, _, _ = simulate(GUIDED["lossless-vs-drop"])
    assert static[300].pause_events_s == 4 and static[300].pfc.senders_until_pause == 9
    # With no pause, nothing is taken off what DCQCN lets through.
    assert s.delivered_gbps > static[300].delivered_gbps


@pytest.mark.parametrize("senders,pauses", [(23, 0), (24, 4), (32, 4)])
def test_dt_incast_pauses_from_twenty_four_senders(senders, pauses):
    base = GUIDED["dt-incast"]
    scenario = base.model_copy(
        update={"workload": base.workload.model_copy(update={"senders": senders})})
    trace, _, _ = simulate(scenario)
    assert trace[300].pause_events_s == pauses
    assert trace[300].episode.pfc_fired == (pauses > 0)


@pytest.mark.parametrize("alpha,pause", [(0.25, 16), (0.5, 20), (2, 26), (4, 27), (8, 28)])
def test_the_alpha_setting_reaches_the_readout(alpha, pause):
    base = GUIDED["dt-incast"]
    scenario = base.model_copy(update={
        "config": base.config.model_copy(update={"buffer_alpha": alpha}), "duration_s": 10})
    trace, _, _ = simulate(scenario)
    assert trace[5].pfc.senders_until_pause == pause
    assert trace[5].pfc.alpha == alpha


def test_a_dead_spine_leaves_fewer_hot_ports_and_a_larger_limit_each():
    from app.models import SimEvent
    base = GUIDED["dt-incast"]
    scenario = base.model_copy(update={
        "duration_s": 20, "events": [SimEvent(at_s=10, action="kill-spine")]})
    trace, _, _ = simulate(scenario)
    assert trace[5].pfc.hot_ports == 4 and trace[15].pfc.hot_ports == 3
    assert trace[15].pfc.xoff_mb == pytest.approx(buffer.dt_xoff(POOL, 1.0, 3) / 1000, abs=0.005)
    assert trace[15].pfc.xoff_mb > trace[5].pfc.xoff_mb


def test_dynamic_on_a_fabric_without_pfc_changes_nothing_and_says_so():
    lossy = SN6000_ADAPTIVE.model_copy(update={"lossless_roce": False})
    workload = INCAST.model_copy(update={"demand_gbps": 40000, "senders": 16})
    a = Scenario(config=lossy, workload=workload, duration_s=30)
    b = Scenario(config=lossy.model_copy(update={"buffer_policy": "dynamic"}),
                 workload=workload, duration_s=30)
    assert _dump(a) == _dump(b)
    assert "buffer-policy" in {v.rule_id for v in validate(b)}
    assert "buffer-policy" not in {v.rule_id for v in validate(a)}
    assert "buffer-policy" not in {v.rule_id for v in validate(GUIDED["dt-incast"])}


# --- The report -------------------------------------------------------------


def test_the_report_is_the_table():
    r = bufferreport.buffer_report(BufferQuery())
    assert (r.shared_buffer_mb, r.lossless_ports, r.hot_ports, r.pool_mb) == (64, 20, 4, 61.23)
    assert r.buffer_estimated and r.alpha_estimated and r.default_alpha == 1
    assert (r.static.xoff_mb, r.static.first_pause) == (3.06, 9)
    assert [d.alpha for d in r.dynamic] == list(buffer.ALPHA_STEPS)
    rows = {d.alpha: d for d in r.dynamic}
    assert [(a, rows[a].xoff_mb, rows[a].one_port_mb, rows[a].reserve_mb, rows[a].first_pause)
            for a in sorted(TABLE)] == [
        (0.5, 10.21, 20.41, 20.41, 20),
        (1.0, 12.25, 30.62, 12.25, 24),
        (2.0, 13.61, 40.82, 6.8, 26),
        (4.0, 14.41, 48.99, 3.6, 27),
        (8.0, 14.84, 54.43, 1.86, 28),
    ]
    assert rows[1.0].crossover_ports == 19


def test_the_report_agrees_with_the_trace_readout():
    r = bufferreport.buffer_report(BufferQuery())
    trace, _, _ = simulate(GUIDED["dt-incast"])
    row = next(d for d in r.dynamic if d.alpha == 1.0)
    assert row.first_pause == trace[0].pfc.senders_until_pause
    # Same rounding in the table and in the trace, so the page never shows
    # two values for one quantity.
    assert (row.xoff_mb, row.reserve_mb, row.victim_fill_mb) == (
        trace[0].pfc.xoff_mb, trace[0].pfc.reserve_mb, trace[0].pfc.victim_fill_mb)
    static, _, _ = simulate(GUIDED["lossless-vs-drop"])
    assert r.static.first_pause == static[0].pfc.senders_until_pause


def test_the_routes():
    client = TestClient(app)
    preset = client.get("/api/buffer")
    assert preset.status_code == 200
    body = {"spines": 4, "endpointsPerLeaf": 16, "downlinkGbps": 400,
            "uplinkGbps": 800, "cnpIntervalUs": 50}
    assert client.post("/api/buffer", json=body).json() == preset.json()
    other = client.post("/api/buffer", json={**body, "spines": 8, "cnpIntervalUs": 25}).json()
    assert other["losslessPorts"] == 24 and other["hotPorts"] == 8
    assert other["static"]["firstPause"] != preset.json()["static"]["firstPause"]
    # A whole build or a scenario is not mistaken for a query.
    assert client.post("/api/buffer", json={**body, "leaves": 8}).status_code == 422
    assert client.post("/api/buffer", json={**body, "spines": 0}).status_code == 422
    names = {s["id"] for s in client.get("/api/scenarios").json()}
    assert "dt-incast" in names
    assert "buffer-sharing" in {e["id"] for e in client.get("/api/explain").json()}
