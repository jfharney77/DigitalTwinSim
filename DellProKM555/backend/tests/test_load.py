"""The closed forms in app/cells.py and app/load.py: the catalog item's
pinned values, and each formula checked against a second route to the same
number (a sum written out by hand, or the formula inverted).

The spec's figures (DCI-307) are quoted beside each pin; all of them
reproduce.
"""

from __future__ import annotations

import ast
import pathlib

import pytest

from app import cells, load


@pytest.mark.parametrize("module", [cells, load])
def test_the_modules_are_pure(module):
    """Only dataclasses, typing and each other: no IO, clock, randomness or web."""
    source = pathlib.Path(module.__file__).read_text()
    imported = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    assert imported <= {"__future__", "dataclasses", "typing", ""}, imported


# --- the cells ---------------------------------------------------------------


def test_series_cells_keep_milliamp_hours_and_add_volts():
    assert cells.KEYBOARD_PACK.capacity_mah == cells.AAA.capacity_mah == 1100.0
    assert cells.KEYBOARD_PACK.v_nominal == 3.0
    assert cells.KEYBOARD_PACK.v_cutoff == pytest.approx(1.6)
    assert cells.MOUSE_PACK.capacity_mah == 2500.0 and cells.MOUSE_PACK.v_nominal == 1.5
    assert cells.KEYBOARD_PACK.wh == pytest.approx(3.3)
    assert cells.MOUSE_PACK.wh == pytest.approx(3.75)


def test_the_cell_counts_are_dells():
    assert (cells.KEYBOARD_CELL_COUNT, cells.MOUSE_CELL_COUNT) == (2, 1)


def test_bad_cells_are_refused():
    with pytest.raises(ValueError):
        cells.Cell("x", 0.0, 1.5, 0.8)
    with pytest.raises(ValueError):
        cells.Cell("x", 100.0, 1.5, 1.5)
    with pytest.raises(ValueError):
        cells.Pack(cells.AA, 0)


# --- the spec's pinned values ------------------------------------------------


def test_36_months_implies_41_8_and_95_1_microamps():
    """Spec: 41.8 uA and 95.1 uA."""
    assert load.implied_ua(1100.0) == pytest.approx(41.8, abs=0.05)
    assert load.implied_ua(2500.0) == pytest.approx(95.1, abs=0.05)
    # By hand: capacity over the hours in 36 months of 30.44 days.
    assert load.implied_ua(1100.0) == pytest.approx(1100.0 / (36 * 30.44 * 24) * 1000)


@pytest.mark.parametrize("kwargs, spec_months", [
    (dict(), 37.2),
    (dict(keystrokes=20_000.0), 36.3),
    (dict(active_days=7.0), 27.5),
    (dict(awake_ua=300.0), 19.8),
])
def test_the_keyboard_table(kwargs, spec_months):
    """Spec: 37.2 / 36.3 / 27.5 / 19.8 months, pinned within 0.5; the
    arithmetic lands within 0.05 of each."""
    assert load.keyboard_months(**kwargs) == pytest.approx(spec_months, abs=0.05)


@pytest.mark.parametrize("move_h, spec_months", [
    (0.25, 50.6), (0.5, 34.8), (1.0, 21.5), (2.0, 12.1),
])
def test_the_mouse_table(move_h, spec_months):
    """Spec: 50.6 / 34.8 / 21.5 / 12.1 months."""
    assert load.mouse_months(move_h) == pytest.approx(spec_months, abs=0.05)


def test_doubling_the_keystrokes_moves_the_keyboard_under_3_percent():
    base = load.keyboard_months()
    doubled = load.keyboard_months(keystrokes=2 * load.KEYSTROKES)
    assert 0.0 < 1.0 - doubled / base < 0.03


def test_staying_awake_over_the_weekend_costs_about_a_quarter():
    base = load.keyboard_months()
    typed = load.keyboard_months(active_days=7.0)
    idle = load.keyboard_months(active_days=7.0, typing_days=5.0)
    assert 1.0 - typed / base == pytest.approx(0.26, abs=0.005)
    assert 1.0 - idle / base == pytest.approx(0.254, abs=0.005)
    # Typed on or merely awake: a fifth of a month apart.
    assert idle - typed == pytest.approx(0.2, abs=0.05)


def test_the_movement_that_gives_the_mouse_36_months_is_0_47_hours():
    """Spec: 0.47 h a day, about 28 minutes."""
    hours = load.mouse_move_h_for()
    assert hours == pytest.approx(0.47, abs=0.005)
    assert hours * 60 == pytest.approx(28.4, abs=0.1)
    assert load.mouse_months(hours) == pytest.approx(36.0, abs=1e-9)


def test_the_keyboard_reaches_36_months_at_8_3_hours_awake():
    """Spec: 8.3 h awake."""
    hours = load.keyboard_awake_h_for()
    assert hours == pytest.approx(8.3, abs=0.05)
    assert load.keyboard_months(awake_h=hours) == pytest.approx(36.0, abs=1e-9)


def test_keystrokes_are_about_2_5_percent_of_the_default_week():
    """Spec: "about 2.5 %". The arithmetic gives 2.45 %."""
    assert load.keystroke_share() == pytest.approx(0.0245, abs=0.0005)


def test_an_hour_awake_is_45_000_keystrokes():
    assert load.keystrokes_per_awake_hour() == 45_000.0
    assert load.Q_KEY_UC == 12.0


def test_the_fleet_of_1000_desks():
    """Spec: about 650 AAA and about 990 AA a year at two hours of movement."""
    aaa = load.cells_per_year(2, load.keyboard_months(), 1000)
    aa = load.cells_per_year(1, load.mouse_months(2.0), 1000)
    assert aaa == pytest.approx(646, abs=1)
    assert aa == pytest.approx(989, abs=1)


# --- second routes ------------------------------------------------------------


def test_the_default_keyboard_week_by_hand():
    week = load.keyboard_week()
    assert week.awake == pytest.approx(5 * 8 * 0.150)
    assert week.asleep == pytest.approx((5 * 16 + 2 * 24) * 0.005)
    assert week.keystrokes == pytest.approx(5 * 10_000 * 12e-6 / 3.6)
    assert week.total == pytest.approx(6.806667, abs=1e-6)


def test_the_default_mouse_week_by_hand():
    k = 3.0 / (1.5 * 0.85)
    weekday = k * (0.5 * 1.8 + 7.5 * 0.05 + 16 * 0.005)
    weekend = k * 24 * 0.005
    assert load.boost_factor() == pytest.approx(k)
    assert load.mouse_day().total == pytest.approx(weekday)
    assert load.mouse_week().total == pytest.approx(5 * weekday + 2 * weekend)


def test_the_boost_loss_is_the_efficiency_applied_to_the_ideal_draw():
    day = load.mouse_day()
    ideal = day.moving + day.idle + day.asleep
    assert day.boost_loss == pytest.approx(ideal * (1 / 0.85 - 1))
    # An ideal converter doubles the charge: 1.5 V in, 3 V out.
    assert load.boost_factor(1.0) == 2.0
    assert load.mouse_day(eta=1.0).boost_loss == 0.0


@pytest.mark.parametrize("claim", [12.0, 24.0, 36.0, 48.0])
def test_the_break_even_hours_invert_the_months(claim):
    assert load.mouse_months(load.mouse_move_h_for(claim)) == pytest.approx(claim)
    if claim >= 24:
        assert load.keyboard_months(awake_h=load.keyboard_awake_h_for(claim)) == pytest.approx(claim)


def test_months_fall_as_hours_rise():
    kb = [load.keyboard_months(awake_h=h) for h in (0, 4, 8, 12, 16, 24)]
    mouse = [load.mouse_months(m) for m in (0, 0.25, 0.5, 1, 2, 4, 8)]
    assert kb == sorted(kb, reverse=True) and len(set(kb)) == len(kb)
    assert mouse == sorted(mouse, reverse=True) and len(set(mouse)) == len(mouse)


def test_the_mouse_runs_out_before_the_keyboard_above_about_26_minutes():
    """Both on the default week: the lives cross where the mouse's equals
    the keyboard's 37.2 months."""
    cross = load.mouse_move_h_for(load.keyboard_months())
    assert cross * 60 == pytest.approx(26.5, abs=0.5)
    assert load.mouse_months(cross + 0.01) < load.keyboard_months() < load.mouse_months(cross - 0.01)


def test_the_lesson_survives_a_factor_of_two_in_each_estimate():
    """Spec, Risks: awake time dominates and typing does not, across a factor
    of two either way in the awake current and the keystroke charge."""
    for awake_ua in (75.0, 150.0, 300.0):
        for q in (6.0, 12.0, 24.0):
            week = load.keyboard_week(awake_ua=awake_ua, q_key_uc=q)
            assert week.awake > 5 * week.keystrokes, (awake_ua, q)
            assert week.keystrokes / week.total < 0.10, (awake_ua, q)


def test_bad_inputs_are_refused():
    for call in (
        lambda: load.keyboard_day(awake_h=25.0),
        lambda: load.keyboard_day(keystrokes=-1.0),
        lambda: load.keyboard_week(active_days=8.0),
        lambda: load.keyboard_week(active_days=5.0, typing_days=6.0),
        lambda: load.mouse_day(move_h=9.0, awake_h=8.0),
        lambda: load.boost_factor(eta=0.0),
        lambda: load.months(0.0, 1.0),
        lambda: load.months(1.0, 0.0),
        lambda: load.implied_ua(1100.0, 0.0),
        lambda: load.mouse_move_h_for(1.0),
        lambda: load.keyboard_awake_h_for(1.0),
        lambda: load.cells_per_year(0, 12.0),
    ):
        with pytest.raises(ValueError):
            call()


# --- whose numbers ------------------------------------------------------------


def test_every_constant_says_whose_it_is():
    ids = [c.id for c in load.CONSTANTS]
    assert len(ids) == len(set(ids))
    for c in load.CONSTANTS:
        assert c.reason.strip(), c.id
        if c.estimated:
            assert "The twin's estimate" in c.reason, c.id
        else:
            assert "Dell US product page" in c.reason or "definition" in c.reason, c.id


def test_dells_figures_are_the_ones_on_the_page():
    dells = {c.id: c.value for c in load.CONSTANTS if "Dell US product page" in c.reason and not c.estimated}
    assert dells == {"claim-months": 36.0, "keyboard-cells": 2.0, "mouse-cells": 1.0}
    assert "usage model" in load.CLAIM_FOOTNOTE and "Apr 2024" in load.CLAIM_FOOTNOTE


def test_no_capacity_or_current_is_presented_as_dells():
    by_id = {c.id: c for c in load.CONSTANTS}
    for cid in ("aaa-mah", "aa-mah", "cell-cutoff", "kb-awake", "sleep", "q-key", "mouse-move",
                "mouse-idle", "rail", "boost-eta", "awake-h", "keystrokes", "move-h", "active-days"):
        assert by_id[cid].estimated, cid
