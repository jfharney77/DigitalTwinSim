"""Invariants of the Slim's trace and of its three ceilings."""

from __future__ import annotations

import itertools

import pytest
from pydantic import ValidationError

from app.anatomy import ANATOMY
from app.engine import (
    COOLERS,
    CPUS,
    GPUS,
    PSUS,
    RAIL_SETTINGS,
    REST_W,
    SLOT_LIMIT_W,
    all_builds,
    build_row,
    build_summary,
    burst,
    efficiency,
    rail_amps,
    rail_cap_w,
    simulate,
    supply_unit,
    sustained,
    total_cap_w,
    unsupported_count,
)
from app.models import BudgetState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["off", "power", "post", "boot", "idle", "prepare", "ramp", "peak", "sustained", "done"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
SETTINGS = list(itertools.product(COOLERS, RAIL_SETTINGS))


def at(phase, cooler="125", rail="one-rail") -> BudgetState:
    return next(s for s in simulate(cooler, rail) if s.phase == phase)


@pytest.mark.parametrize("cooler,rail", SETTINGS)
def test_trace_invariants(cooler, rail):
    assert_trace_invariants(simulate(cooler, rail), PROFILE)
    assert_deterministic(lambda: simulate(cooler, rail))


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


@pytest.mark.parametrize("cooler,rail", SETTINGS)
def test_the_ledger_closes_on_every_step(cooler, rail):
    for s in simulate(cooler, rail):
        assert s.dc_watts == pytest.approx(s.cpu_watts + s.gpu_watts + s.rest_watts)
        assert s.headroom_watts == pytest.approx(360 - s.dc_watts)
        assert s.over_budget_watts == 0
        assert s.wall_watts >= s.dc_watts
        assert s.slot_headroom_watts >= 0 and s.gpu_watts <= SLOT_LIMIT_W
        assert s.primary_rail_amps <= 18 and s.second_rail_amps <= 18
        assert s.unsupported_configurations == 0


def test_the_model_refuses_an_over_budget_state():
    state = at("peak").model_dump()
    state["over_budget_watts"] = 50
    with pytest.raises(ValidationError):
        BudgetState(**state)


def test_one_18_amp_rail_holds_the_turbo_at_194_watts():
    assert rail_cap_w("one-rail") == pytest.approx(min(250, 18 * 12 * 0.90)) == pytest.approx(194.4)
    assert rail_cap_w("two-rail") == pytest.approx(388.8)


def test_the_tower_allowance_puts_the_uncapped_build_at_410_watts():
    row = build_row("ultra9-285k", "125", "rtx-pro-4000-sff")
    assert row.peak_dc_watts == 250 + 70 + REST_W == 410


def test_the_binding_word_changes_with_the_settings():
    assert at("peak").cpu_binding == "rail"
    assert at("prepare").cpu_binding == "rail"
    assert at("peak", rail="two-rail").cpu_binding == "total"
    assert at("peak", rail="two-rail").cpu_watts == 200
    assert at("prepare", rail="two-rail").cpu_binding == "turbo"
    assert at("sustained").cpu_binding == "cooler"
    assert at("sustained").cpu_watts == 125
    assert at("sustained", cooler="65").cpu_binding == "cooler"
    assert at("sustained", cooler="65").cpu_watts == 65
    assert at("idle").cpu_binding == "none"


def test_the_default_peak():
    s = at("peak")
    assert (s.cpu_watts, s.gpu_watts, s.rest_watts) == (194.4, 70, 90)
    assert s.dc_watts == pytest.approx(354.4)
    assert s.headroom_watts == pytest.approx(5.6)
    assert s.primary_rail_amps == 18.0 and s.second_rail_amps == 0


def test_two_rails_share_the_current():
    assert rail_amps(200, "two-rail") == (9.3, 9.3)


def test_with_the_regulator_loss_counted_on_top_the_total_would_bind_first():
    """Why the 90 W is read as including the regulator's losses: on top of it
    the supply would owe 194.4 / 0.9 + 70 + 90 = 376 W."""
    assert 194.4 / 0.9 + 70 + 90 == pytest.approx(376)
    assert 376 > PSUS["psu-360"].rating_w


def test_unsupported_configurations_is_zero_over_every_offered_build():
    rows = all_builds()
    assert len(rows) == len(CPUS) * len(COOLERS) * len(GPUS) == 90
    assert unsupported_count(rows) == 0 == build_summary().unsupported
    assert all(r.gpu_watts <= SLOT_LIMIT_W for r in rows)


def test_the_counter_is_computed_not_typed():
    tall = build_row("ultra9-285k", "125", "rtx-pro-4000-sff").model_copy(update={"gpu_watts": 145})
    assert unsupported_count([tall]) == 1


def test_open_builds_say_why():
    rows = {(r.cpu_id, r.cooler_watts, r.gpu_id): r for r in all_builds()}
    closed = rows[("ultra7-265", 65, "rtx-pro-2000")]
    assert closed.open_reasons == []
    assert len(rows[("ultra9-285k", 65, "rtx-pro-2000")].open_reasons) == 3
    unknown = rows[("ultra5-235a", 65, "rtx-a400")]
    assert unknown.peak_dc_watts is None and unknown.open_reasons
    assert 0 < build_summary().open < build_summary().offered


def test_a_non_k_part_is_held_at_its_base_power():
    assert sustained(CPUS["ultra9-285"], COOLERS["125"], "one-rail", 70, 90) == (65, "base")
    assert burst(CPUS["ultra9-285"], "one-rail", 70, 90) == (182, "turbo")


def test_every_lit_cooler_is_the_one_fitted():
    for cooler in COOLERS:
        lit = {r for s in simulate(cooler) for r in s.active_regions}
        assert f"cooler-{cooler}" in lit
        assert f"cooler-{'65' if cooler == '125' else '125'}" not in lit


def test_the_longest_stage_is_the_sustained_one():
    trace = simulate()
    assert max(trace, key=lambda s: s.cycle_cost).phase == "sustained"


def test_the_endpoint_takes_both_settings():
    from fastapi.testclient import TestClient

    from app.main import app as api

    client = TestClient(api)
    body = client.get("/api/budget?cooler=65&rail=two-rail").json()
    assert (body["cooler"], body["rail"]) == ("65", "two-rail")
    assert body["trace"][8]["cpuWatts"] == 65
    assert body["summary"] == {"offered": 90, "unsupported": 0, "open": build_summary().open}
    assert len(body["matrix"]) == 18
    assert client.get("/api/budget?cooler=240").status_code == 422


# --- the manual's 260 W unit (TI-016) ----------------------------------------


def test_on_260_no_step_passes_the_rating_and_no_rail_passes_its_limit():
    for cooler, rail in SETTINGS:
        for s in simulate(cooler, rail, "260"):
            assert s.psu_rating_watts == 260
            assert s.dc_watts <= 260 and s.over_budget_watts == 0
            assert s.headroom_watts == pytest.approx(260 - s.dc_watts)
            assert s.primary_rail_amps <= 18 and s.second_rail_amps <= 16
            assert "rail-12vc" not in s.active_regions
        assert_trace_invariants(simulate(cooler, rail, "260"), PROFILE)


@pytest.mark.parametrize("cpu_id", CPUS)
@pytest.mark.parametrize("gpu_id", GPUS)
def test_on_260_every_offered_processor_and_card_fits(cpu_id, gpu_id):
    cpu, gpu = CPUS[cpu_id], GPUS[gpu_id]
    for cooler, rail in SETTINGS:
        held, _ = sustained(cpu, COOLERS[cooler], rail, gpu.board_w, REST_W, "260")
        # The 235A has no turbo figure; the total ceiling stands in for it.
        fast = (total_cap_w(gpu.board_w, REST_W, "260") if cpu.turbo_w is None
                else burst(cpu, rail, gpu.board_w, REST_W, "260")[0])
        for watts in (held, fast):
            assert watts + gpu.board_w + REST_W <= 260
            assert max(rail_amps(watts, rail)) <= 18


def test_the_285k_on_260_is_held_at_100_watts_by_the_total():
    for phase in ("peak", "sustained"):
        s = next(x for x in simulate("125", "one-rail", "260") if x.phase == phase)
        assert (s.cpu_watts, s.cpu_binding, s.dc_watts) == (100, "total", 260)
    assert rail_cap_w("one-rail", "260") == pytest.approx(194.4)
    assert rail_cap_w("two-rail", "260") == pytest.approx(345.6)


def test_on_260_a_65_watt_part_keeps_base_power_and_loses_turbo():
    cpu = CPUS["ultra9-285"]
    assert burst(cpu, "one-rail", 70, REST_W, "260") == (100, "total")
    assert sustained(cpu, COOLERS["125"], "one-rail", 70, REST_W, "260") == (65, "base")


def test_on_260_the_card_table_and_the_allowance_sweep():
    unit = supply_unit("260")
    assert supply_unit("360") is None
    assert {c.gpu_watts: c.cpu_watts for c in unit.cards} == {50: 120, 55: 115, 70: 100}
    assert [(a.rest_watts, a.cpu_watts, a.assumed) for a in unit.allowance] == [
        (70, 120, False), (90, 100, True), (110, 80, False)]
    assert "not on the US configurator" in unit.note


def test_on_260_the_matrix_names_the_total():
    rows = all_builds("260")
    assert len(rows) == 90 and unsupported_count(rows) == 0
    row = build_row("ultra9-285k", "125", "rtx-pro-4000-sff", "260")
    assert "the peak sum passes 260 W unless the processor is capped" in row.open_reasons
    assert row.sustained_cpu_watts == 100


def test_the_bronze_curve_is_the_certified_points():
    for load, eta in ((0.2, 0.82), (0.5, 0.85), (1.0, 0.82)):
        assert efficiency(load, "260") == pytest.approx(eta)
    assert efficiency(0.5) == pytest.approx(0.92)


def test_the_supply_setting_leaves_the_360_answers_alone():
    from fastapi.testclient import TestClient

    from app.main import app as api

    client = TestClient(api)
    for path in ("/api/budget?cooler=125&rail=one-rail", "/api/turbo?level=3"):
        joiner = "&" if "?" in path else "?"
        assert client.get(path).content == client.get(f"{path}{joiner}supply=360").content
    assert "supplyUnit" not in client.get("/api/budget").json()
    small = client.get("/api/budget?supply=260").json()
    assert small["supplyUnit"]["ratingWatts"] == 260
    assert "260 W rating" in str(small["viz"]) and "360 W" not in str(small["viz"])
    for level in (1, 5):
        assert client.get(f"/api/budget?supply=260&level={level}").status_code == 200
    assert client.get("/api/budget?supply=500").status_code == 422


def test_both_curves_read_the_80_plus_table_and_keep_their_points():
    """DCI-275: built from twinkit's table, the same six points as typed before."""
    from twinkit import eightyplus

    from app.engine import _BRONZE_CURVE, _CURVE

    assert _CURVE == ((0.00, 0.70), (0.05, 0.78), (0.10, 0.85), (0.20, 0.90), (0.50, 0.92), (1.00, 0.89))
    assert _BRONZE_CURVE == ((0.00, 0.62), (0.05, 0.70), (0.10, 0.77), (0.20, 0.82), (0.50, 0.85),
                             (1.00, 0.82))
    eightyplus.assert_supply_curve_certified(_CURVE, "platinum", "115v-internal")
    eightyplus.assert_supply_curve_certified(_BRONZE_CURVE, "bronze", "115v-internal")
