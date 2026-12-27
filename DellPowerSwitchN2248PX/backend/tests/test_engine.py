"""Full-trace invariants for the N2248PX-ON engine, every run."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.budget import OWN_DRAW_W, budget_w, shed
from app.engine import (
    ARITHMETIC,
    DEFAULT_PHASES,
    DEFAULT_RUN,
    LOW_LINE_PHASES,
    RUNS,
    arithmetic,
    devices_of,
    simulate,
)
from app.main import app as api
from app.scenarios import SCENARIOS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILES = {
    DEFAULT_PHASES: TraceProfile(phases=list(DEFAULT_PHASES), anatomy=ANATOMY),
    LOW_LINE_PHASES: TraceProfile(phases=list(LOW_LINE_PHASES), anatomy=ANATOMY),
}


def _phase(trace, name):
    return next(s for s in trace if s.phase == name)


def test_trace_invariants_for_every_run():
    for run in RUNS:
        trace = simulate(run.id)
        assert_trace_invariants(trace, PROFILES[run.phases])
        assert [s.phase for s in trace] == list(run.phases)
        assert_deterministic(lambda run=run: simulate(run.id))
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module
    import app.scenarios as scenarios_module

    assert_engine_is_pure(engine_module)
    assert_engine_is_pure(scenarios_module)


def test_the_default_trace_is_the_class_based_run_moved_to_240():
    assert simulate() == simulate(DEFAULT_RUN.id)
    assert [s.phase for s in simulate()] == list(DEFAULT_PHASES)
    assert {r.id for r in RUNS} == {DEFAULT_RUN.id, *SCENARIOS}


# --- the spec's pinned numbers, read off the trace ----------------------------


def test_the_budget_on_every_step_is_dells_row_for_the_feed():
    t = simulate()
    assert [s.poe_budget_w for s in t] == [0, 624, 624, 1_479, 2_160, 2_160, 1_274, 2_160]
    assert [s.line_voltage for s in t] == [120, 120, 120, 120, 240, 240, 240, 240]
    assert [s.supplies_installed for s in t] == [1, 1, 1, 2, 2, 2, 1, 2]
    for run in RUNS:
        for s in simulate(run.id):
            want = budget_w(s.supplies_installed, s.line) if s.switch_on else 0
            assert s.poe_budget_w == want, (run.id, s.phase)


def test_one_supply_on_120_powers_ten_of_thirty_two():
    s = _phase(simulate(), "plug")
    assert s.devices_connected == 32
    assert s.poe_demand_w == 18 * 30 + 14 * 60 == 1_380
    assert (s.ports_powered, s.ports_denied, s.aps_powered, s.cameras_powered) == (10, 22, 10, 0)
    assert s.poe_reserved_w == 600 and s.headroom_w == 24 and s.shortfall_w == 1_380 - 624
    assert s.label == "32 devices ask for 1,380 W: 10 power, 22 wait"
    assert s.port_states[24:34] == ["powered"] * 10 and s.port_states[34:38] == ["denied"] * 4
    assert s.port_states[:18] == ["denied"] * 18 and s.port_states[18:24] == ["empty"] * 6


def test_a_second_supply_powers_all_thirty_two():
    s = _phase(simulate(), "second-supply")
    assert (s.ports_powered, s.ports_denied, s.poe_reserved_w, s.headroom_w) == (32, 0, 1_380, 99)


def test_the_signature_step_changes_only_the_outlet():
    t = simulate()
    before, after = _phase(t, "second-supply"), _phase(t, "high-line")
    assert after.label == "Moved to 240 V: the same two supplies give 2,160 W, not 1,479 W"
    assert (before.line_voltage, after.line_voltage) == (120, 240)
    assert (before.poe_budget_w, after.poe_budget_w) == (1_479, 2_160)
    same = ("supplies_installed", "devices_connected", "ports_powered", "poe_reserved_w", "poe_drawn_w")
    for field in same:
        assert getattr(before, field) == getattr(after, field), field


def test_a_full_faceplate_reserves_exactly_the_budget():
    s = _phase(simulate(), "fill")
    assert (s.devices_connected, s.ports_powered, s.poe_reserved_w, s.headroom_w) == (48, 48, 2_160, 0)
    assert s.poe_drawn_w == 24 * 14 + 24 * 32 == 1_104


def test_the_shed_step_turns_off_exactly_what_must_go_in_order():
    t = simulate()
    full, lost = _phase(t, "fill"), _phase(t, "supply-lost")
    assert lost.poe_budget_w == 1_274
    assert full.poe_reserved_w - lost.poe_budget_w == 886
    # 24 cameras (low priority) from port 24 down, then 3 access points
    # (high priority) from port 48 down. The test fails if the order changes.
    assert lost.shed_order == [*range(24, 0, -1), 48, 47, 46]
    assert (lost.ports_shed, lost.shed_w) == (27, 900)
    assert (lost.ports_powered, lost.aps_powered, lost.cameras_powered) == (21, 21, 0)
    assert lost.poe_reserved_w == 1_260 and lost.headroom_w == 14
    assert lost.port_states.count("shed") == 27 and lost.port_states.count("powered") == 21
    assert lost.ports_denied == 0
    # One fewer shed port would not fit.
    assert lost.poe_reserved_w + 60 > lost.poe_budget_w
    assert lost.label == "One supply pulled: 1,274 W left, 27 ports turned off"


@pytest.mark.parametrize("run_id", [r.id for r in RUNS])
def test_the_shed_order_is_the_budget_modules_on_every_supply_loss(run_id):
    run = next(r for r in RUNS if r.id == run_id)
    t = simulate(run_id)
    i = next(i for i, s in enumerate(t) if s.phase == "supply-lost")
    before = tuple(n + 1 for n, st in enumerate(t[i - 1].port_states) if st == "powered")
    want = shed(devices_of("supply-lost"), before, t[i].poe_budget_w, run.mode)
    assert tuple(t[i].shed_order) == want


def test_the_supply_comes_back_and_so_does_every_port():
    s = simulate()[-1]
    assert (s.phase, s.poe_budget_w, s.ports_powered, s.ports_shed) == ("restored", 2_160, 48, 0)


# --- invariants on every step of every run ------------------------------------


@pytest.mark.parametrize("run_id", [r.id for r in RUNS])
def test_reserved_never_exceeds_the_budget(run_id):
    for s in simulate(run_id):
        assert s.poe_reserved_w <= s.poe_budget_w, s.phase
        assert s.reserved_over_budget_w == 0
        assert s.headroom_w == s.poe_budget_w - s.poe_reserved_w
        assert s.shortfall_w == max(0, s.poe_demand_w - s.poe_budget_w)


@pytest.mark.parametrize("run_id", [r.id for r in RUNS])
def test_what_is_drawn_plus_the_switch_fits_the_supplies(run_id):
    for s in simulate(run_id):
        assert s.poe_drawn_w <= s.poe_reserved_w, s.phase
        if s.switch_on:
            assert s.switch_draw_w == OWN_DRAW_W
            assert s.poe_drawn_w + OWN_DRAW_W <= s.supply_output_w, s.phase
            assert s.poe_budget_w + OWN_DRAW_W <= s.supply_output_w + 1e-9, s.phase
        else:
            assert (s.switch_draw_w, s.supply_output_w, s.poe_budget_w, s.ports_powered) == (0, 0, 0, 0)


@pytest.mark.parametrize("run_id", [r.id for r in RUNS])
def test_port_states_and_counters_agree(run_id):
    for s in simulate(run_id):
        assert len(s.port_states) == 48
        c = {k: s.port_states.count(k) for k in ("empty", "off", "powered", "denied", "shed")}
        assert c["powered"] == s.ports_powered == s.cameras_powered + s.aps_powered
        assert c["denied"] == s.ports_denied and c["shed"] == s.ports_shed == len(s.shed_order)
        assert 48 - c["empty"] == s.devices_connected
        assert all(s.port_states[n - 1] == "shed" for n in s.shed_order)
        assert (c["off"] > 0) <= (not s.switch_on)


def test_ports_powered_only_falls_where_a_step_sheds():
    for run in RUNS:
        t = simulate(run.id)
        for a, b in zip(t, t[1:]):
            if b.ports_powered < a.ports_powered:
                assert b.ports_shed > 0, (run.id, b.phase)
    # In the default trace that is the supply loss and nowhere else.
    assert [s.phase for s in simulate() if s.ports_shed] == ["supply-lost"]
    assert [s.ports_powered for s in simulate()] == [0, 0, 10, 32, 32, 48, 21, 48]


def test_no_step_shows_a_port_powered_past_its_type():
    for run in RUNS:
        for s in simulate(run.id):
            assert s.cameras_powered <= 24 and s.aps_powered <= 24
            assert s.poe_reserved_w <= 2_160


# --- the other runs -----------------------------------------------------------


def test_lldp_powers_more_on_the_same_outlet_and_sheds_fewer():
    t = simulate("lldp-negotiated")
    plug, full, lost = _phase(t, "plug"), _phase(t, "fill"), _phase(t, "supply-lost")
    assert (plug.aps_powered, plug.cameras_powered, plug.poe_reserved_w) == (14, 3, 14 * 40 + 3 * 20)
    assert plug.ports_powered == 17 > _phase(simulate(), "plug").ports_powered
    assert full.poe_reserved_w == 24 * 20 + 24 * 40 == 1_440
    assert lost.shed_order == list(range(24, 15, -1)) and lost.shed_w == 180
    assert lost.ports_shed == 9 < _phase(simulate(), "supply-lost").ports_shed
    # The feeds and budgets are the default run's; only the reservation differs.
    assert [s.poe_budget_w for s in t] == [s.poe_budget_w for s in simulate()]


def test_left_on_120_a_full_switch_is_681_w_short_and_new_ports_displace_cameras():
    t = simulate("stays-on-120v")
    assert all(s.line_voltage == 120 for s in t)
    full, lost, back = _phase(t, "fill"), _phase(t, "supply-lost"), _phase(t, "restored")
    assert (full.poe_budget_w, full.poe_demand_w, full.shortfall_w) == (1_479, 2_160, 681)
    assert (full.aps_powered, full.cameras_powered, full.poe_reserved_w) == (24, 1, 1_470)
    # Ten new high-priority access points turn off 17 cameras that held power.
    assert full.shed_order == list(range(18, 1, -1)) and full.ports_denied == 6
    assert full.label == "Every port in use on 120 V: 681 W short, 23 ports dark"
    assert (lost.poe_budget_w, lost.ports_powered, lost.aps_powered) == (624, 10, 10)
    assert lost.shed_order == [1, *range(48, 34, -1)]
    assert (back.poe_budget_w, back.ports_powered) == (1_479, 25)


def test_scenarios_never_change_the_default_trace():
    base = [s.model_dump() for s in simulate()]
    for s in SCENARIOS:
        simulate(s)
        arithmetic(s)
    assert [s.model_dump() for s in simulate()] == base


# --- the arithmetic block and the API -----------------------------------------


def test_the_arithmetic_block_serves_dells_table_and_the_sums():
    a = ARITHMETIC
    assert [r.dell_w for r in a.budget_table] == [624, 1_479, 1_274, 2_160, 2_096, 2_160, 2_160]
    assert [r.read_today for r in a.budget_table] == [True, True, False, False, False, False, False]
    for r in a.budget_table:
        assert r.arithmetic and abs(r.computed_w - r.dell_w) < 1
        assert ("not re-read" in r.provenance) != r.read_today
    assert [(r.type3_alone, r.type2_alone, r.both_short_w) for r in a.buys] == [
        (10, 20, 1_536), (24, 24, 681), (21, 24, 886), (24, 24, 0),
    ]
    assert a.max_draw_computed_w == a.max_draw_w == 2_486
    assert (a.guard_above_w, a.guard_at_most_w) == (39, 54)
    assert a.stated_low_two_w == pytest.approx(1_384)
    assert len(a.ports) == 48 and sum(p.max_w for p in a.ports) == 2_160
    assert a.price_cad == 7_959.00 and "Not re-read" in a.price_note and "2026-12-17" in a.price_note
    assert arithmetic("lldp-negotiated").mode == "lldp" and a.mode == "class"


def test_api_serves_the_default_and_each_scenario_and_404s_an_unknown_one():
    client = TestClient(api)
    base = client.get("/api/outlet").json()
    assert base["scenario"] is None and len(base["trace"]) == 8
    assert base["trace"][4]["poeBudgetW"] == 2_160
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == list(SCENARIOS)
    by_id = {s["id"]: s for s in listed}
    assert by_id["lldp-negotiated"]["portsPoweredOnOneLowSupply"] == 17
    assert by_id["lldp-negotiated"]["portsShedAtSupplyLoss"] == 9
    assert by_id["stays-on-120v"]["portsShedAtSupplyLoss"] == 15
    for s in SCENARIOS:
        body = client.get(f"/api/outlet?scenario={s}").json()
        assert body["scenario"] == s and body["arithmetic"]["scenarioId"] == s
        assert body["introTitle"] and body["intro"]
    assert client.get("/api/outlet?scenario=nope").status_code == 404
    assert client.get("/api/outlet").json() == base
