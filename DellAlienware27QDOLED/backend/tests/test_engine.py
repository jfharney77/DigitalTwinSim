"""The trace's claims: a speed is authored, the rest is arithmetic."""

from __future__ import annotations

import pathlib
import re

import pytest

from app import detail, engine, link, profiles
from app.anatomy import ANATOMY
from app.engine import CROSSOVER, D_THRESHOLD, ONE_WIDTH, Q_THRESHOLD, panel_rows, simulate
from app.profiles import AW2725D as D
from app.profiles import AW2725Q as Q
from app.profiles import FACTS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ["still", "slow", "crossover", "fast", "whip"]
TRACE = simulate()
REPO = pathlib.Path(__file__).resolve().parents[3]


def test_trace_invariants():
    assert_trace_invariants(TRACE, TraceProfile(phases=PHASES, anatomy=ANATOMY))
    assert_deterministic(simulate)
    for module in (engine, detail, link, profiles):
        assert_engine_is_pure(module)


def test_the_pan_speeds_up_from_still_to_600_over_one_minute():
    speeds = [s.speed_mm_s for s in TRACE]
    assert speeds == sorted(speeds) and len(set(speeds)) == len(speeds)
    assert speeds == [0.0, 20.0, 36.72, 45.0, 55.008, 60.0, 64.176, 587.52, 600.0]
    assert TRACE[-1].elapsed_ms == 60_000
    assert (round(Q_THRESHOLD, 3), round(CROSSOVER, 3), round(D_THRESHOLD, 3), round(ONE_WIDTH, 2)) == (
        36.72, 55.008, 64.176, 587.52)


def test_the_hero_counter_is_zero_wrong_calls():
    """On every step the winner is the sign of finest_detail(q) - finest_detail(d),
    and the crossover rule names the same panel."""
    for s in TRACE:
        diff = round(detail.finest_detail_mm(Q, s.speed_mm_s) - detail.finest_detail_mm(D, s.speed_mm_s), 9)
        sign = "tie" if diff == 0 else ("aw2725q" if diff < 0 else "aw2725d")
        assert s.winner == sign == s.rule_winner, s.step
        assert s.detail_winner_matches_rule and s.wrong_calls == 0


def test_the_counter_would_count_a_wrong_call(monkeypatch):
    """The counter is not a constant: break the rule and it moves."""
    monkeypatch.setattr(detail, "rule_winner", lambda a, b, v: "a")
    broken = simulate()
    assert broken[-1].wrong_calls == 5  # the tie and every step above it
    assert [s.detail_winner_matches_rule for s in broken] == [True] * 4 + [False] * 5


def test_each_phase_is_the_regime_its_name_says():
    for s in TRACE:
        v = s.speed_mm_s
        if s.phase == "still":
            assert v == 0
        elif s.phase == "slow":
            assert 0 < v <= round(Q_THRESHOLD, 3) and s.q_limit in ("pixel", "both") and s.d_limit == "pixel"
        elif s.phase == "crossover":
            assert Q_THRESHOLD < v < D_THRESHOLD and (s.q_limit, s.d_limit) == ("motion", "pixel")
        else:
            assert v >= round(D_THRESHOLD, 3) and s.q_limit == "motion" and s.d_limit in ("both", "motion")


def test_who_wins_where():
    by_speed = {s.speed_mm_s: s for s in TRACE}
    assert all(s.winner == "aw2725q" for v, s in by_speed.items() if v < 55)
    assert by_speed[55.008].winner == "tie" and by_speed[55.008].q_detail_mm == by_speed[55.008].d_detail_mm == 0.2292
    assert all(s.winner == "aw2725d" for v, s in by_speed.items() if v > 55.1)
    assert by_speed[0.0].detail_ratio == pytest.approx(1 / 1.498, abs=0.001)
    assert all(s.detail_ratio == pytest.approx(280 / 240, abs=0.0001) for v, s in by_speed.items() if v >= 64.176)
    one = by_speed[587.52]
    assert (one.q_motion_mm, one.d_motion_mm, one.screen_widths_per_s) == (2.448, 2.0983, 1.0)
    assert one.gtg_smear_mm == 0.0176


def test_detail_is_never_finer_than_a_pixel_and_never_improves_with_speed():
    for a, b in zip(TRACE, TRACE[1:]):
        assert b.q_detail_mm >= a.q_detail_mm and b.d_detail_mm >= a.d_detail_mm
    for s in TRACE:
        assert s.q_detail_mm >= Q.pitch_mm and s.d_detail_mm >= D.pitch_mm
        assert s.q_detail_mm == pytest.approx(max(Q.pitch_mm, s.speed_mm_s / 240), abs=1e-4)
        assert s.d_detail_mm == pytest.approx(max(D.pitch_mm, s.speed_mm_s / 280), abs=1e-4)
        assert s.d_motion_mm <= s.q_motion_mm


def test_the_graphics_cards_bill_does_not_change_with_speed():
    assert {(s.q_pixels_per_s, s.d_pixels_per_s) for s in TRACE} == {(1_990_656_000, 1_032_192_000)}


def test_the_4k_panel_is_the_panel_nvidia_dlss_counts():
    """NvidiaDLSS's second is this panel's: read its constants as text (its
    ``app`` package cannot be imported beside this one)."""
    src = (REPO / "NvidiaDLSS" / "backend" / "app" / "engine.py").read_text()
    width = int(re.search(r"^OUTPUT_WIDTH_PX = (\d+)", src, re.M).group(1))
    height = int(re.search(r"^OUTPUT_HEIGHT_PX = (\d+)", src, re.M).group(1))
    hz = int(re.search(r"^PANEL_HZ = (\d+)", src, re.M).group(1))
    assert (width, height, hz) == (Q.width_px, Q.height_px, Q.hz)
    assert width * height * hz == detail.active_pixels_per_s(Q) == 1_990_656_000


def test_the_panel_table():
    q, d = panel_rows()
    assert (q.model, q.width_mm, q.arcminute_mm, q.threshold_mm_s, q.motion_at_one_width_mm) == (
        "AW2725Q", 587.52, 526.0, 36.72, 2.448)
    assert (d.model, d.width_mm, d.arcminute_mm, d.threshold_mm_s, d.motion_at_one_width_mm) == (
        "AW2725D", 586.75, 787.9, 64.176, 2.096)
    assert (q.pixels_per_s, d.pixels_per_s) == (1_990_656_000, 1_032_192_000)
    assert (q.price_usd, d.price_usd) == (799.99, 549.99)
    assert (q.operating_w, q.max_w, d.operating_w, d.max_w) == (39.4, 190.0, 25.3, 120.0)


def test_the_numbers_the_steps_speak_are_the_traces():
    by_speed = {s.speed_mm_s: s for s in TRACE}
    for speed, needles in {
        0.0: ("0.153 mm", "0.2292 mm", "1,990,656,000", "1,032,192,000", "1.93"),
        20.0: ("0.083 mm", "0.071 mm"),
        36.72: ("36.7 mm", "64.2 mm", "0.153 x 240"),
        45.0: ("0.188 mm", "0.161 mm", "1.22"),
        55.008: ("55.0 mm", "0.2292 mm", "0 wrong calls", "11 seconds"),
        60.0: ("0.250 mm", "0.214 mm", "1.09"),
        64.176: ("64.2 mm", "0.267 mm", "0.229 mm", "17%"),
        587.52: ("587.5 mm", "2.448 mm", "2.098 mm", "0.018 mm"),
        600.0: ("2.50 mm", "2.14 mm", "0 wrong calls", "1.93"),
    }.items():
        for n in needles:
            assert n in by_speed[speed].description, (speed, n)
    assert round(by_speed[45.0].d_detail_mm / by_speed[45.0].q_detail_mm, 2) == 1.22
    assert round(by_speed[60.0].detail_ratio, 2) == 1.09
    assert round(Q.width_mm / CROSSOVER) == 11
    assert round(2.448 / Q.pitch_mm) == 16 and round(2.0983 / D.pitch_mm) == 9


def test_every_product_figure_carries_a_source_and_today_as_its_read_date():
    for key, f in FACTS.items():
        assert f.source and f.says and f.url.startswith("https://"), key
        assert f.read == "2026-12-18", key
        on_dell = "dell.com" in f.url
        assert on_dell == ("product page" in f.source), key
        assert ("retailer's copy" in f.source) == (f.url == profiles.D_GUIDE_URL), key
    assert not any(k.startswith("q_clock") for k in FACTS), "the AW2725Q's timing table was not read"
