"""Full-trace invariants for the Z9432F-ON engine, every build."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.budget import (
    BUILD_BY_ID,
    BUILDS,
    DEFAULT_BUILD,
    NORMAL,
    REVERSE,
    accepted,
    check_ports,
    over_budget,
)
from app.engine import ARITHMETIC, FAN_IDS, PHASES, PSU_IDS, arithmetic, simulate
from app.main import app as api
from app.scenarios import SCENARIOS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=list(PHASES), anatomy=ANATOMY)
ALL = [b.id for b in BUILDS]


def _phase(trace, name):
    return next(s for s in trace if s.phase == name)


def test_trace_invariants_for_every_build():
    for b in BUILDS:
        assert_trace_invariants(simulate(b.id), PROFILE)
        assert [s.phase for s in simulate(b.id)] == list(PHASES)
    assert_deterministic(simulate)
    for b in BUILDS:
        assert_deterministic(lambda b=b: simulate(b.id))


def test_engine_is_pure():
    import app.engine as engine_module
    import app.scenarios as scenarios_module

    assert_engine_is_pure(engine_module)
    assert_engine_is_pure(scenarios_module)


def test_the_default_trace_is_normal_airflow_with_four_20w_optics():
    assert simulate() == simulate(DEFAULT_BUILD.id)
    assert _phase(simulate(), "optics").label == (
        "32 optics checked against the airflow: four at 20 W fit, 500 W in all"
    )
    assert {s.airflow for s in simulate()} == {"io-to-psu"}
    assert {s.line_voltage for s in simulate()} == {"200-240"}


# --- the spec's pinned numbers, read off the trace ----------------------------


def test_the_optics_step_adds_up_to_500_watts_and_refuses_nothing():
    s = _phase(simulate(), "optics")
    assert s.optics_watts == 500 == 4 * 20 + 28 * 15
    assert s.optics_asked_watts == 500 and s.optics_ceiling_watts == 500
    assert s.optics_over_budget == 0 and s.rejected_optics == []
    assert (s.high_power_ports_used, s.high_power_ports_allowed) == (4, 4)
    assert [o.port for o in s.port_optics if o.verdict == "fits-high-power"] == [1, 2, 3, 4]
    assert all(o.ceiling_watts == (20 if o.port <= 4 else 15) for o in s.port_optics)


def test_the_hero_counter_is_zero_on_every_step_of_the_default_trace():
    assert all(s.optics_over_budget == 0 for s in simulate())


def test_the_same_port_map_on_reverse_airflow_is_not_zero():
    """The counterfactual beside the hero, and the reverse-airflow build's
    own counter, are the same function on the same port map."""
    default, reverse = simulate(), simulate("reverse-airflow")
    for d, r in zip(default, reverse):
        assert d.reverse_airflow_over_budget == r.optics_over_budget
    assert [s.reverse_airflow_over_budget for s in default] == [0, 0, 0, 4, 4, 4, 4, 4, 4]


def test_reverse_airflow_rejects_every_high_power_optic():
    s = _phase(simulate("reverse-airflow"), "optics")
    assert s.rejected_optics == [1, 2, 3, 4] and s.optics_over_budget == 4
    assert s.optics_watts == 420 == 28 * 15 and s.optics_asked_watts == 500
    assert (s.high_power_ports_used, s.high_power_ports_allowed) == (0, 0)
    assert s.optics_to_confirm == 28
    assert all("reverse airflow" in o.reason for o in s.port_optics if o.verdict == "rejected")
    assert _phase(simulate("reverse-airflow"), "links").links_up == 28


def test_a_fifth_20w_optic_is_rejected_on_normal_airflow():
    s = _phase(simulate("fifth-20w-optic"), "optics")
    assert s.rejected_optics == [5] and s.optics_over_budget == 1
    assert s.optics_watts == 485 and s.optics_asked_watts == 505
    assert s.high_power_ports_used == 4
    links = _phase(simulate("fifth-20w-optic"), "links")
    assert links.links_up == 31
    assert not links.port_optics[4].link_up and not links.port_optics[4].powered


def test_high_line_supply_fault_keeps_the_switch_on():
    s = _phase(simulate(), "psufault")
    assert s.switch_on and s.supplies_ok == 1 and not s.supplies_redundant
    assert s.links_up == 32 and s.optics_watts == 500
    before = _phase(simulate(), "traffic")
    assert before.supplies_redundant


def test_low_line_supply_fault_powers_the_switch_off():
    trace = simulate("low-line")
    assert not any(s.supplies_redundant for s in trace)
    s = _phase(trace, "psufault")
    assert not s.switch_on and not s.nos_up
    assert s.links_up == 0 and s.link_gbps == 0 and s.optics_watts == 0 and s.fans_ok == 0
    assert s.active_regions == []
    assert not any(o.powered or o.link_up for o in s.port_optics)
    steady = _phase(trace, "steady")
    assert steady.switch_on and steady.links_up == 32
    # The optics check itself does not depend on the feed.
    assert _phase(trace, "optics").optics_watts == 500


def test_one_fan_fault_is_inside_six_plus_one_and_changes_nothing_else():
    trace = simulate()
    before, s = _phase(trace, "traffic"), _phase(trace, "fanfault")
    assert s.fans_ok == 6 and s.cooling_within_rating
    assert (s.links_up, s.optics_watts) == (before.links_up, before.optics_watts)
    assert "fan-4" not in s.active_regions
    assert sum(r in FAN_IDS for r in s.active_regions) == 6


def test_a_second_fan_fault_is_outside_the_rating_and_models_no_response():
    trace = simulate("second-fan-fault")
    before, s = _phase(trace, "traffic"), _phase(trace, "fanfault")
    assert s.fans_ok == 5 and not s.cooling_within_rating
    assert (s.links_up, s.optics_watts, s.switch_on) == (before.links_up, before.optics_watts, True)
    assert "not read" in s.description
    assert [x.cooling_within_rating for x in trace].count(False) == 1


def test_the_traffic_step_states_the_floor_as_an_estimate():
    s = _phase(simulate(), "traffic")
    assert "288-byte" in s.label and "(estimate)" in s.label
    for figure in ("5.2 Bpps", "162.5 Mpps", "288 bytes", "595 Mpps", "19.0 Bpps", "595 bytes"):
        assert figure in s.description, figure


def test_the_chassis_estimate_carries_its_assumption():
    s = _phase(simulate(), "steady")
    assert "1,404 - 480 = 924 W (estimate)" in s.description
    assert "the sheet does not say" in s.description


# --- every counter is derived -------------------------------------------------


@pytest.mark.parametrize("build_id", ALL)
def test_counters_follow_from_the_port_check_on_every_step(build_id):
    build = BUILD_BY_ID[build_id]
    checks = check_ports(build.port_watts, build.airflow)
    for s in simulate(build_id):
        assert s.optics_plugged == 32 and s.optics_asked_watts == sum(build.port_watts)
        assert s.optics_watts == sum(o.watts for o in s.port_optics if o.powered)
        assert s.links_up == sum(o.link_up for o in s.port_optics)
        assert s.link_gbps == 400 * s.links_up
        assert s.optics_watts <= s.optics_ceiling_watts
        for o, c in zip(s.port_optics, checks):
            assert (o.port, o.watts, o.ceiling_watts, o.verdict) == (c.port, c.watts, c.ceiling, c.verdict)
            assert not o.link_up or o.powered
            assert not o.powered or (o.checked and accepted(c) and s.switch_on)
            assert o.watts <= o.ceiling_watts or o.verdict == "rejected"
        checked = s.port_optics[0].checked
        assert s.optics_over_budget == (over_budget(checks) if checked else 0)
        assert s.rejected_optics == ([c.port for c in checks if c.verdict == "rejected"] if checked else [])
        assert s.reverse_airflow_over_budget == (
            over_budget(check_ports(build.port_watts, REVERSE)) if checked else 0
        )


@pytest.mark.parametrize("build_id", ALL)
def test_nothing_is_powered_before_the_check_or_while_dark(build_id):
    for s in simulate(build_id):
        if s.phase in ("off", "standby", "boot") or not s.switch_on:
            assert s.optics_watts == 0 and s.links_up == 0, s.phase
        if not s.switch_on:
            assert not s.nos_up
    off = simulate(build_id)[0]
    assert (off.supplies_ok, off.fans_ok, off.switch_on) == (0, 0, False)


@pytest.mark.parametrize("build_id", ALL)
def test_a_rejected_optic_never_gets_power_or_a_link(build_id):
    for s in simulate(build_id):
        for o in s.port_optics:
            if o.verdict == "rejected":
                assert not o.powered and not o.link_up


@pytest.mark.parametrize("build_id", ALL)
def test_lit_regions_agree_with_the_state(build_id):
    for s in simulate(build_id):
        lit = set(s.active_regions)
        if not s.switch_on:
            assert not lit
        assert sum(r in FAN_IDS for r in lit) <= max(s.fans_ok, 0)
        assert sum(r in PSU_IDS for r in lit) <= s.supplies_ok
        if s.phase in ("off", "standby", "boot"):
            assert "ports" not in lit


def test_no_step_carries_a_chassis_wattage():
    """The 924 W estimate lives in the arithmetic block with its assumption,
    never on a step."""
    fields = set(simulate()[0].model_dump())
    assert not {f for f in fields if "chassis" in f or f in ("watts", "total_watts")}


# --- the arithmetic block -----------------------------------------------------


def test_arithmetic_block():
    a = ARITHMETIC
    assert (a.qsfp_dd_ports, a.qsfp_dd_gbps, a.sfp_plus_ports) == (32, 400, 2)
    assert a.port_sum_gbps == a.published_capacity_gbps == 12_800
    assert (a.all_port_watts, a.high_power_watts, a.high_power_ports) == (15, 20, 4)
    assert (a.optics_watts, a.optics_ceiling_watts, a.optics_share_of_max_percent) == (500, 500, 35.6)
    rows = {c.id: c for c in a.ceilings}
    assert (rows["all-15"].optics_watts, rows["all-15"].chassis_estimate_watts) == (480, 924)
    assert (rows["four-20"].optics_watts, rows["four-20"].chassis_estimate_watts) == (500, 904)
    assert "Estimate" in a.chassis_assumption and "does not say" in a.chassis_assumption
    f = a.forwarding
    assert (f.published_bpps, f.pps_per_port_mpps, f.pps_per_port_both_ways_mpps) == (5.2, 162.5, 81.25)
    assert (f.line_rate_floor_bytes, f.line_rate_floor_both_ways_bytes) == (287.7, 595.4)
    assert (f.min_frame_port_mpps, f.min_frame_box_bpps) == (595.2, 19.05)
    assert (a.buffer_mb, a.buffer_per_port_mb, a.buffer_per_port_us) == (132, 4.125, 82.5)
    assert (a.power.typical_watts, a.power.max_watts, a.power.headroom_watts) == (900, 1404, 504)
    assert (a.power.supplies, a.power.fans, a.power.fans_needed) == (2, 7, 6)
    assert "quoted, not re-read" in a.power.provenance
    assert "not read" in a.reverse_threshold and "any four" in a.which_four_ports


def test_builds_table_is_read_off_each_builds_own_trace():
    rows = {r.id: r for r in ARITHMETIC.builds}
    assert list(rows) == ALL
    assert (rows["normal-airflow"].optics_watts, rows["normal-airflow"].optics_over_budget) == (500, 0)
    assert (rows["reverse-airflow"].optics_watts, rows["reverse-airflow"].optics_over_budget,
            rows["reverse-airflow"].optics_to_confirm, rows["reverse-airflow"].links_up) == (420, 4, 28, 28)
    assert (rows["fifth-20w-optic"].optics_watts, rows["fifth-20w-optic"].optics_over_budget) == (485, 1)
    assert [r.id for r in rows.values() if not r.survives_supply_loss] == ["low-line"]
    for b in BUILDS:
        assert arithmetic(b.id).builds == ARITHMETIC.builds
        assert arithmetic(b.id).build_id == b.id


# --- scenarios over the API ---------------------------------------------------


def test_a_scenario_never_changes_the_default_trace():
    client = TestClient(api)
    before = client.get("/api/optics").json()
    for s in SCENARIOS:
        body = client.get(f"/api/optics?scenario={s}").json()
        assert body["scenario"] == s and body["arithmetic"]["buildId"] == s
        assert len(body["trace"]) == len(PHASES)
    assert client.get("/api/optics").json() == before
    assert before["scenario"] is None and before["arithmetic"]["buildId"] == "normal-airflow"


def test_unknown_scenario_is_404_and_the_list_is_served():
    client = TestClient(api)
    assert client.get("/api/optics?scenario=nope").status_code == 404
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == list(SCENARIOS)
    by = {s["id"]: s for s in listed}
    assert (by["reverse-airflow"]["opticsOverBudget"], by["reverse-airflow"]["opticsWatts"]) == (4, 420)
    assert by["fifth-20w-optic"]["opticsOverBudget"] == 1
    assert by["low-line"]["linksUpAfterSupplyLoss"] == 0
    assert by["second-fan-fault"]["linksUpAfterSupplyLoss"] == 32


def test_the_default_is_not_listed_as_a_scenario():
    assert DEFAULT_BUILD.id not in SCENARIOS
    assert set(SCENARIOS) | {DEFAULT_BUILD.id} == set(BUILD_BY_ID)
    assert BUILD_BY_ID["reverse-airflow"].airflow == REVERSE
    assert all(b.airflow == NORMAL for b in BUILDS if b.id != "reverse-airflow")
