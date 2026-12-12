"""The cold shift and the cold tables (DCI-218, spec_cold.md).

Every table is pinned to the catalog item's figures and held to the
independent integrator in ``tools/rugged_cold_tables.py``."""

from __future__ import annotations

import importlib.util
import pathlib

import pytest
from fastapi.testclient import TestClient

from twinkit.battery import cold
from twinkit.testing import assert_engine_is_pure

import app.cold_shift
from app.anatomy import ANATOMY
from app.cold_shift import (
    AMBIENT_C,
    BOOT_W,
    HEAT_CASES,
    MODEL,
    SPARES,
    caveats,
    cases,
    cold_tables,
    run_cold,
    spare_temp,
)
from app.leveling import LEVELS
from app.main import app as api

TOOL = pathlib.Path(__file__).resolve().parents[3] / "tools" / "rugged_cold_tables.py"
_spec = importlib.util.spec_from_file_location("rugged_cold_tables", TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

TABLES = cold_tables()

# ambient: (hours, Wh) at 8.5 W f0, 8.5 W f.25, 17 W f0, 17 W f.25, 26 W f0
SOAK = {
    25: ((6.21, 52.8), (6.23, 52.9), (3.06, 52.1), (3.09, 52.6), (1.98, 51.4)),
    0: ((6.03, 51.3), (6.11, 51.9), (2.91, 49.5), (3.02, 51.3), (1.85, 48.1)),
    -10: ((5.85, 49.7), (5.99, 50.9), (2.77, 47.1), (2.94, 50.0), (1.75, 45.5)),
    -20: ((5.52, 46.9), (5.77, 49.0), (2.56, 43.6), (2.82, 48.0), (1.58, 41.0)),
    -29: ((4.91, 41.8), (5.43, 46.1), (0, 0), (0, 0), (0, 0)),
}


def test_engine_is_pure():
    assert_engine_is_pure(app.cold_shift, also_ban=("random",))


def test_the_resistance_table():
    want = {25: (0.110, 294.5, 181.6, 135.0), 0: (0.348, 93.2, 57.5, 42.7),
            -10: (0.609, 53.2, 32.8, 24.4), -20: (1.127, 28.7, 17.7, 13.2),
            -29: (2.064, 15.7, 9.7, 7.2)}
    for row in TABLES.resistance:
        r, full, half, fifth = want[int(row.temp_c)]
        assert row.resistance_ohm == pytest.approx(r, abs=0.0005)
        for got, expected in ((row.avail_full_w, full), (row.avail_half_w, half),
                              (row.avail_fifth_w, fifth)):
            assert got == pytest.approx(expected, abs=0.051)
        assert tool.ohms(row.temp_c, tool.BASE) == pytest.approx(row.resistance_ohm, abs=1e-4)


def test_the_cold_soak_table_and_the_second_integrator():
    assert len(TABLES.cold_soak) == 25
    for i, row in enumerate(TABLES.cold_soak):
        hours, wh = SOAK[int(row.ambient_c)][i % 5]
        assert row.hours == pytest.approx(hours, abs=0.005), row
        assert row.delivered_wh == pytest.approx(wh, abs=0.05), row
        h2, wh2 = tool.run(row.watts, row.ambient_c, row.heat_share)
        assert row.hours == pytest.approx(h2, abs=0.01), row
        assert row.delivered_wh == pytest.approx(wh2, abs=0.1), row
    assert TABLES.cold_soak[-1].limit == "collapse"


def test_the_warm_spare_table():
    want = [(4.96, None), (5.47, None), (2.00, 34.0), (2.71, 46.0)]
    for row, (hours, wh) in zip(TABLES.warm_spare, want):
        assert row.hours == pytest.approx(hours, abs=0.006)
        if wh:
            assert row.delivered_wh == pytest.approx(wh, abs=0.05)
        h2, wh2 = tool.run(row.watts, -29.0, row.heat_share, start=30.0)
        assert row.hours == pytest.approx(h2, abs=0.01)
        assert row.delivered_wh == pytest.approx(wh2, abs=0.1)


def test_thresholds_and_cooling_times():
    assert [c.threshold_c for c in TABLES.cooling] == pytest.approx([-21.54, -27.86], abs=0.005)
    assert [c.minutes for c in TABLES.cooling] == pytest.approx([31.0, 59.1], abs=0.06)
    for c in TABLES.cooling:
        assert c.threshold_c == pytest.approx(tool.threshold(c.watts), abs=0.01)
        assert c.minutes == pytest.approx(tool.cooling_minutes(c.watts), abs=0.05)


def test_warming_at_the_cab_load():
    none, quarter = TABLES.warming
    assert none.minutes_to_outdoor_watts == pytest.approx(6.9, abs=0.05)
    assert quarter.minutes_to_outdoor_watts == pytest.approx(1.8, abs=0.05)
    assert none.most_watts == pytest.approx(17.8, abs=0.05) and none.most_watts < BOOT_W
    assert quarter.most_watts == pytest.approx(25.3, abs=0.05) and quarter.most_watts < BOOT_W


def test_the_sensitivity_table():
    want = [(-27.9, -21.5, 2.00), (-34.9, -27.9, 2.43), (-22.3, -16.5, 1.45),
            (-30.4, -24.3, 2.26), (-23.7, -17.1, 1.50), (-27.9, -21.5, 2.59),
            (-27.9, -21.5, 1.21), (-27.9, -21.5, 2.00)]  # last: Dell's 0.265 kg
    for row, (outdoor, boot, hours) in zip(TABLES.sensitivity, want, strict=True):
        assert row.outdoor_threshold_c == pytest.approx(outdoor, abs=0.05)
        assert row.boot_threshold_c == pytest.approx(boot, abs=0.05)
        assert row.warm_spare_hours == pytest.approx(hours, abs=0.006)
        assert row.boot_threshold_c > AMBIENT_C, "no row boots a cold-soaked pack at -29 °C"


def test_spare_temperatures():
    assert spare_temp("pocket") == 30.0
    assert spare_temp("vehicle20") == pytest.approx(-13.45, abs=0.01)
    assert spare_temp("vehicle90") == pytest.approx(-28.85, abs=0.01)


@pytest.mark.parametrize("spare", SPARES)
@pytest.mark.parametrize("case", HEAT_CASES)
def test_the_cold_ledger_closes(spare, case):
    """For every pack: 53.5 Wh = delivered + lost in its resistance + left."""
    states = run_cold(spare, case)
    spent: dict[str, float] = {}
    left: dict[str, float] = {}
    for s in states:
        for bay in ("left", "right"):
            name = getattr(s, f"{bay}_bay_pack")
            drawn = getattr(s, f"{bay}_bay_drawn_wh")
            if name is None:
                assert drawn == 0, "nothing is drawn from an open bay"
                continue
            spent[name] = spent.get(name, 0.0) + drawn + getattr(s, f"{bay}_bay_loss_wh")
            left[name] = getattr(s, f"{bay}_bay_wh")
    for name in left:
        assert spent[name] + left[name] == pytest.approx(53.5, abs=0.05), (name, case)
    # Energy the schedule asked for is delivered or unserved.
    asked = sum(s.system_watts * s.duration_seconds / 3600 for s in states)
    supplied = sum(s.left_bay_drawn_wh + s.right_bay_drawn_wh + s.unserved_wh for s in states)
    assert supplied == pytest.approx(asked, abs=0.01)


@pytest.mark.parametrize("spare", SPARES)
def test_no_stretch_is_supplied_past_what_the_pack_can_give(spare):
    for s in run_cold(spare):
        if s.supplying_bay == "none":
            continue
        temp = getattr(s, f"{s.supplying_bay}_bay_temp_c")
        soc = getattr(s, f"{s.supplying_bay}_bay_soc")
        assert temp is not None and cold.p_avail(MODEL, cold.PackState(soc, temp)) >= s.system_watts - 0.1


def test_what_the_full_run_finds():
    """The verdict turns on where the laptop's heat goes."""
    by_case = {c.id: c for c in cases("pocket")}
    assert by_case["none"].power_lost_at_seconds == 10830  # the moment work moves outdoors
    assert by_case["supplying"].power_lost_at_seconds == 15102
    assert by_case["every"].power_interruptions == 0
    late = {c.id: c for c in cases("vehicle90")}
    assert late["supplying"].delivered_wh < by_case["supplying"].delivered_wh / 2
    assert {c.id: c for c in cases("vehicle20")}["supplying"].delivered_wh == by_case["supplying"].delivered_wh


def test_a_pulled_pack_below_zero_would_refuse_charge():
    notes = [s.charge_note for s in run_cold("pocket") if s.charge_note]
    assert notes == ["charge refused, pack too cold"] * 2


def test_the_copy_names_no_mechanism_dell_does_not():
    text = caveats()[0]
    assert "-20 °C" in text and "does not say what" in text
    for guess in ("heater", "heating", "special cells"):
        assert guess not in " ".join(caveats()).lower()


def test_the_routes():
    client = TestClient(api)
    assert client.get("/api/coldshift?spare=frozen").status_code == 404
    assert client.get("/api/coldshift?model=xr1").status_code == 404
    body = client.get("/api/coldshift?spare=vehicle90").json()
    assert body["spare"] == "vehicle90" and body["bootThresholdC"] == -21.54
    assert {s["activeRegions"] == [] or bool(s["activeRegions"]) for s in body["trace"]} == {True}
    ids = {r.id for r in ANATOMY.regions}
    for s in body["trace"]:
        assert set(s["activeRegions"]) <= ids
        assert "leftBayTempC" in s and "leftBayAvailW" in s
    for level in LEVELS:
        trace = client.get(f"/api/coldshift?level={level}").json()["trace"]
        assert all(s["description"].strip() and s["label"].strip() for s in trace)
    assert client.get("/api/coldtables").json()["capacityAh"] == 4.7644
