"""The claims page (app/claims.py): Dell's sentences, the constants each
implies, and the labels that keep the two apart."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import cell
from app.claims import CLAIMS, EMPTY_V
from app.engine import simulate
from app.leveling import LEVELS
from app.main import app as api

ROWS = {r.id: r for r in CLAIMS.turbo.rows}


def test_the_runtime_claim_carries_the_fitted_cell():
    r = CLAIMS.runtime
    assert r.dell_text == "The keyboard lasts up to 3 months" and r.days == 90
    assert round(r.capacitance_f) == 223 and round(r.usable_j) == 700
    assert r.usable_wh == pytest.approx(0.195, abs=0.001)
    assert round(r.no_leak_days) == 108 and round(r.leak_cost_days) == 18
    assert r.leak_share == pytest.approx(1 / 6, abs=0.005)
    assert r.load_uw == pytest.approx(63.9, abs=0.05)


def test_the_turbo_table_has_dells_current_read_both_ways():
    assert list(ROWS) == ["cell-0-70", "cell-0-82", "cell-1", "cell-2", "cell-3",
                          "port-0-70", "port-0-82"]
    assert [r.id for r in CLAIMS.turbo.rows if r.dells_figure] == [
        "cell-0-70", "cell-0-82", "port-0-70", "port-0-82"]
    for r in CLAIMS.turbo.rows:
        assert (r.cell_a is None) != (r.cell_w is None), r.id
        assert r.meets_claim == (r.added_j >= CLAIMS.turbo.day_j), r.id
        assert r.days_typing > r.days_at_average, r.id  # a day near the cut-off leaks less


def test_the_two_readings_of_820_milliamps_land_on_opposite_sides_of_the_claim():
    assert not ROWS["cell-0-82"].meets_claim and ROWS["port-0-82"].meets_claim
    assert ROWS["cell-0-82"].added_j == pytest.approx(4.14, abs=0.005)
    assert ROWS["port-0-82"].added_j == pytest.approx(17.42, abs=0.005)
    assert ROWS["port-0-82"].cell_w == pytest.approx(3.485)
    assert ROWS["port-0-82"].days_at_average == pytest.approx(2.24, abs=0.005)
    # What the note says in words.
    for level in LEVELS:
        note = TestClient(api).get(f"/api/claims?level={level}").json()["turbo"]["readingsNote"]
        assert "4 J" in note or "short of a day" in note, level
        assert "Dell" in note


def test_the_round_currents_are_the_specs():
    assert [round(ROWS[i].added_j, 1) for i in ("cell-1", "cell-2", "cell-3")] == [5.1, 10.2, 15.5]
    assert [ROWS[i].meets_claim for i in ("cell-1", "cell-2", "cell-3")] == [False, True, True]
    assert round(ROWS["cell-2"].empty_to_cutoff_s) == 111
    assert ROWS["cell-2"].cutoff_to_full_s / 60 == pytest.approx(3.15, abs=0.005)
    assert CLAIMS.turbo.one_day_cell_a == pytest.approx(1.53, abs=0.005)


def test_the_port_reading_is_the_traces_charger():
    turbo = next(s for s in simulate() if s.phase == "turbo")
    assert ROWS["port-0-82"].added_j == pytest.approx(turbo.step_usable_added_j)
    assert ROWS["port-0-82"].days_typing == pytest.approx(turbo.days_left)
    refill = simulate()[-1]
    assert ROWS["port-0-82"].cutoff_to_full_s < refill.step_charge_s


def test_the_exception_from_a_nearly_empty_cell_adds_nothing():
    t = CLAIMS.turbo
    assert t.empty_v == EMPTY_V == 0.05
    assert t.empty_usable_added_j == 0.0
    assert t.empty_seconds_to_cutoff > t.seconds
    assert round(t.empty_seconds_to_cutoff) == 61


def test_both_mouse_figures_are_shown_and_neither_is_chosen():
    rows = {r.id: r for r in CLAIMS.mouse.rows}
    assert (rows["copy"].days, rows["table"].days) == (45, 60)
    assert "1.5 months" in rows["copy"].dell_text and "2 Month" in rows["table"].dell_text
    assert [round(rows[i].load_at_keyboard_cell_uw) for i in ("copy", "table")] == [140, 102]
    assert [round(rows["copy"].capacitance_low_f), round(rows["copy"].capacitance_high_f)] == [382, 601]
    assert [round(rows["table"].capacitance_low_f), round(rows["table"].capacitance_high_f)] == [510, 801]
    # Each implied cell is larger than the keyboard's, which the prose says.
    for r in rows.values():
        assert r.capacitance_low_f > CLAIMS.runtime.capacitance_f
        got = cell.runtime_days(r.capacitance_low_f, cell.MOUSE_LOAD_LOW_W, cell.BOOST_ETA,
                                cell.leak_resistance_ohm())
        assert got == pytest.approx(r.days)
    assert "does not resolve" in CLAIMS.mouse.explanation
    assert "tbd in P3" in CLAIMS.mouse.charging_note and "11 W" in CLAIMS.mouse.charging_note


def test_the_shape_facts():
    s = CLAIMS.shape
    assert s.below_cutoff_energy_share == pytest.approx(0.137, abs=0.001)
    assert s.below_cutoff_time_share == pytest.approx(0.370, abs=0.001)
    assert s.half_energy_v == pytest.approx(2.036, abs=0.001)
    assert round(s.hybrid_capacitance_f) == 162
    assert s.hybrid_capacitance_f < CLAIMS.runtime.capacitance_f
    assert s.hybrid_below_cutoff_energy_share > s.below_cutoff_energy_share
    assert "what-if" in s.hybrid_note.lower()


def test_every_constant_is_served_with_whose_it_is():
    assert [c.id for c in CLAIMS.constants] == [c.id for c in cell.CONSTANTS]
    for row, c in zip(CLAIMS.constants, cell.CONSTANTS):
        assert row.estimated == c.estimated and row.reason == c.reason
        assert row.origin == ("estimate" if c.estimated else "definition" if c.id == "usb-volts" else "dell")
    by_id = {c.id: c.value for c in CLAIMS.constants}
    assert by_id["keyboard-charge-max"] == "0.82 A"
    assert by_id["leak-a"] == "10 µA" and by_id["boost-eta"] == "85%"
    assert by_id["sleep-w"] == "30 µW" and by_id["active-w"] == "600 µW"


def test_the_endpoint_serves_every_level_with_the_same_numbers():
    client = TestClient(api)
    bodies = {level: client.get(f"/api/claims?level={level}").json() for level in LEVELS}
    assert bodies[1]["intro"] != bodies[5]["intro"]
    assert len(bodies[1]["intro"]) > len(bodies[5]["intro"])
    for level in LEVELS:
        b = bodies[level]
        assert b["turbo"]["rows"] == bodies[3]["turbo"]["rows"]
        assert b["runtime"]["capacitanceF"] == bodies[3]["runtime"]["capacitanceF"]
        assert b["sourceUrl"] == cell.PRODUCT_PAGE and b["readOn"] == "2026-12-18"
        for key in ("explanation", "readingsNote", "exceptionNote"):
            assert b["turbo"][key].strip()
    assert client.get("/api/claims?level=0").status_code == 422
