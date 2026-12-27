"""How hot the 64 optics run, and what the fans pay (DCI-158)."""

from __future__ import annotations

import importlib.util
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.engine import simulate
from app.main import app as api
from app.thermal import (
    DEFAULT,
    EXHAUST,
    INPUT_TABLE,
    INTAKE,
    ORIENTATIONS,
    annual_fan_kwh,
    case_temp,
    case_temp_slope,
    exhaust_minimiser,
    fan_speed_for,
    fan_watts,
    inlet_ceiling,
    intake_speed_closed_form,
    preheat,
    thermal,
)
from twinkit.testing import assert_engine_is_pure

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "thermal_tables.py"
_spec = importlib.util.spec_from_file_location("thermal_tables", SCRIPT)
INDEPENDENT = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(INDEPENDENT)

TEMPS = [15 + 0.5 * i for i in range(71)]  # 15 to 50 °C in 0.5 K steps


def test_the_energy_balance_closes():
    d = DEFAULT
    assert d.asic_board_w + d.fan_max_w + 64 * d.module_w + d.psu_loss_w == pytest.approx(4987)


def test_intake_closed_form_matches_bisection():
    for t in TEMPS:
        closed = intake_speed_closed_form(t)
        found = fan_speed_for(t, INTAKE)
        assert (closed is None) == (found is None), t
        if closed is not None:
            assert found == pytest.approx(closed, abs=1e-9)


def test_exhaust_is_decreasing_on_the_fan_range_and_its_minimum_is_outside():
    s_min = exhaust_minimiser()
    assert s_min == pytest.approx(1.87, abs=0.01)
    assert case_temp_slope(s_min, EXHAUST) == pytest.approx(0, abs=1e-9)
    grid = [i / 1000 for i in range(1, 1001)]
    temps = [case_temp(s, 27.0, EXHAUST) for s in grid]
    assert all(a > b for a, b in zip(temps, temps[1:]))
    # Convex: second differences are positive.
    assert all(temps[i - 1] - 2 * temps[i] + temps[i + 1] > 0 for i in range(1, len(temps) - 1))


def test_when_the_minimum_falls_inside_faster_fans_heat_the_optics():
    """With a fan wall five times as hungry, the fans' own heat outweighs
    the extra flow above s_min, and the controller must not exceed it."""
    hot = replace(DEFAULT, fan_max_w=4_000.0, module_w=10.0)
    s_min = exhaust_minimiser(hot)
    assert s_min < 1
    assert case_temp(1.0, 20.0, EXHAUST, hot) > case_temp(s_min, 20.0, EXHAUST, hot)
    s = fan_speed_for(20.0, EXHAUST, hot)
    assert s is not None and s <= s_min


@pytest.mark.parametrize("orientation", ORIENTATIONS)
def test_fan_speed_is_the_least_feasible_or_none_above_the_ceiling(orientation):
    ceiling = inlet_ceiling(orientation)
    for t in TEMPS:
        s = fan_speed_for(t, orientation)
        if t > ceiling + 1e-9:
            assert s is None, t
            continue
        assert s is not None and 0 < s <= 1, t
        assert case_temp(s, t, orientation) <= DEFAULT.t_max_c + 1e-6
        if s > 1e-3:
            assert case_temp(s - 1e-6, t, orientation) > DEFAULT.t_max_c - 1e-3


def test_the_ceilings():
    assert inlet_ceiling(INTAKE) == pytest.approx(45.0)
    assert inlet_ceiling(EXHAUST) == pytest.approx(35.3, abs=0.05)


def test_the_independent_grid_search_reproduces_the_table():
    for row in INDEPENDENT.table():
        for name, orientation in (("intake", INTAKE), ("exhaust", EXHAUST)):
            s = fan_speed_for(row["t_in"], orientation)
            theirs = row[name]
            assert (s is None) == (theirs is None), (row, name)
            if s is not None:
                assert s == pytest.approx(theirs[0], abs=0.01)
                assert fan_watts(s) == pytest.approx(theirs[1], abs=1.0)


def test_the_worked_table():
    got = {t: tuple(None if (s := fan_speed_for(t, o)) is None else round(fan_watts(s))
                    for o in ORIENTATIONS)
           for t in (20, 25, 27, 30, 35, 40, 45)}
    assert got == {20: (59, 183), 25: (88, 273), 27: (105, 325), 30: (137, 434),
                   35: (227, 766), 40: (404, None), 45: (800, None)}
    assert preheat(fan_speed_for(27, EXHAUST)) == pytest.approx(11.2, abs=0.05)


def test_exhaust_at_35_sits_in_the_band_of_dells_gap():
    """A consistency check, not a calibration: the model's worst-case fan
    draw is close to the 780 W between Dell's two maximum figures."""
    assert 735 <= fan_watts(fan_speed_for(35, EXHAUST)) <= 800


def test_the_orientation_result_holds_when_the_estimates_move():
    for field in ("module_w", "fan_max_w", "vmax_m3_s", "r1_k_per_w", "n", "psu_loss_fraction"):
        for f in (0.8, 1.25):
            inp = replace(DEFAULT, **{field: getattr(DEFAULT, field) * f})
            s_in, s_ex = fan_speed_for(27, INTAKE, inp), fan_speed_for(27, EXHAUST, inp)
            if s_ex is None:
                continue  # exhaust cannot serve 27 °C at all: the result holds a fortiori
            assert s_in is not None and fan_watts(s_in, inp) < fan_watts(s_ex, inp), (field, f)
    laminar = replace(DEFAULT, n=0.5)
    assert [round(fan_watts(fan_speed_for(27, o, laminar))) for o in ORIENTATIONS] == [31, 229]
    at35 = [round(fan_watts(fan_speed_for(35, INTAKE, replace(DEFAULT, module_w=w))))
            for w in (16, 20, 30)]
    assert at35 == [42, 98, 449]


def test_annual_energy_and_the_fleet():
    one_bin = [(27.0, 8_760)]
    gap = annual_fan_kwh(one_bin, EXHAUST) - annual_fan_kwh(one_bin, INTAKE)
    assert gap == pytest.approx((fan_watts(fan_speed_for(27, EXHAUST))
                                 - fan_watts(fan_speed_for(27, INTAKE))) * 8.76)
    assert annual_fan_kwh([(40.0, 1.0)], EXHAUST) is None
    body = thermal()
    assert body.fleet_switches == 768 and body.fl_gap_w == 780
    assert body.fleet_orientation_mwh_year == pytest.approx(768 * 220 * 8.76 / 1000, abs=0.1)


def test_every_input_has_a_source_and_only_dells_are_unestimated():
    body = thermal()
    assert len(body.inputs) == len(INPUT_TABLE)
    for i in body.inputs:
        assert i.source.strip()
        assert i.estimated == (not i.source.startswith("Dell"))
        assert i.estimated == i.source.startswith(("estimate", "by difference", "typical", "turbulent"))


def test_the_endpoint_and_the_unchanged_trace():
    body = TestClient(api).get("/api/thermal").json()
    r27 = next(r for r in body["rows"] if r["tIn"] == 27)
    assert r27["exhaustFanW"] > r27["intakeFanW"]
    assert "Fans only" in body["note"]
    assert body["intakeCeilingC"] == 45.0 and body["exhaustCeilingC"] == 35.3
    fabric = TestClient(api).get("/api/fabric").json()
    assert "thermal" not in fabric and len(fabric["trace"]) == len(simulate())


def test_thermal_module_is_pure():
    import app.thermal as module

    assert_engine_is_pure(module)
