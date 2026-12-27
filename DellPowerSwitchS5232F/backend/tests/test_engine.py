"""Full-trace invariants for the S5232F-ON spine-layer engine."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import ARITHMETIC, PAIR_IDS, PHASES, SPINE_IDS, simulate
from app.fabric import LEAF_SERVER_PORTS, SPINE_PORTS, design
from app.main import app as api
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=list(PHASES), anatomy=ANATOMY)
TRACE = simulate()


def _phase(name):
    return next(s for s in TRACE if s.phase == name)


def test_trace_invariants():
    assert_trace_invariants(TRACE, PROFILE)
    assert [s.phase for s in TRACE] == list(PHASES)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_the_trace_is_ten_steps():
    assert len(TRACE) == 10
    assert list(PHASES) == ["off", "cable", "routes", "serve", "reload",
                            "rejoin", "grow", "fill", "fail", "steady"]


# --- the spec's invariants ----------------------------------------------------


def test_no_server_port_is_ever_cut_off():
    """The hero: with two or more spines, no step isolates a rack."""
    assert all(s.server_ports_cut_off == 0 for s in TRACE)


def test_every_server_keeps_a_path_once_in_service():
    for s in TRACE:
        if s.step >= 2:
            assert s.paths_per_server >= 1, s.phase
            assert s.spines_up >= 1


def test_spine_ports_never_exceed_thirty_two_and_add_up():
    for s in TRACE:
        assert s.spine_ports_used <= SPINE_PORTS
        assert s.spine_ports_used + s.spine_ports_free == SPINE_PORTS
        if s.step >= 1:
            assert s.leaves * s.links_per_leaf_per_spine == s.spine_ports_used, s.phase
        assert s.leaf_pairs * 2 == s.leaves
        assert s.server_ports == s.leaves * LEAF_SERVER_PORTS


def test_links_up_is_leaves_times_links_times_spines_up():
    for s in TRACE:
        if s.step >= 2:
            assert s.links_up == s.leaves * s.links_per_leaf_per_spine * s.spines_up, s.phase


def test_spine_states_agree_with_the_counts():
    for s in TRACE:
        assert len(s.spine_states) == 4
        assert s.spines == sum(x != "absent" for x in s.spine_states)
        assert s.spines_up == sum(x == "up" for x in s.spine_states)


def test_two_spines_fill_with_sixteen_leaves():
    s = _phase("cable")
    two = design(2)
    assert (s.spines, s.leaves, s.spine_ports_used, s.spine_ports_free) == (2, 16, 32, 0)
    assert s.server_ports == two.server_ports == 768
    assert s.label == "16 leaves cabled: all 32 ports on each spine are used"


def test_a_leaf_is_three_to_one_in_service():
    s = _phase("serve")
    assert (s.leaf_down_gbps, s.leaf_uplink_gbps, s.leaf_oversub, s.leaf_ratio) == (1200, 400, 3.0, "3:1")
    assert s.paths_per_server == 8


def test_a_reload_of_one_of_two_costs_half():
    s = _phase("reload")
    assert s.spine_states == ["up", "reloading", "absent", "absent"]
    assert (s.leaf_uplink_gbps, s.leaf_oversub, s.leaf_ratio, s.paths_per_server) == (200, 6.0, "6:1", 4)
    assert s.one_spine_server_ports_cut_off == 768
    back = _phase("rejoin")
    assert (back.leaf_uplink_gbps, back.leaf_ratio) == (400, "3:1")


def test_four_spines_hold_thirty_two_leaves_at_the_same_ratio():
    grow, fill = _phase("grow"), _phase("fill")
    assert (grow.spines, grow.links_per_leaf_per_spine, grow.leaves) == (4, 1, 16)
    assert (grow.spine_ports_used, grow.spine_ports_free) == (16, 16)
    assert (fill.leaves, fill.server_ports, fill.spine_ports_used) == (32, 1536, 32)
    assert grow.leaf_ratio == fill.leaf_ratio == "3:1"


def test_a_failure_of_one_of_four_costs_a_quarter():
    s = _phase("fail")
    assert s.spine_states == ["up", "up", "failed", "up"]
    assert (s.leaf_uplink_gbps, s.leaf_oversub, s.leaf_ratio, s.paths_per_server) == (300, 4.0, "4:1", 6)
    assert s.one_spine_server_ports_cut_off == 1536
    assert _phase("steady").leaf_ratio == "3:1"


def test_the_single_spine_counterfactual_is_zero_unless_a_spine_is_away():
    for s in TRACE:
        away = any(x in ("reloading", "failed") for x in s.spine_states)
        assert s.one_spine_server_ports_cut_off == (s.server_ports if away else 0), s.phase


def test_lit_regions_agree_with_the_state():
    for s in TRACE:
        lit = set(s.active_regions)
        for sid, st in zip(SPINE_IDS, s.spine_states):
            if st != "up":
                assert sid not in lit, (s.phase, sid)
        for i, pid in enumerate(PAIR_IDS):
            if pid in lit:
                assert i < s.leaf_pairs, (s.phase, pid)


def test_spine_watts_is_the_quoted_typical_times_the_spines_powered():
    """Installed and powered: a reloading or failed spine is still counted,
    so the figure is the layer's typical draw, not a measurement."""
    for s in TRACE:
        assert s.spine_watts == (360 * s.spines if s.step >= 1 else 0), s.phase


def test_prose_quotes_the_computed_numbers():
    assert "16 leaves" in _phase("cable").description
    assert "6:1" in _phase("reload").description
    assert "4:1" in _phase("fail").description
    assert "1,536" in _phase("fill").description


def test_arithmetic_block():
    a = ARITHMETIC
    assert (a.spine_ports, a.port_gbps, a.capacity_gbps, a.port_sum_gbps) == (32, 100, 3200, 3220)
    assert a.min_frame_bpps == 4.762
    assert [f.printed for f in a.forwarding_figures] == ["4.8 Bpps", "2.4 Bpps", "1.5 Bpps"]
    assert [f.line_rate_frame_bytes for f in a.forwarding_figures] == [63.3, 146.7, 246.7]
    assert (a.incast_share_ms, a.incast_whole_ms, a.buffer_share_estimate) == (0.427, 0.853, 0.5)
    assert [(d.spines, d.leaves, d.oversub_one_down) for d in a.designs] == [(1, 8, 0.0), (2, 16, 6.0), (4, 32, 4.0)]
    assert "not re-read" in a.power_provenance
    assert "illustration" in a.leaf_design_note


def test_wire_keys_are_what_the_frontend_reads():
    body = TestClient(api).get("/api/row").json()
    assert set(body) == {"trace", "viz", "arithmetic", "introTitle", "intro"}
    step = body["trace"][4]
    for key in ("spineStates", "spinesUp", "linksPerLeafPerSpine", "leaves", "leafPairs",
                "serverPorts", "spinePortsUsed", "spinePortsFree", "linksUp", "leafDownGbps",
                "leafUplinkGbps", "leafOversub", "leafRatio", "pathsPerServer",
                "serverPortsCutOff", "oneSpineServerPortsCutOff", "spineWatts",
                "elapsedSeconds", "activeRegions"):
        assert key in step, key
    assert TestClient(api).get("/api/scenarios").status_code == 404
