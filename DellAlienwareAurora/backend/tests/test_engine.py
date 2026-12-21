"""Full-trace invariants for the Aurora power-budget engine: assert over the
whole simulate() trace, no HTTP layer. The catalog item's worked numbers are
pinned here beside what the engine computes."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from twinkit import eightyplus
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

import app.engine
from app.anatomy import ANATOMY
from app.engine import (
    BUILDS_WITHOUT_A_LISTED_SUPPLY,
    CARDS_WITHOUT_A_LISTED_SUPPLY,
    CPU_GAMING_W,
    CPU_MAX_TURBO_W,
    GPU_REQUIRED_SYSTEM_W,
    GPU_TGP_W,
    LISTED_BUILDS,
    PAIRINGS,
    PSU_RATED_W,
    REST_PARTS,
    REST_W,
    SUPPLY_CURVE,
    VRM_EFFICIENCY,
    budget,
    builds,
    cpu_rail,
    curve,
    efficiency,
    sensitivity,
    simulate,
)
from app.models import BudgetState

PHASE_ORDER = [
    "off", "standby", "post", "desktop", "game-load", "cpu-burst", "both-limits", "done",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)


def _at(phase: str) -> BudgetState:
    return next(s for s in simulate() if s.phase == phase)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)


def test_deterministic():
    assert_deterministic(simulate)


def test_engine_is_pure():
    assert_engine_is_pure(app.engine)


def test_the_budget_closes_exactly_on_every_step():
    """The one idea as arithmetic, in whole watts."""
    for s in simulate():
        assert s.cpu_rail_watts + s.gpu_watts + s.rest_watts == s.dc_load_watts, s.step
        assert s.dc_load_watts + s.headroom_watts == s.psu_rated_watts == PSU_RATED_W == 500, s.step
        assert s.cpu_package_watts + s.vrm_loss_watts == s.cpu_rail_watts, s.step
        for value in (s.cpu_rail_watts, s.gpu_watts, s.rest_watts, s.dc_load_watts, s.headroom_watts):
            assert isinstance(value, int)


def test_headroom_is_never_negative_on_the_shipped_build():
    for s in simulate():
        assert s.headroom_watts >= 0 and s.over_budget_watts == 0, s.step
    assert min(s.headroom_watts for s in simulate()) == _at("both-limits").headroom_watts == 78


def test_the_over_budget_counter_cannot_be_served_above_zero():
    state = simulate()[0]
    with pytest.raises(ValidationError):
        BudgetState(**{**state.model_dump(), "over_budget_watts": 1})


def test_the_rail_is_the_package_over_the_regulator_efficiency():
    for s in simulate():
        assert s.cpu_rail_watts == round(s.cpu_package_watts / VRM_EFFICIENCY), s.step
    assert cpu_rail(CPU_MAX_TURBO_W) == 202 and cpu_rail(CPU_GAMING_W) == 100


def test_wall_watts_follow_the_platinum_minimum():
    """wall = dc / eta to the tenth of a watt it is kept to, and the heat is
    exactly the difference."""
    for s in simulate():
        eta = efficiency(s.dc_load_watts)
        assert s.efficiency_percent == round(eta * 100, 2), s.step
        assert s.wall_watts == pytest.approx(s.dc_load_watts / eta, abs=0.05), s.step
        assert round(s.wall_watts * 10) - s.dc_load_watts * 10 == round(s.supply_heat_watts * 10), s.step
        assert s.load_percent == round(s.dc_load_watts / PSU_RATED_W * 100, 1)


def test_the_curve_is_the_80_plus_platinum_row():
    pts = eightyplus.points(SUPPLY_CURVE)
    eightyplus.assert_supply_curve_certified(pts, "platinum", "115v-internal")
    assert [(p.load_percent, p.efficiency_percent) for p in curve() if p.certified] == [
        (20.0, 90.0), (50.0, 92.0), (100.0, 89.0)]
    assert [p.load_percent for p in curve() if not p.certified] == [0.0]
    assert SUPPLY_CURVE.light_load_estimated and "estimate" in SUPPLY_CURVE.light_load_source


def test_the_catalog_items_worked_rows_are_reproduced():
    """DCI-332's table: gaming 100 + 180 + 40 = 320 W, 64 %, 91.2 %, 351 W,
    31 W; both limits 202 + 180 + 40 = 422 W, 84 %, 89.9 %, 469 W, 47 W."""
    g = _at("game-load")
    assert (g.cpu_rail_watts, g.gpu_watts, g.rest_watts, g.dc_load_watts) == (100, 180, 40, 320)
    assert (round(g.load_percent), round(g.efficiency_percent, 1)) == (64, 91.2)
    assert (round(g.wall_watts), round(g.supply_heat_watts)) == (351, 31)
    b = _at("both-limits")
    assert (b.cpu_rail_watts, b.gpu_watts, b.rest_watts, b.dc_load_watts) == (202, 180, 40, 422)
    assert (round(b.load_percent), round(b.efficiency_percent, 1)) == (84, 89.9)
    assert (round(b.wall_watts), round(b.supply_heat_watts), b.headroom_watts) == (469, 47, 78)
    assert GPU_REQUIRED_SYSTEM_W - b.dc_load_watts == 178
    assert b.label == "Both at their limits: 422 W of the 500"


def test_the_rest_is_the_sum_of_its_named_parts():
    assert REST_W == sum(REST_PARTS.values()) == 40
    assert len(REST_PARTS) == 5
    assert max(s.rest_watts for s in simulate()) == REST_W


def test_published_limits_are_never_exceeded():
    for s in simulate():
        assert s.cpu_package_watts <= CPU_MAX_TURBO_W and s.gpu_watts <= GPU_TGP_W
    assert _at("both-limits").cpu_package_watts == CPU_MAX_TURBO_W == 182
    assert _at("both-limits").gpu_watts == _at("game-load").gpu_watts == GPU_TGP_W == 180
    assert _at("cpu-burst").cpu_package_watts == CPU_MAX_TURBO_W


def test_the_processor_at_its_limit_costs_the_supply_more_than_the_card():
    """A sentence the cpu-burst step and the catalog both make."""
    assert cpu_rail(CPU_MAX_TURBO_W) > GPU_TGP_W


def test_the_rtx_5080_build_is_over_a_500_watt_supply():
    rows = {b.id: b for b in builds()}
    big = rows["265f-5080"]
    assert (big.dc_load_watts, big.fits_supply, big.headroom_on_supply_watts) == (602, False, -102)
    assert big.listed_supply_watts is None
    assert rows["285k-5080"].dc_load_watts == 678 and not rows["285k-5080"].fits_supply
    mid = rows["265f-5070"]
    assert (mid.dc_load_watts, mid.fits_supply, mid.headroom_on_supply_watts) == (492, True, 8)
    assert mid.listed_supply_watts is None
    base = rows["265f-5060ti"]
    assert base.built and base.listed_supply_watts == 500 and base.dc_load_watts == 422
    assert base.nvidia_margin_watts == 178
    assert [b.built for b in builds()].count(True) == 1


def test_the_builds_without_a_listed_supply_are_counted_not_modelled():
    """The catalog item counted two (the RTX 5070 and RTX 5080 builds). The
    page read on 2026-12-19 lists six builds: four on those two cards."""
    assert sum(p.listed_builds for p in PAIRINGS) == LISTED_BUILDS == 6
    assert CARDS_WITHOUT_A_LISTED_SUPPLY == 2          # the catalog item's figure
    assert BUILDS_WITHOUT_A_LISTED_SUPPLY == 4         # the page as read
    assert {s.builds_without_a_listed_supply for s in simulate()} == {4}
    # Not modelled: the trace never draws more than the 5060 Ti's 180 W.
    assert max(s.gpu_watts for s in simulate()) == 180


def test_build_rows_are_the_budget_function():
    for p, row in zip(PAIRINGS, builds()):
        b = budget(p.cpu_max_w, p.card_w, REST_W)
        assert row.dc_load_watts == b.dc_load_w == row.cpu_rail_watts + row.card_watts + row.rest_watts
        assert row.headroom_on_supply_watts == PSU_RATED_W - row.dc_load_watts
        assert row.fits_supply == (row.dc_load_watts <= PSU_RATED_W)
        assert row.percent_of_supply == round(row.dc_load_watts / 5, 1)


def test_the_headroom_survives_the_estimates_range():
    cells = {(c.vrm_efficiency_percent, c.rest_watts): c for c in sensitivity()}
    assert len(cells) == 9
    assert cells[(90, 40)].headroom_watts == 78
    assert cells[(85, 60)].headroom_watts == 46 and cells[(95, 30)].headroom_watts == 98
    assert all(c.headroom_watts > 0 for c in cells.values())
    for c in cells.values():
        assert c.dc_load_watts + c.headroom_watts == 500


def test_budget_flags_a_load_over_the_rating():
    b = budget(CPU_MAX_TURBO_W, 360, REST_W)
    assert b.over_w == 102 and b.headroom_w == -102


def test_the_long_stage_is_the_game():
    trace = simulate()
    longest = max(trace, key=lambda s: s.cycle_cost)
    assert longest.phase == "game-load"


def test_the_descriptions_quote_the_engines_numbers():
    b = _at("both-limits")
    assert "422" in b.description and "78" in b.description and "178" in b.description
    assert "602" in _at("done").description and "492" in _at("done").description
