"""Full-trace invariants for the S3248T-ON engine, both builds."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.budget import BUILD_BY_ID, BUILDS, COPPER_PORTS, DEFAULT_BUILD, endpoints, racks_per_switch
from app.engine import (
    ARITHMETIC,
    PHASES,
    arithmetic,
    failing_endpoint,
    port_of,
    rack_rows,
    simulate,
)
from app.main import app as api
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=list(PHASES), anatomy=ANATOMY)
IDS = [b.id for b in BUILDS]


def _phase(trace, name):
    return next(s for s in trace if s.phase == name)


def test_trace_invariants_for_every_build():
    for b in BUILDS:
        assert_trace_invariants(simulate(b.id), PROFILE)
        assert [s.phase for s in simulate(b.id)] == list(PHASES)
        assert_deterministic(lambda b=b: simulate(b.id))
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module
    import app.scenarios as scenarios_module

    assert_engine_is_pure(engine_module)
    assert_engine_is_pure(scenarios_module)


def test_the_trace_is_nine_steps_and_the_default_is_one_port_per_server():
    assert len(simulate()) == 9
    assert simulate() == simulate(DEFAULT_BUILD.id)


# --- the spec's invariants ----------------------------------------------------


@pytest.mark.parametrize("build_id", IDS)
def test_nothing_reachable_drops_while_the_fabric_is_down(build_id):
    trace = simulate(build_id)
    down = [s for s in trace if s.fabric_down]
    assert [s.phase for s in down] == ["fabric-down"]
    before = trace[down[0].step - 1]
    for s in down:
        assert s.endpoints_reachable == before.endpoints_reachable == s.endpoints_total
        assert s.idracs_reachable == s.idracs_total
        assert s.idracs_cut_off == 0
        assert s.in_band_idracs_cut_off == 8


@pytest.mark.parametrize("build_id", IDS)
def test_no_idrac_is_ever_cut_off(build_id):
    for s in simulate(build_id):
        assert s.idracs_cut_off == 0, s.phase
        if s.phase in ("uplinks", "fabric-down", "supply-pull", "port-fail", "steady"):
            assert s.idracs_reachable == s.idracs_total, s.phase


@pytest.mark.parametrize("build_id", IDS)
def test_supply_load_never_passes_its_rating_and_the_pull_keeps_the_switch_up(build_id):
    trace = simulate(build_id)
    for s in trace:
        assert 0 <= s.supply_load_pct <= 100
        assert s.supply_load_pct == {0: 0.0, 1: 38.5, 2: 19.3}[s.supplies_on]
        assert s.switch_up == (s.supplies_on > 0)
    pull = _phase(trace, "supply-pull")
    assert pull.supplies_on == 1 and pull.switch_up
    assert pull.endpoints_reachable == pull.endpoints_total
    assert "38.5%" in pull.label


@pytest.mark.parametrize("build_id", IDS)
def test_ports_always_add_to_forty_eight(build_id):
    for s in simulate(build_id):
        assert s.ports_used + s.ports_failed + s.ports_free == COPPER_PORTS
        assert len(s.port_states) == COPPER_PORTS
        assert s.ports_used == s.port_states.count("linked") == s.endpoints_linked
        assert s.ports_failed == s.port_states.count("failed")
        assert sum(s.rack_endpoints_linked) == s.endpoints_linked
        if not s.switch_up:
            assert set(s.port_states) == {"off"}
        assert s.linked_gbps == s.endpoints_linked
        assert s.uplink_gbps == 100 * s.uplinks_up
        # The copper side never reaches the uplinks.
        assert s.linked_gbps < 200


@pytest.mark.parametrize(
    "build_id, per, racks, used, free, idracs",
    [("one-port-per-server", 13, 3, 39, 9, 24), ("second-bmc-port", 21, 2, 42, 6, 16)],
)
def test_the_counts_of_each_build(build_id, per, racks, used, free, idracs):
    s = _phase(simulate(build_id), "uplinks")
    assert (s.endpoints_per_rack, s.racks, s.endpoints_total) == (per, racks, used)
    assert (s.ports_used, s.ports_free, s.idracs_total) == (used, free, idracs)
    assert s.endpoints_reachable == used and s.uplinks_up == 2
    linked = _phase(simulate(build_id), "endpoints")
    assert linked.endpoints_linked == used and linked.endpoints_reachable == 0
    assert linked.label == f"{used} management ports link up; {free} are left"


@pytest.mark.parametrize("build_id", IDS)
def test_a_port_failure_costs_one_endpoint_and_then_one_spare(build_id):
    trace = simulate(build_id)
    rack = BUILD_BY_ID[build_id].rack
    used = racks_per_switch(rack) * endpoints(rack)
    fail, steady = _phase(trace, "port-fail"), _phase(trace, "steady")
    r, endpoint = failing_endpoint(rack)
    port = port_of(rack, r, "pdu")
    assert fail.endpoint_down == endpoint and fail.port_states[port] == "failed"
    assert fail.endpoints_reachable == used - 1
    assert fail.idracs_reachable == fail.idracs_total      # it was a PDU
    assert fail.ports_free == COPPER_PORTS - used          # the spares are untouched
    assert steady.endpoint_down is None
    assert steady.endpoints_reachable == used
    assert steady.port_states[port] == "failed" and steady.port_states[used] == "linked"
    assert steady.ports_free == fail.ports_free - 1
    assert f"port {port + 1}" in fail.label and f"port {used + 1}" in steady.label


def test_port_order_follows_the_rack_rows():
    rack = DEFAULT_BUILD.rack
    assert [(i, c) for i, _l, c in rack_rows(rack)] == [("idrac", 8), ("leaf", 2), ("pdu", 2), ("ctrl", 1)]
    assert port_of(rack, 0, "idrac", 0) == 0
    assert port_of(rack, 0, "ctrl") == 12
    assert port_of(rack, 2, "pdu") == 36
    two = BUILD_BY_ID["second-bmc-port"].rack
    assert [i for i, _l, _c in rack_rows(two)] == ["idrac", "bmc2", "leaf", "pdu", "ctrl"]
    assert port_of(two, 1, "pdu") == 39


def test_lit_regions_agree_with_the_state():
    for b in BUILDS:
        for s in simulate(b.id):
            lit = set(s.active_regions)
            assert ("data-fabric" in lit) == s.fabric_down
            for i in (1, 2, 3):
                if f"rack-{i}" in lit:
                    assert i <= s.racks
            if s.supplies_on == 0:
                assert not lit & {"psu-1", "psu-2"}
    assert "psu-1" not in _phase(simulate(), "supply-pull").active_regions


def test_prose_quotes_the_computed_numbers():
    trace = simulate()
    assert "3 x 13 = 39" in _phase(trace, "endpoints").description
    up = _phase(trace, "uplinks").description
    assert "48 Gb/s" in up and "200 Gb/s" in up and "0.24:1" in up and "288 Gb/s" in up and "576 Gb/s" in up
    assert "212 / 550 = 38.5%" in _phase(trace, "power").description
    assert "8 cut off" in _phase(trace, "fabric-down").description
    two = simulate("second-bmc-port")
    assert "2 x 21 = 42" in _phase(two, "endpoints").description


def test_no_step_claims_a_measured_wattage():
    """Dell gives only a maximum. Every mention of the load says so."""
    for s in simulate():
        if "38.5" in s.description or "19.3" in s.description:
            text = s.description.lower()
            assert "maximum" in text or "worst case" in text or "at most" in text, s.phase


def test_arithmetic_block():
    a = ARITHMETIC
    assert (a.port_sum_gbps, a.fabric_gbps, a.comparison_capacity_gbps) == (288, 576, 288)
    assert a.min_frame_mpps == 428.6 and a.comparison_line_rate_frame_bytes == 70.0
    assert (a.downlink_gbps, a.uplink_total_gbps, a.down_over_up) == (48, 200, 0.24)
    assert (a.load_pct_one_supply, a.load_pct_two_supplies) == (38.5, 19.3)
    assert (a.btu_published, a.btu_from_watts, a.watts_from_btu) == (349.06, 723.4, 102.3)
    assert (a.endpoints_per_rack, a.racks, a.ports_used, a.ports_free) == (13, 3, 39, 9)
    assert [(b.id, b.endpoints_per_rack, b.racks, b.ports_used, b.ports_free) for b in a.builds] == [
        ("one-port-per-server", 13, 3, 39, 9), ("second-bmc-port", 21, 2, 42, 6)]
    b = arithmetic("second-bmc-port")
    assert b.second_bmc and (b.endpoints_per_rack, b.racks, b.ports_free) == (21, 2, 6)
    assert "not Dell figures" in a.illustrative_note


def test_scenarios_endpoint_and_404():
    client = TestClient(api)
    infos = client.get("/api/scenarios").json()
    assert [i["id"] for i in infos] == ["second-bmc-port"]
    assert (infos[0]["endpointsPerRack"], infos[0]["racks"], infos[0]["portsFree"]) == (21, 2, 6)
    body = client.get("/api/oob?scenario=second-bmc-port").json()
    assert body["scenario"] == "second-bmc-port" and len(body["trace"]) == 9
    assert body["arithmetic"]["buildId"] == "second-bmc-port"
    assert client.get("/api/oob?scenario=nope").status_code == 404


def test_a_scenario_never_changes_the_default_trace():
    client = TestClient(api)
    before = client.get("/api/oob").json()
    client.get("/api/oob?scenario=second-bmc-port")
    assert client.get("/api/oob").json() == before
    assert before["scenario"] is None


def test_wire_keys_are_what_the_frontend_reads():
    body = TestClient(api).get("/api/oob").json()
    step = body["trace"][5]
    for key in ("suppliesOn", "supplyLoadPct", "endpointsReachable", "idracsCutOff",
                "inBandIdracsCutOff", "portsFree", "portStates", "rackEndpointsLinked",
                "endpointDown", "uplinksUp", "fabricDown"):
        assert key in step, key
    for key in ("portSumGbps", "fabricGbps", "minFrameMpps", "loadPctOneSupply",
                "btuFromWatts", "wattsFromBtu", "rackRows", "secondBmc"):
        assert key in body["arithmetic"], key
