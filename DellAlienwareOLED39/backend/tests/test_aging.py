"""DCI-143: the aging model, the years-of-hud scenario and the session's new
fields. Pins the spec's table and checks the properties it lists."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import aging
from app.engine import ZONES, HUD_ZONE, simulate
from app.main import app
from app.years import (
    HOURS_PER_MONTH,
    HOURS_PER_YEAR,
    aging_response,
    hud_dates,
    power_curve,
    power_strip,
    sooner_ratio_min,
    sooner_ratios,
    uncompensated_dates,
    years_of_hud,
)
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


# --- TI-008: the power cut after each session -------------------------------


@pytest.mark.parametrize("damage", [1e-30, 1e-12, 1e-6, 0.001, 0.0376, 1.0])
def test_uncompensated_deficit_is_above_zero_for_any_damage(damage):
    z = aging.zone_age(damage, compensated=False)
    assert z.deficit > 0
    assert z.drive == 1
    assert aging.zone_age(0.0, compensated=False).deficit == 0


def test_integrator_and_closed_form_agree_on_the_uncompensated_date():
    p = aging.DEFAULT
    for shift, c in [(False, 0.02), (True, 0.03)]:
        # Walk in days until the deficit passes the threshold.
        z, hours = aging.zone_age(0.0, compensated=False), 0.0
        while z.deficit < c:
            z = aging.step(z, 250, 4, 40, compensated=False)
            hours += 4
        assert hours == pytest.approx(
            aging.uncompensated_hours_to_visible(250, 40, p, shift), rel=0.01
        )


def test_the_spec_table():
    on, off = hud_dates(), uncompensated_dates()
    assert off["visible_h"] / HOURS_PER_YEAR == pytest.approx(0.43, abs=0.005)
    assert off["visible_shift_h"] / HOURS_PER_YEAR == pytest.approx(0.85, abs=0.005)
    assert on["visible_h"] / HOURS_PER_YEAR == pytest.approx(11.5, abs=0.05)
    assert on["visible_shift_h"] / HOURS_PER_YEAR == pytest.approx(12.7, abs=0.05)


def test_restoring_compensation_removes_the_outline_and_keeps_the_damage():
    worn = aging.step(aging.zone_age(0.0), 250, 12 * HOURS_PER_MONTH, 40, compensated=False)
    assert worn.damage < aging.d_limit() and worn.deficit > 0.02
    back = aging.step(worn, 250, 0, 40, compensated=True)
    assert back.deficit == 0
    assert back.damage == worn.damage
    assert back.drive > 1


@pytest.mark.parametrize(
    "name", ["beta", "n", "headroom", "ea_ev", "visible_deficit", "shift_threshold_factor"]
)
def test_uncompensated_is_earlier_across_every_sweep_range(name):
    prm = aging.PARAMS[name]
    for v in (prm.low, prm.value, prm.high):
        plain, shifted = sooner_ratios(aging.with_params(**{name: v}))
        assert plain > 1 and shifted > 1


def test_the_copy_quotes_the_computed_ratios():
    plain, shifted = sooner_ratios()
    assert (round(plain, 1), round(shifted, 1)) == (26.7, 14.8)
    assert plain > 10 and shifted > 10
    assert round(sooner_ratio_min(), 1) == 8.5


def test_power_strip_scenario():
    steps = power_strip()
    months = [s for s in steps if s.event == "month"]
    assert [round(s.months) for s in months] == list(range(1, 13))
    assert [s.step for s in steps] == list(range(len(steps)))
    seen = next(s for s in steps if s.event == "visible")
    assert seen.months == pytest.approx(5.2, abs=0.05)
    assert not any(s.visible_burn_in for s in steps[: seen.step])
    assert seen.visible_burn_in and seen.zone_drive[HUD_ZONE] == 1
    last, before = steps[-1], steps[-2]
    assert last.event == "restored" and last.compensated
    assert not any(s.compensated for s in steps[:-1])
    assert last.zone_damage == before.zone_damage
    assert set(last.zone_deficit.values()) == {0.0}
    assert not last.visible_burn_in and before.visible_burn_in


def test_power_curve_is_one_time_axis_both_ways():
    curve = power_curve()
    years = [c.years for c in curve]
    assert years == sorted(years) and years[0] == 0 and years[-1] == 13
    for c in curve:
        assert c.deficit_uncompensated >= c.deficit_compensated


def test_power_strip_copy_is_leveled_and_conditional():
    client = TestClient(app)
    texts = []
    for level in (1, 3, 5):
        strip = client.get(f"/api/aging?level={level}").json()["powerStrip"]
        assert "never" in strip["title"]
        texts.append((strip["summary"], strip["dellBehaviour"]))
    assert len(set(texts)) == 3
    assert "estimate" in texts[1][0].lower() and "upper bound" in texts[1][0]
