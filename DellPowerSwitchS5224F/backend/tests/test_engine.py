"""Full-trace invariants for the S5224F-ON engine, every build."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.budget import BUILD_BY_ID, BUILDS, DEFAULT_BUILD, QSFP28_PORTS, build_budget, oversub
from app.engine import (
    ARITHMETIC,
    PAIR_PHASES,
    SINGLE_PHASES,
    SWITCH_A,
    SWITCH_B,
    arithmetic,
    live_links,
    phases_of,
    ratio_text,
    simulate,
    uplink_roles,
)
from app.main import app as api
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PAIR_PROFILE = TraceProfile(phases=list(PAIR_PHASES), anatomy=ANATOMY)
SINGLE_PROFILE = TraceProfile(phases=list(SINGLE_PHASES), anatomy=ANATOMY)
PAIR_BUILDS = [b.id for b in BUILDS if b.pair]


def _phase(trace, name):
    return next(s for s in trace if s.phase == name)


def test_trace_invariants_for_every_build():
    for b in BUILDS:
        profile = PAIR_PROFILE if b.pair else SINGLE_PROFILE
        assert_trace_invariants(simulate(b.id), profile)
        assert [s.phase for s in simulate(b.id)] == list(phases_of(b))
    assert_deterministic(simulate)
    for b in BUILDS:
        assert_deterministic(lambda b=b: simulate(b.id))


def test_engine_is_pure():
    import app.engine as engine_module
    import app.scenarios as scenarios_module

    assert_engine_is_pure(engine_module)
    assert_engine_is_pure(scenarios_module)


def test_the_default_trace_is_the_two_port_pair():
    assert simulate() == simulate(DEFAULT_BUILD.id)
    assert _phase(simulate(), "vlt").label == (
        "The pair link takes 2 of the 4 uplink ports per switch: 3:1"
    )


# --- the spec's pinned numbers, read off the trace ----------------------------


def test_one_switch_alone_is_one_and_a_half_to_one():
    s = _phase(simulate(), "ports")
    assert (s.down_gbps, s.uplink_gbps, s.oversub) == (600, 400, 1.5)
    assert s.label == "One switch alone: 600 Gb/s down, 400 Gb/s up, 1.5:1"
    # Two cables are not redundancy until the pair forms.
    assert (s.servers_dual_homed, s.servers_single_homed, s.server_gbps_available) == (0, 24, 25)


@pytest.mark.parametrize(
    "build_id, down, up, ratio, servers",
    [
        ("vlt-pair-100g", 600, 200, 3.0, 24),
        ("vlt-pair-100g-one-link", 600, 300, 2.0, 24),
        ("vlt-pair-25g", 550, 400, 1.375, 22),
    ],
)
def test_the_pair_step_of_each_build(build_id, down, up, ratio, servers):
    s = _phase(simulate(build_id), "vlt")
    assert (s.down_gbps, s.uplink_gbps, s.oversub, s.servers) == (down, up, ratio, servers)
    assert s.pair_formed and s.vlti_live
    assert (s.servers_dual_homed, s.server_gbps_available) == (servers, 50)


def test_the_reload_step_shows_half_the_rack_and_no_server_down():
    trace = simulate()
    serve, reload = _phase(trace, "serve"), _phase(trace, "reload")
    assert serve.rack_uplink_gbps == 400 and reload.rack_uplink_gbps == 200
    assert reload.rack_uplink_gbps * 2 == serve.rack_uplink_gbps
    assert (reload.uplink_gbps, reload.oversub) == (200, 3.0)
    assert reload.server_gbps_available * 2 == serve.server_gbps_available == 50
    assert reload.servers_down == 0 and reload.servers_single_homed == 24
    assert reload.single_switch_servers_down == 24
    assert reload.switches_forwarding == [SWITCH_A]
    # The survivor's pair-link ports carry nothing.
    assert reload.uplink_roles_a == ["spine", "spine", "idle", "idle"]
    assert reload.uplink_roles_b == ["off"] * 4 and not reload.vlti_live


def test_the_pair_has_no_more_way_out_than_one_switch():
    """2 x 200 = 400 = one switch with four ports up."""
    pair = _phase(simulate(), "serve").rack_uplink_gbps
    single = _phase(simulate("one-switch"), "serve").rack_uplink_gbps
    assert pair == single == 400


@pytest.mark.parametrize("build_id", PAIR_BUILDS)
def test_no_server_is_ever_down_in_a_pair(build_id):
    trace = simulate(build_id)
    assert all(s.servers_down == 0 for s in trace)
    assert [s.phase for s in trace if s.single_switch_servers_down] == ["reload", "rejoin"]


def test_one_switch_takes_the_rack_down_for_the_reload():
    trace = simulate("one-switch")
    assert [s.servers_down for s in trace] == [0, 0, 0, 0, 0, 0, 24, 0]
    reload = _phase(trace, "reload")
    assert reload.uplink_gbps == reload.rack_uplink_gbps == 0 and reload.oversub == 0.0
    assert all(s.uplink_roles_b == ["off"] * 4 and SWITCH_B not in s.switches_up for s in trace)
    assert not any(s.pair_formed for s in trace)
    assert not any(SWITCH_B in s.active_regions or "vlt-link" in s.active_regions for s in trace)


# --- every counter is derived -------------------------------------------------


@pytest.mark.parametrize("build_id", [b.id for b in BUILDS])
def test_counters_follow_from_the_budget_on_every_step(build_id):
    build = BUILD_BY_ID[build_id]
    for s in simulate(build_id):
        fwd = len(s.switches_forwarding)
        bud = build_budget(build) if s.pair_formed else oversub(servers=build_budget(build).servers)
        if fwd:
            assert (s.down_gbps, s.uplink_gbps) == (bud.down_gbps, bud.up_gbps), s.phase
            assert s.oversub == s.down_gbps / s.uplink_gbps
        else:
            assert (s.down_gbps, s.uplink_gbps, s.oversub) == (0, 0, 0.0)
        assert s.rack_uplink_gbps == s.uplink_gbps * fwd
        links = live_links(build, tuple(s.switches_forwarding), s.pair_formed)
        assert s.server_gbps_available == links * 25
        assert s.servers_dual_homed + s.servers_single_homed + s.servers_down in (0, s.servers)
        assert set(s.switches_forwarding) <= set(s.switches_up)
        # Uplink Gb/s is the count of spine ports on a forwarding switch.
        for sw, roles in ((SWITCH_A, s.uplink_roles_a), (SWITCH_B, s.uplink_roles_b)):
            assert len(roles) == QSFP28_PORTS
            if sw in s.switches_forwarding:
                assert roles.count("spine") * 100 == s.uplink_gbps
            else:
                assert "spine" not in roles and "idle" not in roles
        lit = sum(r in ("spine", "vlti") for r in s.uplink_roles_a + s.uplink_roles_b)
        assert s.ports_up_100 == lit


def test_uplink_roles_by_case():
    two, sfp = BUILD_BY_ID["vlt-pair-100g"], BUILD_BY_ID["vlt-pair-25g"]
    both, a = (SWITCH_A, SWITCH_B), (SWITCH_A,)
    assert uplink_roles(two, SWITCH_A, both, both, False) == ["spine"] * 4
    assert uplink_roles(two, SWITCH_A, both, both, True) == ["spine", "spine", "vlti", "vlti"]
    assert uplink_roles(two, SWITCH_A, a, a, True) == ["spine", "spine", "idle", "idle"]
    assert uplink_roles(two, SWITCH_B, a, a, True) == ["off"] * 4
    # A rejoining switch has its pair link up before it forwards.
    assert uplink_roles(two, SWITCH_B, both, a, True) == ["off", "off", "vlti", "vlti"]
    assert uplink_roles(sfp, SWITCH_A, both, both, True) == ["spine"] * 4


def test_lit_regions_agree_with_the_switch_states():
    for b in BUILDS:
        for s in simulate(b.id):
            for sw in (SWITCH_A, SWITCH_B):
                if sw in s.active_regions:
                    assert sw in s.switches_up, (b.id, s.phase)
            servers = [r for r in s.active_regions if r.startswith("server-")]
            assert len(servers) in (0, s.servers), (b.id, s.phase)
            if "vlt-link" in s.active_regions:
                assert s.vlti_live, (b.id, s.phase)


def test_the_25g_build_leaves_two_servers_uncabled():
    for s in simulate("vlt-pair-25g"):
        assert s.servers == 22
        assert "server-23" not in s.active_regions and "server-24" not in s.active_regions
    assert _phase(simulate("vlt-pair-25g"), "serve").ports_up_25 == 48


def test_prose_quotes_the_computed_numbers():
    for b in BUILDS:
        bud = build_budget(b)
        r = ratio_text(bud.ratio)
        trace = simulate(b.id)
        if b.pair:
            vlt = _phase(trace, "vlt")
            assert f"{r}:1" in vlt.label and f"{bud.up_gbps} Gb/s" in vlt.description
            reload = _phase(trace, "reload")
            assert f"{bud.up_gbps} Gb/s" in reload.label and f"{r}:1" in reload.description
        else:
            assert "24" in _phase(trace, "reload").label
    assert "1.33 MB" in _phase(simulate(), "serve").description
    assert "0.43 ms" in _phase(simulate(), "serve").description
    assert "to confirm" in _phase(simulate("vlt-pair-25g"), "vlt").description.lower()


def test_no_step_carries_a_wattage():
    """The sheet gives two figures and no split, so no step has watts."""
    assert not [f for f in type(simulate()[0]).model_fields if "watt" in f]
    assert (ARITHMETIC.power.typical_watts, ARITHMETIC.power.max_watts) == (200, 455)
    assert "not re-read" in ARITHMETIC.power.provenance


# --- the arithmetic block -----------------------------------------------------


def test_arithmetic_block():
    a = ARITHMETIC
    assert (a.down_gbps, a.uplink_gbps_alone, a.uplink_gbps_paired) == (600, 400, 200)
    assert (a.oversub_alone, a.oversub_paired) == (1.5, 3.0)
    assert (a.port_sum_gbps, a.published_capacity_gbps) == (1_000, 1_080)
    assert (a.buffer_mb, a.buffer_per_port_mb, a.buffer_per_port_ms) == (32, 1.333, 0.427)
    assert a.uplink_burst_fill_us == 28.4 and a.latency_ns == 881
    assert a.line_rate_mpps == 1488.1
    assert [f.mpps for f in a.forwarding_figures] == [720, 954, 1_420]
    assert all(f.source for f in a.forwarding_figures)
    assert (a.power.amps_at_110, a.power.amps_at_220, a.power.btu_per_hour) == (4.2, 2.1, 1_552)
    assert (a.power.computed_amps_at_110, a.power.computed_amps_at_220) == (4.14, 2.07)


def test_the_builds_table_is_the_specs_five_rows():
    rows = {r.id: r for r in ARITHMETIC.builds}
    assert list(rows) == [
        "one-switch", "vlt-pair-100g", "vlt-pair-100g-one-link", "vlt-pair-25g", "reload",
    ]
    assert [(r.uplink_gbps, r.oversub) for r in rows.values()] == [
        (400, 1.5), (200, 3.0), (300, 2.0), (400, 1.375), (200, 3.0),
    ]
    assert rows["vlt-pair-25g"].servers == 22 and not rows["vlt-pair-25g"].confirmed
    assert all(r.confirmed for i, r in rows.items() if i != "vlt-pair-25g")
    assert rows["reload"].rack_uplink_gbps == 200 and rows["reload"].server_gbps_available == 25
    # Each build's row agrees with its own trace.
    for b in BUILDS:
        serve = _phase(simulate(b.id), "serve")
        row = rows[b.id]
        assert (row.servers, row.down_gbps, row.uplink_gbps, row.oversub) == (
            serve.servers, serve.down_gbps, serve.uplink_gbps, serve.oversub)
        assert row.rack_uplink_gbps == serve.rack_uplink_gbps
        assert row.server_gbps_available == serve.server_gbps_available
    assert arithmetic("vlt-pair-25g").servers == 22


# --- the API ------------------------------------------------------------------


def test_scenarios_endpoint_and_404():
    client = TestClient(api)
    infos = client.get("/api/scenarios").json()
    assert [i["id"] for i in infos] == ["one-switch", "vlt-pair-100g-one-link", "vlt-pair-25g"]
    assert [i["oversub"] for i in infos] == [1.5, 2.0, 1.375]
    assert [i["serversDownAtReload"] for i in infos] == [24, 0, 0]
    assert [i["confirmed"] for i in infos] == [True, True, False]
    for i in infos:
        body = client.get(f"/api/pair?scenario={i['id']}").json()
        assert body["scenario"] == i["id"] and body["arithmetic"]["buildId"] == i["id"]
        assert body["introTitle"] and body["intro"]
    assert client.get("/api/pair?scenario=nope").status_code == 404
    # The default build is not a scenario: it is the default trace.
    assert client.get("/api/pair?scenario=vlt-pair-100g").status_code == 404


def test_a_scenario_never_changes_the_default_trace():
    client = TestClient(api)
    before = client.get("/api/pair").json()
    for sid in ("one-switch", "vlt-pair-100g-one-link", "vlt-pair-25g"):
        client.get(f"/api/pair?scenario={sid}")
    assert client.get("/api/pair").json() == before
    assert before["scenario"] is None and before["arithmetic"]["buildId"] == "vlt-pair-100g"


def test_scenario_text_is_leveled_at_five_levels():
    client = TestClient(api)
    for sid in ("one-switch", "vlt-pair-100g-one-link", "vlt-pair-25g"):
        seen = set()
        for level in range(1, 6):
            body = client.get(f"/api/pair?scenario={sid}&level={level}").json()
            seen.add((body["introTitle"], body["intro"], body["trace"][-1]["description"]))
        assert len(seen) == 5, sid
    summaries = {
        client.get(f"/api/scenarios?level={lv}").json()[0]["summary"] for lv in range(1, 6)
    }
    assert len(summaries) == 5
