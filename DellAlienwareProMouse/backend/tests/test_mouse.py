"""app/mouse.py: the arithmetic on Dell's figures, each number rebuilt by a
route that does not go through the function under test.

The catalog item (DCI-347) pinned: ratio 3.75, report share 92% (to 0.1%),
run times 606 / 222 / 120 / 63 / 32 / 16 h (to 1 h), 516 Hz (to 1 Hz) and a
capacity bound of 2.5 Wh. All hold. Where the item's text and today's page
differ, both are pinned at the foot of this file.
"""

from __future__ import annotations

import ast
import pathlib
from fractions import Fraction

import pytest

from app import mouse
from twinkit.testing import assert_engine_is_pure

REPO = pathlib.Path(__file__).resolve().parents[3]


def test_the_module_is_pure():
    assert_engine_is_pure(mouse, also_ban=("random",))


# --- the line ------------------------------------------------------------------


def test_the_ratio_of_dells_two_run_times_is_3_75():
    assert mouse.runtime_ratio() == 120 / 32 == 3.75


def test_the_report_share_at_1khz_is_eleven_twelfths():
    """Solved again in exact fractions: a + 4000b = 3.75(a + 1000b)."""
    rho = Fraction(120, 32)
    a_over_b = (4000 - rho * 1000) / (rho - 1)
    assert a_over_b == Fraction(1000, 11)
    share = Fraction(1000) / (a_over_b + 1000)
    assert share == Fraction(11, 12)
    fixed, reports = mouse.power_line()
    assert reports == pytest.approx(float(share), abs=1e-12)
    assert fixed + reports == pytest.approx(1.0, abs=1e-12)
    # The catalog item's "about 92 %", to 0.1 %.
    assert round(100 * reports, 1) == 91.7
    assert mouse.fixed_per_report_hz() == pytest.approx(90.909, abs=1e-3)


@pytest.mark.parametrize(
    "rate, spec_hours",
    [(125, 606), (500, 222), (1000, 120), (2000, 63), (4000, 32), (8000, 16)],
)
def test_run_times_match_the_catalog_items_to_an_hour(rate, spec_hours):
    assert abs(mouse.runtime_h(rate) - spec_hours) < 1.0
    # By another route: relative drain 1/12 + (11/12)(f/1000), in fractions.
    drain = Fraction(1, 12) + Fraction(11, 12) * Fraction(rate, 1000)
    assert mouse.drain_relative(rate) == pytest.approx(float(drain), rel=1e-12)
    assert mouse.runtime_h(rate) == pytest.approx(float(120 / drain), rel=1e-12)


def test_dells_two_run_times_are_reproduced_exactly():
    assert mouse.runtime_h(1000) == 120.0
    assert mouse.runtime_h(4000) == pytest.approx(32.0, abs=1e-12)
    assert round(mouse.runtime_h(4000), 9) == 32.0
    assert mouse.runtime_is_dells(1000) and mouse.runtime_is_dells(4000)
    assert not any(mouse.runtime_is_dells(f) for f in (125, 500, 2000, 8000))


@pytest.mark.parametrize("rate", mouse.RATES_HZ)
def test_the_drain_is_its_fixed_part_plus_its_reports(rate):
    assert mouse.fixed_drain() + mouse.report_drain(rate) == pytest.approx(
        mouse.drain_relative(rate), abs=1e-12
    )


def test_drain_relative_values_from_the_catalog_item():
    want = {125: 0.20, 500: 0.54, 1000: 1.00, 2000: 1.92, 4000: 3.75, 8000: 7.42}
    for rate, drain in want.items():
        assert round(mouse.drain_relative(rate), 2) == drain, rate


# --- what a rate buys ------------------------------------------------------------


def test_average_waits():
    assert [mouse.avg_wait_ms(f) for f in (1000, 2000, 4000, 8000)] == [0.5, 0.25, 0.125, 0.0625]
    assert mouse.wait_saved_ms(4000) == 0.375
    assert mouse.wait_saved_ms(8000) == 0.4375
    assert mouse.wait_saved_ms(1000) == 0.0
    assert mouse.wait_saved_ms(125) == -3.5


def test_dells_response_times_are_the_whole_interval_not_the_average():
    for rate, dell_ms in mouse.DELL_RESPONSE_MS.items():
        assert mouse.worst_wait_ms(rate) == dell_ms
        assert mouse.avg_wait_ms(rate) == dell_ms / 2


def test_the_hero_counter_is_0_375_ms_for_88_hours():
    assert mouse.hours_given_up(4000) == pytest.approx(88.0, abs=1e-9)
    assert mouse.ms_bought_per_hour(4000) == pytest.approx(0.375 / 88, rel=1e-12)
    assert mouse.ms_bought_per_hour(1000) == 0.0
    # Below 1 kHz both sides change sign, so the price is still positive.
    assert mouse.ms_bought_per_hour(125) > 0


def test_the_rate_change_is_about_two_percent_of_what_reflex_saves():
    assert mouse.share_of_reflex(4000) == pytest.approx(0.375 / 16.5)
    assert round(100 * mouse.share_of_reflex(4000), 1) == 2.3


def test_the_reflex_figure_is_the_reflex_twins_own():
    """40.0 ms without Reflex less 23.5 with it, as that twin's engine
    states it. Read as text: a twin never imports another."""
    engine = REPO / "NvidiaReflex/backend/app/engine.py"
    if not engine.exists():
        pytest.skip("NvidiaReflex is not in this checkout")
    text = engine.read_text()
    assert "23.5 ms end to end" in text and "cf 40.0 ms" in text
    assert f"saved {mouse.REFLEX_SAVED_MS} ms" in text
    assert mouse.REFLEX_SAVED_MS == 40.0 - 23.5
    # That twin's first stage is this mouse at 1 kHz.
    values = {
        n.targets[0].id: n.value.value
        for n in ast.parse(text).body
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
        and isinstance(n.value, ast.Constant)
    }
    assert values["USB_POLL_WAIT_MS"] == mouse.avg_wait_ms(1000)


# --- the report's width ----------------------------------------------------------


def test_both_ceilings_make_16_9_million_counts_a_second():
    assert mouse.counts_per_second(650, 26_000) == 16_900_000


@pytest.mark.parametrize(
    "rate, counts", [(500, 33_800), (1000, 16_900), (4000, 4_225), (8000, 2_112.5)],
)
def test_counts_per_report_at_both_ceilings(rate, counts):
    assert mouse.counts_per_report(rate, 650, 26_000) == counts


def test_a_16_bit_report_needs_516_hz_at_both_ceilings():
    assert mouse.report_field_max() == 32_767
    floor = mouse.min_rate_no_clip(650, 26_000)
    assert abs(floor - 516) < 1.0
    assert floor == pytest.approx(16_900_000 / 32_767)
    assert mouse.clips(500, 650, 26_000) and not mouse.clips(1000, 650, 26_000)
    # Just either side of the floor.
    assert mouse.clips(floor - 0.01, 650, 26_000)
    assert not mouse.clips(floor + 0.01, 650, 26_000)


def test_a_12_bit_report_would_need_a_much_higher_rate():
    """The width is an assumption, so the floor moves with it."""
    assert mouse.report_field_max(12) == 2047
    assert mouse.min_rate_no_clip(650, 26_000, bits=12) == pytest.approx(16_900_000 / 2047)
    assert mouse.clips(8000, 650, 26_000, bits=12)


def test_ordinary_play_never_clips_at_any_rate():
    for rate in mouse.RATES_HZ:
        assert not mouse.clips(rate, 200, 1600), rate


# --- the cell, bounded -----------------------------------------------------------


def test_the_capacity_bound_is_2_5_wh():
    c = mouse.capacity_bounds(1.0)
    assert c.charge_wh == pytest.approx(1.5 * 5 / 60) == pytest.approx(0.125)
    assert c.draw_1khz_mw == pytest.approx(0.125 / 6 * 1000)
    assert round(c.draw_1khz_mw, 1) == 20.8
    assert c.capacity_wh == pytest.approx(2.5)
    assert round(c.capacity_mah) == 676


def test_the_85_percent_estimate():
    c = mouse.capacity_bounds(mouse.CHARGE_ETA)
    assert mouse.CHARGE_ETA == 0.85
    assert round(c.draw_1khz_mw, 1) == 17.7
    assert c.capacity_wh == pytest.approx(2.125)
    assert round(c.capacity_mah) == 574
    assert round(c.per_report_uj) == 16
    assert round(c.fixed_mw, 1) == 1.5
    # a + 1000 b is the 1 kHz draw.
    assert c.fixed_mw + c.per_report_uj * 1000 / 1000 == pytest.approx(c.draw_1khz_mw)


def test_a_full_charge_at_dells_power_takes_the_same_ratio_as_the_fast_charge():
    """Five minutes buy 6 of 120 hours, so a full charge is 100 minutes at
    any efficiency: the bound is self-consistent."""
    for eta in (1.0, 0.85, 0.5):
        c = mouse.capacity_bounds(eta)
        assert c.capacity_wh / (mouse.CHARGE_W * eta) * 60 == pytest.approx(100.0)


# --- Dell's facts ----------------------------------------------------------------


def test_dells_facts_are_unique_and_quoted():
    ids = [f.id for f in mouse.DELL]
    assert len(ids) == len(set(ids))
    by_id = {f.id: f.text for f in mouse.DELL}
    assert by_id["battery"] == (
        "Up to 32hrs at 4KHz or 120hrs at 1KHz. 5-minute charge for 6hrs of 1KHz gameplay"
    )
    assert by_id["response-wireless"] == "4KHz wireless - 0.25ms response times"
    assert by_id["response-wired"] == "8KHz wired - 0.125ms response times"
    assert by_id["chemistry"] == "Lithium Ion (Li-Ion) Polymer"


def test_the_price_is_the_one_read_today_and_not_the_catalog_items():
    """DCI-347 recorded $129.99 from a copy stored on 2026-11-27. The live
    page read on 2026-12-19 said $109.99."""
    spec_price = "$129.99"
    assert {f.id: f.text for f in mouse.DELL}["price"] == "$109.99" != spec_price
    assert mouse.READ_ON == "2026-12-19"


def test_the_rates_dell_lists_and_the_ones_it_does_not():
    assert mouse.DELL_RATES_HZ == (1000, 4000, 8000)
    assert [f for f in mouse.RATES_HZ if not mouse.on_dells_page(f)] == [125, 500, 2000]
    assert [f for f in mouse.RATES_HZ if not mouse.offered_wireless(f)] == [8000]
