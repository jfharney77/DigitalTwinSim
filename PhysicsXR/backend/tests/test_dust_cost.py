"""DCI-071: what the dust costs, as two fields on every tick."""

from __future__ import annotations

import pytest

from app.constants import value as C
from app.engine import FAN_CEILING_PCT, clean_filter_fan_power, simulate
from app.models import Environment, Scenario, SimEvent
from app.presets import CELL_SITE, FULL, GUIDED_SCENARIOS, RAN


def run(**env):
    events = env.pop("events", [])
    duration = env.pop("duration_s", 600)
    scenario = Scenario(config=CELL_SITE, workload=RAN, environment=Environment(**env),
                        duration_s=duration, events=events)
    return simulate(scenario)[0]


def test_the_specs_worked_check():
    """Four SSDs (p0 = 0.02), 30% fouling, 60% rpm: rpm0 = 60 x 0.68 / 0.98 =
    41.6%; 15.6 W dirty, 5.2 W clean, 10.4 W of dust, two thirds of the bill."""
    p0 = 4 * C("drive_airflow_penalty")
    assert p0 == pytest.approx(0.02)
    dirty = 4 * C("fan_pmax_w") * 0.6 ** 3
    clean = clean_filter_fan_power(60, 4, p0, 0.30, C("fan_floor_pct"), C("fan_pmax_w"))
    assert round(dirty, 1) == 15.6 and round(clean, 1) == 5.2
    assert round(dirty - clean, 1) == 10.4
    assert (dirty - clean) / dirty == pytest.approx(2 / 3, abs=0.01)


def test_the_helper_at_its_edges():
    pmax, floor = C("fan_pmax_w"), C("fan_floor_pct")
    assert clean_filter_fan_power(60, 4, 0.02, 0.0, floor, pmax) == 4 * pmax * 0.6 ** 3
    # A clean filter never needs less than the fan floor.
    assert clean_filter_fan_power(20, 4, 0.02, 0.5, floor, pmax) == 4 * pmax * (floor / 100) ** 3
    assert clean_filter_fan_power(60, 0, 0.02, 0.3, floor, pmax) == 0
    for fouling in (0.0, 0.1, 0.3, 0.5):
        assert clean_filter_fan_power(80, 4, 0.01, fouling, floor, pmax) <= 4 * pmax * 0.8 ** 3


def test_clean_is_never_above_actual_and_equal_with_no_dust():
    for trace in (run(dust="moderate", filter_months=12), run(dust="heavy", filter_months=6, inlet_c=40)):
        assert all(s.fan_power_clean_w <= s.fan_power_w for s in trace)
        assert any(s.fan_power_clean_w < s.fan_power_w for s in trace)
    clean = run(dust="moderate", filter_months=0)
    assert all(s.fouling_pct == 0 and s.fan_power_clean_w == s.fan_power_w for s in clean)


def test_the_default_cell_site_with_a_years_moderate_dust():
    trace = run(dust="moderate", filter_months=12)
    last = trace[-1]
    assert last.fouling_pct == 30.0
    saving = last.fan_power_w - last.fan_power_clean_w
    assert saving > 1.0, "a year of moderate dust is a visible share of the fan bill"
    assert not last.fan_ceiling


def test_changing_the_filter_clears_the_dust_watts_on_the_next_tick():
    trace = run(dust="moderate", filter_months=12,
                events=[SimEvent(at_s=300, action="clean-filter")])
    assert trace[299].fan_power_w > trace[299].fan_power_clean_w
    for s in trace[300:]:
        assert s.fouling_pct == 0 and s.fan_power_clean_w == s.fan_power_w


def test_the_ceiling_flag_is_true_only_at_the_rpm_cap():
    g = next(g for g in GUIDED_SCENARIOS if g.id == "filter-nobody-changed")
    trace = simulate(g.scenario)[0]
    capped = [s for s in trace if s.fan_ceiling]
    assert capped, "the filter nobody changed pins the fans"
    full = lambda s: s.alive_fans * C("fan_pmax_w")
    for s in trace:
        at_cap = s.powered_on and s.fan_power_w >= full(s) * (FAN_CEILING_PCT / 100) ** 3 - 0.06
        if s.fan_ceiling:
            assert at_cap, s.t
        elif s.powered_on:
            assert s.fan_power_w < full(s) * (FAN_CEILING_PCT / 100) ** 3 + 0.06, s.t
    cool = run(dust="clean", filter_months=0, inlet_c=10)
    assert not any(s.fan_ceiling for s in cool)


def test_a_dark_sled_has_no_fan_bill_to_split():
    trace = simulate(Scenario(config=CELL_SITE, workload=FULL, duration_s=60,
                              events=[SimEvent(at_s=10, action="kill-psu")]))[0]
    dark = [s for s in trace if not s.powered_on]
    assert dark and all(s.fan_power_clean_w == 0 and not s.fan_ceiling for s in dark)


def test_the_dust_watts_are_not_in_the_power_balance():
    for s in run(dust="heavy", filter_months=6):
        parts = (s.cpu_power_w + s.accel_power_w + s.gpu_power_w + s.dimm_power_w
                 + s.drive_power_w + s.io_power_w + s.platform_power_w + s.fan_power_w)
        assert abs(parts - s.dc_power_w) <= 0.5
