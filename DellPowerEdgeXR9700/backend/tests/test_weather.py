"""The shell balance in sun and wind (DCI-188): the calibration, the closure,
the two tables, and what the default trace kept."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from app import engine, weather
from app.engine import (
    A_CONV_M2,
    ORIENTATIONS,
    PAINTS,
    R_IN_K_PER_W,
    R_PLATE_K_PER_W,
    SOLAR_RISE_C,
    WINDS_MS,
    max_ambient_c,
    simulate,
    weather_replay,
)
from app.main import app as api
from twinkit.testing import assert_engine_is_pure

ROOT = pathlib.Path(__file__).resolve().parents[3]
TOOL = ROOT / "tools" / "xr9700_shell_tables.py"
Q, SOC = 390, 240


@pytest.fixture(scope="module")
def tool() -> dict:
    out = subprocess.run([sys.executable, str(TOOL), "--json"], check=True,
                         capture_output=True, text=True).stdout
    return json.loads(out)


def _peak(paint: str, orientation: str, wind: float, profile: str = "ashrae",
          sun: bool = True, t_max: float = 46.0) -> float:
    day = weather.DesignDay(wind_ms=wind, profile=profile, t_max_c=t_max)
    shell = engine._shell_for(paint, orientation)
    return weather.design_day_peak(Q, SOC, R_PLATE_K_PER_W, day, shell,
                                   sun=sun).silicon_c


def test_the_weather_module_is_pure():
    assert_engine_is_pure(weather)


def test_calibration_reproduces_the_old_resistance_in_the_reference_breeze():
    assert A_CONV_M2 == pytest.approx(2.24, abs=0.005)
    day = weather.DesignDay(wind_ms=1.0)
    t_shell = weather.shell_temperature(Q, 46.0, day, engine._shell_for("gray", "ew"))
    assert t_shell + Q * R_IN_K_PER_W + SOC * R_PLATE_K_PER_W == pytest.approx(84.70, abs=0.005)


def test_the_legacy_constant_still_reproduces_the_old_afternoon():
    assert round(46.0 + SOLAR_RISE_C + Q * 0.05 + SOC * 0.08, 1) == 92.7


@pytest.mark.parametrize("paint", list(PAINTS))
@pytest.mark.parametrize("orientation", ORIENTATIONS)
@pytest.mark.parametrize("wind", list(WINDS_MS.values()))
def test_energy_closes_at_every_quarter_hour(paint, orientation, wind):
    day = weather.DesignDay(wind_ms=wind)
    shell = engine._shell_for(paint, orientation)
    for p in weather.design_day(Q, SOC, R_PLATE_K_PER_W, day, shell):
        out = weather.heat_out_w(p.shell_c, p.air_c, wind, shell)
        assert out == pytest.approx(Q + p.sun_w, abs=0.01)


def test_no_sun_at_night_and_the_sun_is_monotone_in_paint():
    day = weather.DesignDay()
    for hour in (0, 2, 4, 21, 23):
        assert weather.sun_position(day, hour) is None
        assert weather.absorbed_sun_w(day, engine._shell_for("dark", "ew"), hour) == 0
    watts = [weather.absorbed_sun_w(day, engine._shell_for(p, "ew"), 15)
             for p in ("white", "gray", "dark")]
    assert watts == sorted(watts) and watts[0] > 0


def test_silicon_falls_with_wind_and_rises_with_darker_paint():
    for orientation in ORIENTATIONS:
        for paint in PAINTS:
            by_wind = [_peak(paint, orientation, v) for v in (0.0, 0.5, 1.0, 3.0)]
            assert by_wind == sorted(by_wind, reverse=True)
        by_paint = [_peak(p, orientation, 1.0) for p in ("white", "gray", "dark")]
        assert by_paint == sorted(by_paint)


def test_the_sun_stands_where_it_should():
    """Solar noon at 33.4° N in June: about 10° from the zenith, due south;
    east in the morning, west in the afternoon."""
    day = weather.DesignDay()
    zenith, azimuth = weather.sun_position(day, 12)
    assert zenith == pytest.approx(33.4 - 23.45, abs=0.01)
    assert azimuth == pytest.approx(180, abs=0.01)
    assert 0 < weather.sun_position(day, 8)[1] < 180
    assert 180 < weather.sun_position(day, 16)[1] < 360


@pytest.mark.parametrize("profile", ["cosine", "ashrae"])
def test_the_twin_agrees_with_the_independent_tool(tool, profile):
    table = tool[profile]
    for row in table["peak"]:
        for orientation in ORIENTATIONS:
            got = _peak(row["paint"], orientation, row["wind"], profile)
            assert got == pytest.approx(row[orientation], abs=0.051), (row, orientation)
    for wind, silicon in table["noSun"].items():
        assert _peak("gray", "ew", float(wind), profile, sun=False) == pytest.approx(silicon, abs=0.051)
    if profile == "ashrae":  # the engine's ceiling function runs on this day
        for wind_id, ms in WINDS_MS.items():
            for paint in PAINTS:
                got = max_ambient_c(engine._HOT, True, paint, "ew", wind_id)
                assert got == pytest.approx(table["hottestDay"][f"{ms:g}"][paint], abs=0.11)


def test_the_tool_reproduces_the_spec_tables_as_written(tool):
    """DCI-188's own numbers, which left the ground light off the bottom face."""
    t = tool["asSpecified"]
    assert [(r["wind"], r["paint"], r["ns"], r["ew"], r["sunK"]) for r in t["peak"]] == [
        (1.0, "white", 85.8, 86.2, 1.5), (1.0, "gray", 86.9, 87.7, 3.0),
        (1.0, "dark", 88.8, 90.1, 5.4), (0.0, "white", 94.6, 95.2, 2.3),
        (0.0, "dark", 99.2, 101.1, 8.2), (3.0, "dark", 80.6, 81.5, 3.2),
    ]
    assert t["noSun"] == {"0": 92.96, "1": 84.7, "3": 78.28}
    assert t["hottestDay"] == {
        "0": {"white": 45.8, "gray": 43.5, "dark": 39.9},
        "1": {"white": 54.5, "gray": 53.1, "dark": 50.7},
        "3": {"white": 61.4, "gray": 60.5, "dark": 59.2},
    }
    assert tool["darkSunWattsAt15"] == {"asSpecified": 133, "corrected": 140}


def test_the_corrected_tables(tool):
    t = tool["ashrae"]
    assert [(r["ns"], r["ew"]) for r in t["peak"]] == [
        (86.0, 86.3), (87.3, 87.9), (89.3, 90.4), (94.9, 95.4), (99.9, 101.6), (81.0, 81.7),
    ]
    assert t["hottestDay"] == {
        "0": {"white": 45.6, "gray": 43.3, "dark": 39.5},
        "1": {"white": 54.4, "gray": 52.9, "dark": 50.5},
        "3": {"white": 61.3, "gray": 60.4, "dark": 59.0},
    }


def test_calm_air_costs_more_than_any_paint_in_a_breeze():
    r = weather_replay()
    sun_at_breeze = [
        next(w for w in weather_replay(p, o).winds if w.wind == "breeze").sun_cost_k
        for p in PAINTS for o in ORIENTATIONS
    ]
    assert r.calm_cost_k == pytest.approx(8.3, abs=0.05)
    assert r.calm_cost_k > max(sun_at_breeze)


def test_the_rating_holds_with_a_breeze_and_fails_dark_in_still_air():
    for paint in PAINTS:
        for orientation in ORIENTATIONS:
            assert max_ambient_c(engine._HOT, True, paint, orientation, "breeze") > 46
    assert max_ambient_c(engine._HOT, True, "dark", "ew", "calm") == pytest.approx(39.5, abs=0.1)
    # Dead calm: only a near-white box with its broad faces north-south makes it.
    holds = [(p, o) for p in PAINTS for o in ORIENTATIONS
             if max_ambient_c(engine._HOT, True, p, o, "calm") >= 46]
    assert holds == [("white", "ns")]


def test_the_box_follows_the_weather():
    """Explicit Euler over two design days against the quasi-steady peak."""
    day = weather.DesignDay()
    shell = engine._shell_for("gray", "ew")
    dt, t_shell, best = 30.0, weather.shell_temperature(Q, weather.air_temperature_c(day, 0), day, shell), None
    for i in range(int(2 * 86400 / dt)):
        hour = (i * dt / 3600) % 24
        air = weather.air_temperature_c(day, hour)
        q = Q + weather.absorbed_sun_w(day, shell, hour)
        t_shell += dt * (q - weather.heat_out_w(t_shell, air, 1.0, shell)) / shell.heat_capacity_j_per_k
        silicon = t_shell + Q * R_IN_K_PER_W + SOC * R_PLATE_K_PER_W
        if i * dt >= 86400 and (best is None or silicon > best[0]):
            best = (silicon, hour)
    steady = engine.hot_peak()
    assert best[0] == pytest.approx(steady.silicon_c, abs=0.05)
    assert abs(best[1] - steady.solar_hour) <= 0.05  # three minutes


def test_only_the_sunlit_step_moved_and_only_it_carries_weather():
    trace = simulate()
    assert [(s.phase, s.coolant_c, s.silicon_c, s.pump_percent)
            for s in trace if not s.sun_on_shell] == [
        ("off", -40.0, -40.0, 0), ("standby", -40.0, -40.0, 0), ("preheat", 0.0, 0.0, 0),
        ("boot", 45.0, 53.8, 10), ("onair", 45.0, 58.6, 16), ("load", 45.0, 64.2, 77),
        ("evening", 49.5, 68.7, 100),
    ]
    keys = {"sunWatts", "skyC", "shellC", "windMs", "paint", "orientation"}
    for s in trace:
        wire = s.model_dump(mode="json", by_alias=True)
        assert keys <= set(wire) if s.sun_on_shell else not keys & set(wire), s.phase
        assert s.shell_watts in (0, s.inside_watts)


def test_the_default_replay_is_the_hot_step():
    hot = next(s for s in simulate() if s.phase == "hotday")
    state = weather_replay().state
    for field in ("ambient_c", "coolant_c", "silicon_c", "headroom_c", "pump_percent",
                  "shell_watts", "inside_watts", "sun_watts", "shell_c", "sky_c"):
        assert getattr(state, field) == getattr(hot, field), field
    assert hot.ambient_c == 46.0


def test_the_weather_route():
    client = TestClient(api)
    body = client.get("/api/weather?paint=dark&wind=calm").json()
    assert body["state"]["headroomC"] < 0
    assert body["state"]["outsideAirThroughEnclosureCfm"] == 0
    assert len(body["day"]) == 96
    assert client.get("/api/weather?paint=puce").status_code == 422
