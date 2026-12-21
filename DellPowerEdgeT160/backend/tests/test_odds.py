"""DCI-368: the odds behind the scripted year.

Every figure is pinned here and recomputed by ``tools/t160_odds_tables.py``,
which shares no code with ``app/odds.py``: the backend integrates the wait
over the week in closed form, the tool enumerates the week's 10,080 minutes
and also runs two seeded Monte Carlo samples.
"""

from __future__ import annotations

import importlib.util
import math
import sys
from fractions import Fraction
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import odds
from app.engine import BUILDS, REPAIR, TRACED_BUILD, build_rows, exposed_points, run, simulate
from app.leveling import LEVELS
from app.main import app
from twinkit.testing import assert_engine_is_pure

REPO = Path(__file__).resolve().parents[3]
client = TestClient(app)
ROWS = {r.id: r for r in odds.build_odds_rows()}
NBD, ON_SITE = odds.WAIT_PIECES["nbd"], odds.WAIT_PIECES["on-site"]


def _tool():
    path = REPO / "tools" / "t160_odds_tables.py"
    spec = importlib.util.spec_from_file_location("t160_odds_tables", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def tool():
    return _tool()


@pytest.fixture(scope="module")
def enumerated(tool):
    return tool.enumerate_waits()


def test_module_is_pure():
    assert_engine_is_pure(odds)


def test_the_tool_shares_no_code_with_the_backend():
    source = (REPO / "tools" / "t160_odds_tables.py").read_text()
    assert "import app" not in source and "from app" not in source
    assert "DellPowerEdgeT160/backend" not in source.split('"""', 2)[2]


# --- the wait ----------------------------------------------------------------


def test_the_pieces_cover_the_week_once():
    for pieces in odds.WAIT_PIECES.values():
        assert pieces[0].start == 0 and pieces[-1].end == 168
        assert all(a.end == b.start for a, b in zip(pieces, pieces[1:]))


def test_next_business_day_wait_exactly():
    assert odds.mean_wait(NBD) == Fraction(344, 7)             # 49.142857 h
    assert odds.wait_quantile(NBD, Fraction(1, 2)) == 41
    assert odds.wait_bounds(NBD) == (20, 92)
    assert odds.share_waiting_longer(NBD, 23) == Fraction(13, 14)   # 92.86%
    assert odds.share_waiting_longer(NBD, 48) == Fraction(17, 42)   # 40.48%
    assert odds.share_waiting_longer(NBD, 92) == 0
    assert odds.share_waiting_longer(NBD, 19) == 1


def test_next_business_day_by_hand():
    def wait(day, hour):
        t = Fraction(24 * day) + Fraction(hour)
        piece = next(p for p in NBD if p.start <= t < p.end)
        return piece.arrival - t

    assert wait(0, 14) == 23                 # Monday 14:00: the trace's 23 h
    assert wait(3, 14) == 23                 # Thursday 14:00
    assert wait(4, 14) == 71                 # Friday 14:00: Monday 13:00
    assert wait(0, 17) == 44                 # Monday 17:00 is Tuesday's request
    assert wait(3, 17) == 92                 # Thursday 17:00: Friday's request, Monday's part
    assert wait(4, 17) == 92                 # Friday 17:00: Monday's request, Tuesday's part
    assert wait(5, 0) == 85 and wait(6, 12) == 49


def test_the_scripted_wait_is_a_two_pm_fault_monday_to_thursday():
    scripted = Fraction(REPAIR["next-business-day"][0])
    hours = [h for h in range(168)
             if next(p for p in NBD if p.start <= h < p.end).arrival - h == scripted]
    assert hours == [14, 38, 62, 86]
    # 12 hours of the week wait 23 h or less.
    assert (1 - odds.share_waiting_longer(NBD, scripted)) * 168 == 12
    assert "14:00" in odds.SCRIPT_NOTE and "12 hours" in odds.SCRIPT_NOTE


def test_on_site_wait_exactly():
    assert odds.mean_wait(ON_SITE) == Fraction(1623, 112)      # 14.49 h
    assert odds.wait_bounds(ON_SITE) == (0, 63)
    assert odds.share_waiting_longer(ON_SITE, 23) == Fraction(40, 168)   # 23.81%
    assert odds.share_waiting_longer(ON_SITE, 0) == Fraction(168 - 45, 168)
    assert odds.wait_quantile(ON_SITE, Fraction(1, 2)) == Fraction(39, 5)


def test_enumeration_agrees_with_the_closed_form(tool, enumerated):
    for kind in ("nbd", "on-site", "four-hour"):
        pieces, waits = odds.WAIT_PIECES[kind], enumerated[kind]
        s = tool.stats(waits)
        assert s["mean"] == odds.mean_wait(pieces), kind                 # exact
        for hours in (4, 19, 20, 22, 23, 24, 40, 48, 63, 91, 92):
            assert tool.share_over(waits, hours) == odds.share_waiting_longer(pieces, hours), (kind, hours)
        low, high = odds.wait_bounds(pieces)
        half_minute = Fraction(1, 120)
        assert 0 <= s["min"] - low <= half_minute and 0 <= high - s["max"] <= half_minute
        assert abs(s["median"] - odds.wait_quantile(pieces, Fraction(1, 2))) <= Fraction(1, 60)


def test_seeded_monte_carlo_agrees_within_half_a_percent(tool):
    sample = tool.sample_waits()
    again = tool.sample_waits()
    assert sample == again                                   # seeded
    for kind in ("nbd", "on-site"):
        pieces, s = odds.WAIT_PIECES[kind], sample[kind]
        exact = {
            "mean": odds.mean_wait(pieces),
            "median": odds.wait_quantile(pieces, Fraction(1, 2)),
            "over_23": odds.share_waiting_longer(pieces, 23),
            "over_24": odds.share_waiting_longer(pieces, 24),
            "over_48": odds.share_waiting_longer(pieces, 48),
        }
        for name, value in exact.items():
            assert s[name] == pytest.approx(float(value), rel=0.005), (kind, name)
        low, high = odds.wait_bounds(pieces)
        assert s["min"] == pytest.approx(float(low), abs=0.01)
        assert s["max"] == pytest.approx(float(high), abs=0.01)


# --- rates -------------------------------------------------------------------


def test_the_closet_raises_the_supply_rate_by_seven_percent(tool):
    factor = odds.temperature_factor(2.0)
    assert factor == pytest.approx((8460 + 300 * 2 ** 1.6) / 8760)
    assert round(factor, 2) == 1.07 and round(2 ** 1.6, 2) == 3.03
    assert factor == pytest.approx(tool.supply_factor())
    assert odds.temperature_factor(1.0) == 1.0
    assert odds.rate_per_year("processor") == 0.001


def test_every_rate_and_calendar_figure_is_flagged():
    for c in odds.ODDS_CONSTANTS:
        assert c.estimated or c.source.startswith("http"), c.name
        if c.estimated:
            assert c.source.startswith("estimate"), c.name
    assert [c.name for c in odds.ODDS_CONSTANTS if not c.estimated] == [
        "Drive failures, Backblaze fleet, lifetime"]


# --- builds ------------------------------------------------------------------


def test_single_points_are_the_engines_plus_the_system_board():
    for build in odds.ODDS_BUILDS:
        names = [e.part for e in odds.exposures(build)]
        assert [n for n in names if n != "system board"] == exposed_points(build)
        assert names.count("system board") == 1
    assert [e.part for e in odds.exposures(BUILDS[1])] == [
        "power supply", "processor", "system board", "data drive 1"]
    # The engine's own list, and so the trace, is untouched.
    assert exposed_points(TRACED_BUILD) == ["power supply", "processor"]
    assert all(s.exposed_single_points in (2, 3) for s in simulate())


def test_expected_hours_are_rate_times_mean_duration():
    for build in odds.ODDS_BUILDS:
        total = sum(
            e.rate * (float(odds.mean_wait(odds.WAIT_PIECES[e.wait])) + e.after_hours)
            for e in odds.exposures(build)
        )
        assert odds.odds_for(build).expected_unplanned_h == pytest.approx(total)
        assert odds.odds_for(build).events_per_year < 0.05


def test_the_traced_build_by_hand():
    w = 344 / 7
    supply = 0.01 * (8460 + 300 * 2 ** 1.6) / 8760
    expected = supply * (w + 1) + 0.001 * (w + 1) + 0.005 * (w + 2)
    long_rate = supply * 13 / 14 + 0.001 * 13 / 14 + 0.005 * 160 / 168
    o = odds.odds_for(TRACED_BUILD)
    assert o.expected_unplanned_h == pytest.approx(expected)
    assert o.long_rate == pytest.approx(long_rate)
    assert o.p_long_5y == pytest.approx(1 - math.exp(-5 * long_rate))
    assert o.expected_planned_h == pytest.approx(2 * 0.015 * 0.5)


def test_the_builds_table():
    got = {
        r.id: (r.expected_unplanned_hours, r.long_outage_one_year_percent, r.long_outage_five_year_percent)
        for r in ROWS.values()
    }
    assert got == {
        "as-traced": (0.842, 1.55, 7.514),
        "one-drive": (1.677, 3.016, 14.197),
        "spare-on-shelf": (0.472, 0.82, 4.035),
        "four-hour": (0.088, 0.0, 0.0),
        "closet-a4": (0.842, 1.55, 7.514),
        "all-doubled": (0.472, 0.82, 4.035),
        "second-server": (0.275, 0.407, 2.017),
    }
    assert {r.expected_planned_hours for r in ROWS.values()} == {0.015, 0.0}
    assert ROWS["one-drive"].expected_planned_hours == 0.0


def test_four_hour_service_has_no_long_outage_at_all():
    o = odds.odds_for(odds.FOUR_HOUR_BUILD)
    assert o.long_rate == 0.0 and o.p_long_1y == 0.0 and o.p_long_5y == 0.0


def test_the_ranking_is_by_the_five_year_tail():
    order = [r.id for r in sorted(ROWS.values(), key=lambda r: r.rank)]
    assert order == ["four-hour", "second-server", "spare-on-shelf", "all-doubled",
                     "as-traced", "closet-a4", "one-drive"]
    tails = [ROWS[i].long_outage_five_year_percent for i in order]
    assert tails == sorted(tails)
    # Expected hours would have ranked them the same way here, but they
    # separate the builds by fractions of an hour.
    assert max(r.expected_unplanned_hours for r in ROWS.values()) < 2


def test_the_ranking_does_not_depend_on_the_rates(monkeypatch):
    """Halve or triple any one rate: the order of the policies holds."""
    base = [r.id for r in sorted(odds.build_odds_rows(), key=lambda r: r.rank)]
    for part in (odds.SUPPLY, odds.PROCESSOR, odds.BOARD):
        for factor in (0.5, 3.0):
            changed = dict(odds.RATES)
            changed[part] = changed[part]._replace(afr=changed[part].afr * factor)
            monkeypatch.setattr(odds, "RATES", changed)
            assert [r.id for r in sorted(odds.build_odds_rows(), key=lambda r: r.rank)] == base
            monkeypatch.undo()


def test_scripted_hours_sit_beside_the_odds():
    engine_rows = {r.id: r for r in build_rows()}
    for r in ROWS.values():
        if r.id in engine_rows:
            assert r.scripted_unplanned_hours == engine_rows[r.id].unplanned_downtime_hours
    assert ROWS["four-hour"].scripted_unplanned_hours == run(odds.FOUR_HOUR_BUILD)[-1]["unplanned_downtime_hours"] == 5.0
    assert [r.id for r in ROWS.values() if r.traced] == ["as-traced"]


def test_overlap_is_bounded_not_added():
    assert ROWS["as-traced"].two_or_more_events_percent == 0.014
    assert ROWS["one-drive"].two_or_more_events_percent == 0.049


def test_builds_agree_with_the_tool(tool, enumerated):
    table = tool.build_table(enumerated)
    assert set(table) == set(ROWS)
    for build in odds.ODDS_BUILDS:
        o, t = odds.odds_for(build), table[build.id]
        assert o.events_per_year == pytest.approx(t["events_per_year"], rel=1e-12)
        assert o.expected_unplanned_h == pytest.approx(t["expected_unplanned_h"], rel=1e-12)
        assert o.expected_planned_h == pytest.approx(t["expected_planned_h"], rel=1e-12)
        assert o.p_long_1y == pytest.approx(t["p_long_1y"], rel=1e-12, abs=1e-15)
        assert o.p_long_5y == pytest.approx(t["p_long_5y"], rel=1e-12, abs=1e-15)
        assert o.p_two_or_more_1y == pytest.approx(t["p_two_or_more_1y"], rel=1e-9)


def test_simulated_histories_agree_with_the_poisson_tail(tool, enumerated):
    """A seeded sample of five-year histories, 100,000 of them here (the
    tool's own run uses 400,000): within four standard errors."""
    for build in (TRACED_BUILD, BUILDS[1], odds.FOUR_HOUR_BUILD):
        s = tool.sample_histories(build.id, enumerated, draws=100_000)
        exact = odds.odds_for(build).p_long_5y
        assert abs(s["p_long"] - exact) <= 4 * s["standard_error"] + 1e-12, build.id
    assert tool.sample_histories("four-hour", enumerated, draws=20_000)["p_long"] == 0.0


# --- the mirror --------------------------------------------------------------


def test_mirror_exposure(tool, enumerated):
    m = odds.mirror()
    assert m.window_hours == 55.64                      # 49.14 + 0.5 + 6
    assert m.second_failure_per_million == 95.27        # 9.5 in 100,000
    assert m.second_failure_per_year_per_million == 2.858
    t = tool.mirror(enumerated)
    assert odds.mirror_window_hours(TRACED_BUILD) == pytest.approx(t["window_hours"])
    p2 = odds.second_failure_p(odds.mirror_window_hours(TRACED_BUILD))
    assert p2 == pytest.approx(t["second_failure_mean_window"], rel=1e-12)
    # The mean window against the expectation over every minute of the week.
    assert p2 == pytest.approx(t["second_failure_over_the_week"], rel=1e-5)
    assert odds.mirror_window_hours(odds.FOUR_HOUR_BUILD) == 10.5


def test_unreadable_sector_table(tool, enumerated):
    got = {(r.capacity_tb, r.drive_class.split(",")[0]): r.unreadable_percent for r in odds.mirror().unreadable}
    assert got == {
        (2, "desktop class"): 14.79, (2, "enterprise class"): 1.59,
        (4, "desktop class"): 27.39, (4, "enterprise class"): 3.15,
        (8, "desktop class"): 47.27, (8, "enterprise class"): 6.2,
    }
    t = tool.mirror(enumerated)["unreadable"]
    for tb in (2, 4, 8):
        assert odds.unreadable_p(tb, 1e-14) == pytest.approx(t[f"{tb}TB/1e14"], rel=1e-9)
        assert odds.unreadable_p(tb, 1e-15) == pytest.approx(t[f"{tb}TB/1e15"], rel=1e-9)
    # An unreadable sector outweighs a second failure by orders of magnitude.
    p2 = odds.second_failure_p(odds.mirror_window_hours(TRACED_BUILD))
    assert odds.unreadable_p(4, 1e-15) / p2 > 300 and odds.unreadable_p(4, 1e-14) / p2 > 2800
    assert "ceiling" in odds.mirror().note


# --- the endpoint ------------------------------------------------------------


def test_endpoint_levels_and_shape():
    answers = [client.get("/api/odds", params={"level": lv}).json() for lv in LEVELS]
    assert len({a["intro"] for a in answers}) == 5
    for a in answers:
        assert a["builds"] == answers[2]["builds"] and a["waits"] == answers[2]["waits"]
    plain = client.get("/api/odds").json()
    assert plain == answers[2]
    assert len(plain["week"]) == 168 and len(plain["builds"]) == 7
    nbd = plain["waits"][0]
    assert (nbd["meanHours"], nbd["medianHours"], nbd["minHours"], nbd["maxHours"]) == (49.14, 41.0, 20.0, 92.0)
    assert (nbd["shareOverScriptedPercent"], nbd["shareOverTwoDaysPercent"]) == (92.86, 40.48)
    on_site = plain["waits"][1]
    assert (on_site["meanHours"], on_site["shareOverScriptedPercent"]) == (14.49, 23.81)
    week = plain["week"]
    assert week[14]["nbdWaitHours"] == 23.0 and week[14]["onSiteWaitHours"] == 0.0
    assert max(h["nbdWaitHours"] for h in week) == 92.0
    assert week[4 * 24 + 17]["onSiteWaitHours"] == 63.0


def test_every_number_the_intro_quotes():
    text = " ".join(client.get("/api/odds", params={"level": lv}).json()["intro"] for lv in LEVELS)
    for quoted in ("49.1", "13 faults in 14", "13/14", "median 41 h", "20 to 92 h", "14.5 h",
                   "23 hours", "17:00", "13:00", "under two hours"):
        assert quoted in text, quoted
    assert round(float(odds.mean_wait(NBD)), 1) == 49.1
    assert round(float(odds.mean_wait(ON_SITE)), 1) == 14.5


def test_the_year_page_is_untouched():
    office = client.get("/api/office").json()
    assert "odds" not in office and len(office["builds"]) == 6
    assert [b["id"] for b in office["builds"]] == [b.id for b in BUILDS]
