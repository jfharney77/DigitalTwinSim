"""DCI-143: the aging model, the years-of-hud scenario and the session's new
fields. Pins the spec's table and checks the properties it lists."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import aging
from app.engine import ZONES, HUD_ZONE, simulate
from app.main import app
from app.years import HOURS_PER_YEAR, aging_response, hud_dates, years_of_hud
from twinkit.testing import assert_engine_is_pure


def test_calibration_point():
    assert aging.life_hours(300) == pytest.approx(10_000, rel=1e-9)


@pytest.mark.parametrize(
    "nits,hours", [(60, 154_000), (250, 13_600), (550, 3_570), (1300, 830)]
)
def test_table_rows_at_n_17(nits, hours):
    assert aging.life_hours(nits) == pytest.approx(hours, rel=0.01)


@pytest.mark.parametrize("n", [1.5, 1.7, 1.9])
def test_hud_to_scene_ratio_is_the_power_law(n):
    p = aging.with_params(n=n)
    ratio = aging.life_hours(60, None, p) / aging.life_hours(250, None, p)
    assert ratio == pytest.approx((250 / 60) ** n, rel=1e-9)
    # Far larger than the linear ledger's 4.2 across the range.
    assert ratio > 2 * (250 / 60)


def test_life_scales_exactly_as_l_to_minus_n():
    for L1, L2 in [(60, 600), (100, 1300), (250, 300)]:
        assert aging.life_hours(L1) / aging.life_hours(L2) == pytest.approx((L2 / L1) ** 1.7, rel=1e-9)


def test_compensation_cost_temperature_and_tandem():
    assert aging.compensation_cost() == pytest.approx(0.864, abs=0.001)
    assert 1 / aging.arrhenius(45) == pytest.approx(0.79, abs=0.005)
    assert aging.tandem_factor() == pytest.approx(2 ** 1.7)


def test_post_limit_hours_at_250_nits():
    assert aging.post_limit_hours(250) == pytest.approx(3_141, abs=5)
    assert aging.post_limit_hours(250) / 4 == pytest.approx(785, abs=2)


def test_step_properties():
    p = aging.DEFAULT
    z = aging.zone_age(0.0)
    prev = z
    for _ in range(60):
        z = aging.step(z, 250, 300, 40)
        assert z.damage >= prev.damage
        assert 0 < z.efficiency <= 1
        assert 1 <= z.drive <= 1 + p.headroom + 1e-12
        assert 0 <= z.headroom_left <= 1
        if z.drive < 1 + p.headroom - 1e-9:
            assert z.deficit == 0
        prev = z
    # A dark zone does not age.
    assert aging.step(z, 0, 1000, 40) == aging.zone_age(z.damage)


def test_integrator_meets_the_closed_form():
    z = aging.step(aging.zone_age(0.0), 250, aging.life_hours(250), 40)
    assert z.damage == pytest.approx(aging.d_limit(), rel=1e-4)
    z = aging.step(aging.zone_age(0.0), 250, aging.hours_to_visible(250), 40)
    assert z.deficit == pytest.approx(0.02, rel=1e-3)
    # Splitting the time does not change the answer (one state variable).
    a = aging.step(aging.zone_age(0.0), 250, 8000, 40)
    b = aging.step(aging.step(aging.zone_age(0.0), 250, 3000, 40), 250, 5000, 40)
    assert a.damage == pytest.approx(b.damage, rel=1e-6)


def test_years_of_hud():
    steps = years_of_hud()
    d = hud_dates()
    limit = next(s for s in steps if s.event == "limit")
    visible = next(s for s in steps if s.event == "visible")
    # The HUD zone reaches its limit before any other zone.
    assert limit.zone_headroom_left[HUD_ZONE] <= 1e-4
    assert all(limit.zone_headroom_left[z] > 0.5 for z in ZONES if z != HUD_ZONE)
    assert {s.first_limit_zone for s in steps if s.first_limit_zone} == {HUD_ZONE}
    # Visible comes after the limit by the closed form's post-limit time.
    gap_h = (visible.years - limit.years) * HOURS_PER_YEAR
    assert gap_h == pytest.approx(aging.post_limit_hours(250), rel=1e-3)
    assert visible.zone_deficit[HUD_ZONE] == pytest.approx(0.02, rel=1e-3)
    assert not any(s.visible_burn_in for s in steps if s.years < visible.years)
    assert visible.visible_burn_in
    assert limit.years == pytest.approx(9.3, abs=0.05)
    assert d["scene_limit_h"] / HOURS_PER_YEAR == pytest.approx(106, abs=1)


def test_session_unchanged_and_never_visibly_burned():
    trace = simulate()
    assert not any(s.visible_burn_in for s in trace)
    hud = next(s for s in trace if s.phase == "hud")
    # The old ledger's numbers (DCI-143 "Current state").
    assert hud.zone_wear[HUD_ZONE] == pytest.approx(862.7, abs=0.05)
    assert hud.uncompensated_spread == pytest.approx(627.7, abs=0.05)
    assert hud.lead_zone == HUD_ZONE
    assert hud.years_to_limit == pytest.approx(9.34, abs=0.01)
    for s in trace:
        assert all(0 < v <= 1 for v in s.zone_headroom_left.values())


def test_every_constant_is_an_estimate_with_a_range():
    for name, prm in aging.PARAMS.items():
        assert "estimate" in prm.source or "illustrative" in prm.source, name
        assert prm.low <= prm.value <= prm.high, name


def test_sweep_keeps_the_lesson():
    r = aging_response()
    for row in r.sweep:
        assert row.hud_scene_ratio > 2 * r.linear_hud_scene_ratio
        assert row.hud_years_to_visible > row.hud_years_to_limit
    # Only n moves the limit date (the calibration pins the rest).
    by = {(x.param, x.value): x for x in r.sweep}
    assert by[("beta", 0.5)].hud_years_to_limit == by[("beta", 0.7)].hud_years_to_limit
    assert by[("n", 1.5)].hud_years_to_limit != by[("n", 1.9)].hud_years_to_limit


def test_route_copy_is_leveled_and_labelled():
    client = TestClient(app)
    for level in (1, 3, 5):
        body = client.get(f"/api/aging?level={level}").json()
        assert "estimate" in body["summary"].lower()
        assert body["hudSceneRatio"] == 11.31


def test_aging_modules_are_pure():
    import app.years as years

    assert_engine_is_pure(aging)
    assert_engine_is_pure(years)
