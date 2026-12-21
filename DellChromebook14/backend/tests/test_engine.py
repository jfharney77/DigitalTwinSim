"""The day, the cart and the two ledgers. The spec's tables (DCI-302) are
pinned here beside the values the arithmetic gives where they differ."""

from __future__ import annotations

import re

import pytest

import app.cart
import app.engine
import app.narration
import app.power
from app.anatomy import ANATOMY
from app.cart import FINDINGS, boost_minutes_saved, cart
from app.engine import (
    BOOST_ALL, BOOST_BANKS, SCENARIO_IDS, SCENARIOS, SCHOOL_DAY_ID, STEP_H,
    YEAR_THREE, scenario, simulate, summary,
)
from app.leveling import LEVELS, variant_for
from app.models import DayPhase
from app.power import (
    ADAPTER_EFFICIENCY, CHARGE_EFFICIENCY, LONG_DAY, SCHOOL_DAY, WALL_TO_PACK,
    adapter_output_w, boost_w, day_wh, express_w, left_wh, limit_w, max_units,
    mode_w, pack_w, usable_wh, wall_w,
)
from app.profiles import ADAPTER_W, BATTERY_WH, SOURCES
from twinkit.testing import (
    TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants,
)

PROFILE = TraceProfile(
    phases=("browse", "call", "read", "sleep", "charge", "full"), anatomy=ANATOMY,
)


def test_the_day_table():
    """Spec: 11.0 + 8.0 + 8.0 + 0.9 = 27.9 Wh over 8.0 hours."""
    assert [round(h * w, 2) for _, _, h, w in SCHOOL_DAY] == [11.0, 8.0, 8.0, 0.9]
    assert sum(h for _, _, h, _ in SCHOOL_DAY) == 8.0
    assert day_wh() == pytest.approx(27.9)
    assert day_wh() / BATTERY_WH == pytest.approx(0.62)


def test_the_health_table():
    """Spec: 17.1 Wh 38 %, 12.6 Wh 31 %, 8.1 Wh 22 %. The last is 22.5 %
    exactly; the spec's 22 is that figure cut short."""
    rows = {r.health_pct: r for r in cart().health}
    assert (rows[100].usable_wh, rows[100].left_wh, rows[100].left_pct) == (45.0, 17.1, 38.0)
    assert (rows[90].usable_wh, rows[90].left_wh, rows[90].left_pct) == (40.5, 12.6, 31.11)
    assert (rows[80].usable_wh, rows[80].left_wh, rows[80].left_pct) == (36.0, 8.1, 22.5)
    assert int(rows[90].left_pct) == 31 and int(rows[80].left_pct) == 22
    # The day stops fitting where the pack holds 27.9 Wh.
    assert left_wh(62) == pytest.approx(0.0, abs=1e-9)


def test_the_charge_mode_table():
    """Spec: 36.0 W and 42.1 W, 1,263 W, 34 units; 47.2 W and 55.3 W, 1,658
    W, 26 units. Boost into the pack is 47.25 W exactly (0.35 x 45 x 3); the
    spec printed 47.2."""
    rows = {r.mode: r for r in cart().modes}
    assert express_w() == 36.0 and boost_w() == 47.25
    assert round(rows["express"].wall_w, 1) == 42.1
    assert round(rows["boost"].wall_w, 1) == 55.3
    assert round(rows["express"].cart_w) == 1263 and round(rows["boost"].cart_w) == 1658
    assert limit_w() == 1440.0
    assert rows["express"].units_under_limit == 34 and rows["boost"].units_under_limit == 26
    assert rows["express"].fits and not rows["boost"].fits
    # The engine's additions: amps, and the breaker's own rating.
    assert (rows["express"].cart_amps, rows["boost"].cart_amps) == (10.526, 13.816)
    assert rows["boost"].cart_w < 1800 < 33 * rows["boost"].wall_w
    assert rows["boost"].units_under_breaker == 32
    assert rows["standard"].basis.startswith("the twin's estimate")
    for mode in ("standard", "express", "boost"):
        assert max_units(mode, 1440) * wall_w(mode_w(mode)) <= 1440
        assert (max_units(mode, 1440) + 1) * wall_w(mode_w(mode)) > 1440
        assert adapter_output_w(mode) < ADAPTER_W


@pytest.mark.parametrize("sid", SCENARIO_IDS)
def test_trace_invariants(sid):
    assert_trace_invariants(simulate(sid), PROFILE)


def test_phases_are_the_models():
    assert set(PROFILE.phases) == set(DayPhase.__args__)


@pytest.mark.parametrize("sid", SCENARIO_IDS)
def test_the_day_ledger_closes_on_every_step(sid):
    sc = scenario(sid)
    usable = usable_wh(sc.health_pct)
    drawn = 0.0
    for s in simulate(sid):
        assert s.duration_seconds == 900 and s.t_h == s.step * 0.25
        if not s.plugged:
            drawn += s.system_watts * STEP_H
            assert s.drawn_wh == pytest.approx(drawn, abs=1e-6)
            assert s.drawn_wh + s.pack_wh == pytest.approx(usable, abs=1e-6)
            assert s.pack_wh > 0, "the day fits on one charge"
            assert s.cart_wall_w == 0 and s.units_charging == 0
        assert s.pack_pct == pytest.approx(100 * s.pack_wh / usable, abs=0.006)
        assert s.usable_wh == usable


@pytest.mark.parametrize("sid", SCENARIO_IDS)
def test_wall_watts_times_both_efficiencies_are_the_watts_entering_the_packs(sid):
    """The spec's identity, on every step, and the losses beside it."""
    sc = scenario(sid)
    trace = simulate(sid)
    for s in trace:
        assert s.cart_wall_w * ADAPTER_EFFICIENCY * CHARGE_EFFICIENCY == pytest.approx(
            s.pack_in_w, abs=2e-4)
        assert s.pack_in_w == pytest.approx(s.unit_pack_w * s.units_charging, abs=2e-3)
        assert s.pack_in_w + s.adapter_loss_w + s.charge_loss_w == pytest.approx(
            s.cart_wall_w, abs=1e-9)
        assert s.adapter_loss_w == pytest.approx(s.cart_wall_w * (1 - ADAPTER_EFFICIENCY), abs=1e-4)
        assert s.charge_loss_w == pytest.approx(
            s.cart_wall_w * ADAPTER_EFFICIENCY * (1 - CHARGE_EFFICIENCY), abs=2e-4)
        assert s.cart_peak_w >= s.cart_wall_w - 1e-3
        assert s.cart_peak_amps == pytest.approx(s.cart_peak_w / sc.cart.volts, abs=1e-3)
        assert s.over_limit == (s.cart_peak_w > s.cart_limit_w)
        assert not s.over_breaker
        assert s.units_charging + s.units_full <= sc.cart.units
    # What the cart stores is what the day took out, in every laptop.
    total = summary(sid)
    assert total.stored_wh == pytest.approx(sc.cart.units * total.day_wh, abs=0.01)
    assert total.wall_wh * WALL_TO_PACK == pytest.approx(total.stored_wh, abs=0.01)
    assert trace[-1].phase == "full" and trace[-1].units_full == sc.cart.units
    assert trace[-1].pack_pct == 100.0


def test_the_school_day_and_year_three():
    new, old = summary(SCHOOL_DAY_ID), summary(YEAR_THREE)
    assert (new.day_wh, new.left_wh, new.left_pct) == (27.9, 17.1, 38.0)
    assert (old.day_wh, old.left_wh, old.left_pct) == (27.9, 8.1, 22.5)
    for s in (new, old):
        assert round(s.cart_peak_w) == 1263 and s.minutes_over_limit == 0
        assert s.cart_limit_w == 1440 and s.breaker_w == 1800
    # A worn pack is charged at a new pack's watts, so it is full sooner.
    assert (new.minutes_to_full, old.minutes_to_full) == (90, 75)
    # After the ordinary day the packs are above Boost's range.
    assert new.left_pct > 35


def test_boost_on_the_whole_cart_is_over_the_limit_and_in_banks_never_is():
    """The spec's acceptance criterion."""
    all_at_once, banks = simulate(BOOST_ALL), simulate(BOOST_BANKS)
    over = [s for s in all_at_once if s.over_limit]
    assert over and all(s.boosting and s.units_charging == 30 for s in over)
    assert round(over[0].cart_peak_w) == 1658 and over[0].cart_peak_amps == 13.816
    assert not any(s.over_limit for s in banks)
    assert max(s.units_charging for s in banks) == 15
    a, b = summary(BOOST_ALL), summary(BOOST_BANKS)
    assert (a.minutes_over_limit, b.minutes_over_limit) == (15, 0)
    assert round(b.cart_peak_w) == 829 and b.cart_peak_amps == 6.908
    assert (a.minutes_to_full, b.minutes_to_full) == (105, 210)
    assert a.stored_wh == b.stored_wh
    assert (a.day_wh, a.left_wh, a.left_pct) == (40.8, 4.2, 9.33)
    assert day_wh(LONG_DAY) == pytest.approx(40.8)
    # Bank B waits at its end-of-day level until bank A is full.
    first_b = next(s for s in banks if s.bank == 2)
    assert first_b.units_full == 15 and banks[first_b.step - 1].pack_pct == 100.0
    assert {r for s in banks if s.bank == 1 for r in s.active_regions} >= {"bank-a"}
    assert "bank-b" not in {r for s in banks if s.bank == 1 and s.phase == "charge" for r in s.active_regions}


def test_the_charge_model():
    assert pack_w("boost", 0.0) == 47.25 and pack_w("boost", 0.349) == 47.25
    assert pack_w("boost", 0.35) == 36.0 == pack_w("express", 0.0)
    assert pack_w("express", 0.79) == 36.0
    assert pack_w("express", 0.9) == pytest.approx(18.0)
    assert pack_w("express", 0.999) == pytest.approx(3.6)
    assert pack_w("standard", 0.5) == 18.0 and pack_w("express", 1.0) == 0.0
    for mode in ("standard", "express", "boost"):
        watts = [pack_w(mode, i / 200) for i in range(200)]
        assert all(a >= b for a, b in zip(watts, watts[1:])), "power never rises with charge"
    with pytest.raises(KeyError):
        mode_w("turbo")
    # Boost against ExpressCharge, empty to 35 %: 20 min against 26.25.
    assert boost_minutes_saved() == pytest.approx(6.25)
    assert boost_minutes_saved(0.38) == 0.0


def test_unknown_scenario():
    with pytest.raises(KeyError):
        simulate("nope")
    assert [s.id for s in SCENARIOS] == list(SCENARIO_IDS)
    assert SCENARIO_IDS[0] == SCHOOL_DAY_ID


_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _numbers(text: str) -> set[str]:
    return {m.group(0).replace(",", "").rstrip(".") for m in _NUMBER.finditer(text)}


def test_the_prose_quotes_the_engine():
    """Every figure a charge description or a summary gives, at every
    reading level, is one the trace or the tables hold."""
    rows = {r.mode: r for r in cart().modes}
    for sid in SCENARIO_IDS:
        sc, s = scenario(sid), summary(sid)
        mode = rows[sc.cart.mode]
        known = {
            "30", "15", "45", "120", "0.8", "0.80", "80", "1", "3", "1/3", "20",
            "35", "0.35", "0.95", "0.90", "95", "90", "100", "1440", "1800", "2",
            "12", "26", "34", "36", "47.25", "42.1", "55.3", "1263", "1658",
            "10.5", "13.8", "27.9", "40.8", "105", "210",
            f"{s.day_wh:g}", f"{s.left_wh:g}", f"{s.left_pct:g}", f"{round(s.left_pct, 1):g}",
            f"{round(s.cart_peak_w):d}", f"{round(s.cart_peak_amps, 1):g}",
            f"{s.minutes_to_full:d}", f"{round(mode.wall_w, 1):g}", f"{round(mode.wall_w):d}", f"{mode.pack_w:g}",
            f"{usable_wh(sc.health_pct):g}",
        }
        charge = next(x for x in simulate(sid) if x.phase == "charge")
        for text in (charge.description, sc.summary):
            for level in LEVELS:
                assert _numbers(variant_for(text, level)) <= known, (sid, level, variant_for(text, level))
    quoted = " ".join(f.text for f in FINDINGS)
    for figure in ("27.9", "38 percent", "31.1", "22.5", "62 percent", "1,263 W", "10.5 A",
                   "1,440 W", "34", "1,658 W", "13.8 A", "1,800 W", "26", "33", "6.25",
                   "26.25", "105 minutes", "49.7 W", "37.9 W"):
        assert figure in quoted, figure


def test_deterministic_and_pure():
    assert_deterministic(simulate)
    for module in (app.engine, app.power, app.cart, app.narration):
        assert_engine_is_pure(module)


def test_every_source_is_dells():
    assert all(url.startswith("https://www.dell.com/") for _, url in SOURCES.values())
