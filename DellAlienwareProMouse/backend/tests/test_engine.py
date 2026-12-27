"""Full-trace invariants for the mouse engine: assert over the whole
simulate() trace at every rate, no HTTP layer. The test names state the
claims.

The numbers on a state come from app/mouse.py, so every test here rebuilds
the quantity it checks by another route: from the rate alone, or from Dell's
two run times.
"""

from __future__ import annotations

import hashlib
import json

import pytest

from app import mouse
from app.anatomy import ANATOMY
from app.engine import (
    DEFAULT_RATE_HZ,
    MOTION_DPI,
    MOTION_SPEED_IPS,
    SCENARIO_RATES,
    figures,
    motion_table,
    rate_rows,
    simulate,
    simulate_scenario,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

WIRELESS = ["idle", "press", "switch", "sample", "report", "dongle", "host"]
WIRED = ["idle", "press", "switch", "sample", "report", "cable", "host"]


def _profile(phases):
    # The clock holds still until the report step: the twin adds no time for
    # the switch or the sensor, because Dell publishes none.
    return TraceProfile(
        phases=phases, anatomy=ANATOMY, clock="click_age_ms", strict_clock=False,
    )


TRACE = simulate()
BY_PHASE = {s.phase: s for s in TRACE}
ALL = {rate: simulate(rate_hz=rate) for rate in mouse.RATES_HZ}


def test_trace_invariants():
    assert_trace_invariants(simulate(), _profile(WIRELESS))
    assert_deterministic(simulate)


@pytest.mark.parametrize("scenario", sorted(SCENARIO_RATES))
def test_every_scenario_trace_holds_the_same_invariants(scenario):
    trace = simulate_scenario(scenario)
    wired = SCENARIO_RATES[scenario] > mouse.MAX_WIRELESS_HZ
    assert_trace_invariants(trace, _profile(WIRED if wired else WIRELESS))
    assert_deterministic(lambda: simulate_scenario(scenario))


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def _digest(trace) -> str:
    rows = []
    for s in trace:
        d = s.model_dump(by_alias=True)
        d.pop("description")
        d.pop("label")
        rows.append({k: round(v, 9) if isinstance(v, float) else v for k, v in d.items()})
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def test_the_default_trace_is_pinned():
    """Every number and id of the default trace, as a digest. Prose is left
    out so a copy edit does not move it."""
    assert _digest(simulate()) == PINNED, _digest(simulate())


PINNED = "3e17b453b6dc04864defe70c060a8b4e8afdd44a287e94a52db6f5fcf1690db5"


def test_the_default_is_dells_headline_wireless_rate_at_the_sensors_ceilings():
    assert DEFAULT_RATE_HZ == 4000
    for s in TRACE:
        assert (s.rate_hz, s.link, s.dpi, s.speed_ips) == (4000, "wireless", 26_000, 650.0)
        assert s.rate_on_dells_page and s.wireless_offered
    assert simulate(rate_hz=4000) == simulate()
    assert 4000 not in SCENARIO_RATES.values()
    assert sorted([*SCENARIO_RATES.values(), DEFAULT_RATE_HZ]) == sorted(mouse.RATES_HZ)


# --- the wait --------------------------------------------------------------------


@pytest.mark.parametrize("rate", mouse.RATES_HZ)
def test_the_average_wait_is_half_the_interval_on_every_step(rate):
    for s in ALL[rate]:
        assert s.interval_ms == 1000 / rate
        assert s.wait_ms == s.interval_ms / 2
        assert s.worst_wait_ms == s.interval_ms


def test_at_4khz_the_worst_wait_is_dells_quarter_millisecond_and_the_average_is_half():
    s = BY_PHASE["report"]
    assert s.dell_response_ms == 0.25 == s.worst_wait_ms
    assert s.wait_ms == 0.125
    assert s.wait_saved_ms == 0.375
    assert "\"4KHz wireless - 0.25ms response times\"" in s.description
    assert "worst case" in s.description and "0.125 ms" in s.description


def test_at_8khz_wired_dells_eighth_of_a_millisecond_is_again_the_interval():
    s = next(x for x in ALL[8000] if x.phase == "report")
    assert s.dell_response_ms == 0.125 == s.worst_wait_ms
    assert s.wait_ms == 0.0625
    assert "\"8KHz wired - 0.125ms response times\"" in s.description


def test_rates_dell_gives_no_response_time_for_carry_none():
    for rate in (125, 500, 1000, 2000):
        assert all(s.dell_response_ms is None for s in ALL[rate])


@pytest.mark.parametrize("rate", mouse.RATES_HZ)
def test_the_press_ages_by_the_average_wait_and_by_nothing_else(rate):
    """No time is added for the switch, the sensor, the radio or the port."""
    ages = [s.click_age_ms for s in ALL[rate]]
    assert ages[:4] == [0.0, 0.0, 0.0, 0.0]
    assert ages[4:] == [500 / rate] * 3


# --- the drain -------------------------------------------------------------------


@pytest.mark.parametrize("rate", mouse.RATES_HZ)
def test_the_drain_is_placed_exactly_on_every_step(rate):
    for s in ALL[rate]:
        assert s.drain_relative == s.fixed_drain + s.report_drain
        assert s.drain_unplaced == 0.0
        # Rebuilt from Dell's two run times alone.
        rho = 120 / 32
        a = (4000 - rho * 1000) / (rho - 1)
        assert s.drain_relative == pytest.approx((a + rate) / (a + 1000), abs=2e-6)
        assert s.runtime_h == pytest.approx(120 / s.drain_relative, rel=1e-5)


def test_run_times_at_1_and_4_khz_are_dells_exactly_and_the_rest_are_estimates():
    assert ALL[1000][0].runtime_h == 120.0 and ALL[1000][0].runtime_source == "dell"
    assert ALL[4000][0].runtime_h == 32.0 and ALL[4000][0].runtime_source == "dell"
    for rate, hours in ((125, 606), (500, 222), (2000, 63), (8000, 16)):
        s = ALL[rate][0]
        assert s.runtime_source == "estimate" and round(s.runtime_h) == hours


def test_every_estimated_run_time_is_called_an_estimate_in_the_prose():
    for rate in (125, 500, 2000):
        idle, hop = ALL[rate][0], ALL[rate][5]
        assert "an estimate from Dell's two figures" in idle.description
        assert "an estimate from Dell's two figures" in hop.description
    for rate in (1000, 4000):
        assert "Dell's own figure" in ALL[rate][0].description


def test_four_times_the_rate_is_3_75_times_the_drain():
    assert BY_PHASE["dongle"].drain_relative == 3.75
    assert "3.75 times" in BY_PHASE["dongle"].description
    assert "97.8%" in BY_PHASE["dongle"].description


# --- the hero counter --------------------------------------------------------------


def test_the_hero_counter_is_the_wait_saved_per_hour_given_up():
    s = BY_PHASE["host"]
    assert s.wait_saved_ms == 0.375 and s.hours_given_up == 88.0
    assert s.ms_bought_per_hour_of_battery == pytest.approx(0.375 / 88, abs=1e-9)
    assert s.label == "At the computer: 0.375 ms bought for 88 hours"
    assert "4.26 microseconds" in s.description


def test_the_hero_counter_is_zero_at_the_baseline_and_positive_elsewhere():
    for rate in mouse.RATES_HZ:
        for s in ALL[rate]:
            if rate == 1000:
                assert s.ms_bought_per_hour_of_battery == 0.0
            else:
                assert s.ms_bought_per_hour_of_battery == pytest.approx(
                    s.wait_saved_ms / s.hours_given_up, abs=1e-8
                )
                assert s.ms_bought_per_hour_of_battery > 0


def test_the_last_step_sets_the_rate_against_reflex():
    assert "16.5 ms" in BY_PHASE["host"].description
    assert "about 2.3%" in BY_PHASE["host"].description


# --- the report's width --------------------------------------------------------------


def test_counts_per_report_at_the_defaults():
    want = {125: 135_200, 500: 33_800, 1000: 16_900, 2000: 8_450, 4000: 4_225, 8000: 2_112.5}
    for rate, counts in want.items():
        for s in ALL[rate]:
            assert s.counts_per_report == counts
            assert s.report_field_max == 32_767
            assert s.clips == (counts > 32_767)


def test_only_the_two_rates_under_516_hz_clip_and_the_prose_says_if():
    assert [rate for rate in mouse.RATES_HZ if ALL[rate][0].clips] == [125, 500]
    for rate in mouse.RATES_HZ:
        text = ALL[rate][3].description
        assert "twin's assumption" in text and "516 Hz" in text
        assert ("does not fit" in text) == ALL[rate][0].clips


def test_a_slower_hand_at_a_lower_resolution_fits_at_any_rate():
    trace = simulate(rate_hz=125, dpi=1600, speed_ips=200.0)
    assert trace[0].counts_per_report == 200 * 1600 / 125 == 2560
    assert not trace[0].clips


# --- the 8 kHz row -------------------------------------------------------------------


def test_8khz_is_wired_not_offered_wireless_and_the_reason_is_called_an_inference():
    trace = ALL[8000]
    assert [s.phase for s in trace] == WIRED
    assert all(s.link == "wired" and not s.wireless_offered for s in trace)
    hop = trace[5]
    assert "gives no reason" in hop.description
    assert "the twin's inference, not Dell's explanation" in hop.description
    assert "about 16 hours" in hop.description
    lit = {r for s in trace for r in s.active_regions}
    assert "radio" not in lit and "dongle" not in lit
    assert {"usb-c", "cable"} <= lit


def test_wireless_traces_never_light_the_cable():
    for rate in (125, 500, 1000, 2000, 4000):
        lit = {r for s in ALL[rate] for r in s.active_regions}
        assert "cable" not in lit and "usb-c" not in lit
        assert {"radio", "dongle"} <= lit


def test_rates_not_on_dells_page_say_so_on_their_first_step():
    for rate in (125, 500, 2000):
        assert not ALL[rate][0].rate_on_dells_page
        assert "is not on Dell's page" in ALL[rate][0].description


# --- shape ---------------------------------------------------------------------------


@pytest.mark.parametrize("rate", mouse.RATES_HZ)
def test_flow_is_a_subset_of_active_and_the_report_step_dwells_longest(rate):
    trace = ALL[rate]
    for s in trace:
        assert set(s.flow_regions) <= set(s.active_regions)
    longest = max(trace, key=lambda s: s.cycle_cost)
    assert longest.phase == "report"


def test_the_interval_is_lit_where_the_press_meets_the_report_clock():
    for rate in mouse.RATES_HZ:
        by = {s.phase: s for s in ALL[rate]}
        assert "interval" in by["press"].active_regions
        assert "interval" in by["report"].active_regions


@pytest.mark.parametrize(
    "kwargs",
    [dict(rate_hz=3000), dict(rate_hz=0), dict(dpi=0), dict(dpi=30_000),
     dict(speed_ips=0), dict(speed_ips=700)],
)
def test_inputs_outside_the_product_are_refused(kwargs):
    with pytest.raises(ValueError):
        simulate(**kwargs)


def test_an_unknown_scenario_is_a_key_error():
    with pytest.raises(KeyError):
        simulate_scenario("rate-3khz")


# --- the tables ------------------------------------------------------------------------


def test_the_rate_table_is_the_traces():
    rows = rate_rows()
    assert [r.rate_hz for r in rows] == list(mouse.RATES_HZ)
    for r in rows:
        s = ALL[r.rate_hz][0]
        assert (r.wait_ms, r.interval_ms, r.runtime_h, r.runtime_source) == (
            s.wait_ms, s.interval_ms, s.runtime_h, s.runtime_source)
        assert r.ms_bought_per_hour_of_battery == s.ms_bought_per_hour_of_battery
        assert r.counts_per_report_at_max == s.counts_per_report
        assert r.clips_at_max == s.clips
        assert (r.scenario is None) == (r.rate_hz == DEFAULT_RATE_HZ)
        if r.scenario:
            assert SCENARIO_RATES[r.scenario] == r.rate_hz


def test_the_motion_table_covers_every_pair_and_ends_on_dells_ceilings():
    table = motion_table()
    assert len(table) == len(MOTION_DPI) * len(MOTION_SPEED_IPS)
    assert (table[-1].dpi, table[-1].speed_ips) == (26_000, 650.0)
    assert round(table[-1].min_rate_hz) == 516
    for cell in table:
        assert cell.counts_per_second == cell.dpi * cell.speed_ips
        for rate, counts, clips in zip(mouse.RATES_HZ, cell.counts_per_report, cell.clips):
            assert counts == pytest.approx(cell.counts_per_second / rate, abs=1e-6)
            assert clips == (rate < cell.min_rate_hz - 1e-6)
    # Only the highest resolution ever clips, and only at the fastest hands.
    assert {c.dpi for c in table if any(c.clips)} == {26_000}


def test_the_figures_are_the_line():
    fig = figures()
    assert fig.runtime_ratio == 3.75
    assert fig.fixed_share + fig.report_share == pytest.approx(1.0)
    assert round(100 * fig.report_share, 1) == 91.7
    assert round(fig.min_rate_no_clip_hz) == 516
    assert fig.reflex_saved_ms == 16.5
