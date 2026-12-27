"""DCI-079: free-cooling hours from a year of weather (``app/economizer.py``)."""

from __future__ import annotations

import subprocess
import sys
import typing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import economizer as E
from app.climate_bins import DATA
from app.constants import ECONOMIZER_CONSTANTS
from app.main import app
from app.models import EconomizerRequest, Scenario, StationId
from twinkit.testing import assert_engine_is_pure

CLIENT = TestClient(app)
SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "make_climate_bins.py"
STATIONS = [s["id"] for s in DATA["stations"]]

# The spec's synthetic table: 1 MW, A_dc 6 K, ΔT_fw 10 K, η_c 0.5.
SYNTHETIC = [  # T_req, chiller-off h, chiller-on h, MWh as printed
    (17, 4162, 4598, 203),
    (25, 7234, 1526, 38),
    (32, 8454, 306, 5),
    (40, 8738, 21, 1),
]


@pytest.mark.parametrize("row", SYNTHETIC, ids=lambda r: f"{r[0]}C")
def test_the_synthetic_table(row):
    t, off, on, mwh = row
    y = E.year(E.synthetic_bins(), 1000.0, t, 6.0, 10.0, 0.5)
    assert round(y.chiller_off_h) == off
    # 21.53 h prints as 21 in the spec (8,738 + 21 = 8,759): truncated.
    assert abs(y.trim_h + y.full_chiller_h - on) < 0.6
    assert abs(y.chiller_off_h + y.trim_h + y.full_chiller_h - 8760) < 1e-6
    if t == 40:
        assert y.chiller_mwh < 1          # "under 1 MWh"
    else:
        # The spec's energies are rounded: 202.6 / 38.0 / 4.9 here.
        assert abs(y.chiller_mwh - mwh) <= 0.5, y.chiller_mwh


def test_the_lift_floor_barely_moves_the_synthetic_energy():
    b = E.synthetic_bins()
    raw = E.year(b, 1000.0, 17, 6.0, 10.0, 0.5).chiller_mwh
    floor = E.LIFT_FLOOR_K
    try:
        E.LIFT_FLOOR_K = 0.0
        bare = E.year(b, 1000.0, 17, 6.0, 10.0, 0.5).chiller_mwh
    finally:
        E.LIFT_FLOOR_K = floor
    assert abs(raw - bare) / bare < 0.002


@pytest.mark.parametrize("station", STATIONS)
def test_every_station_is_a_whole_year_with_no_gaps(station):
    s = next(x for x in DATA["stations"] if x["id"] == station)
    assert s["hours"] in (8760, 8784)
    assert sum(b["hours"] for b in s["bins"]) == s["hours"]
    temps = [b["tC"] for b in s["bins"]]
    assert temps == list(range(temps[0], temps[-1] + 1))
    assert s["bins"][0]["hours"] > 0 and s["bins"][-1]["hours"] > 0


@pytest.mark.parametrize("station", ["synthetic"] + STATIONS)
def test_off_hours_rise_and_energy_falls_with_the_required_supply(station):
    bins, *_ = E.station_bins(station)
    c = E.curve(bins, 200.0, 6.0, 8.0, 0.5)
    offs = [h for _, h, _ in c]
    mwh = [m for _, _, m in c]
    assert offs == sorted(offs) and mwh == sorted(mwh, reverse=True)
    warmest = max(b.t_c for b in bins if b.hours > 0)
    total = sum(b.hours for b in bins)
    for t, h, m in c:
        if t - 6.0 >= warmest:
            assert abs(h - total) < 1e-6 and m == 0.0


def test_zero_heat_costs_nothing():
    y = E.year(E.synthetic_bins(), 0.0, 17, 6.0, 10.0, 0.5)
    assert y.chiller_mwh == 0.0


def test_the_station_list_matches_the_model():
    assert set(typing.get_args(StationId)) == {"synthetic", *STATIONS}


def test_the_climate_file_is_what_the_script_derives():
    """Re-bins the cached raw answers (no network) and compares."""
    if not (SCRIPT.parent / "climate_raw").exists():
        pytest.skip("raw weather files not present")
    r = subprocess.run([sys.executable, str(SCRIPT), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_the_source_and_licence_travel_with_the_data():
    assert "CC BY 4.0" in DATA["licence"] and "Open-Meteo" in DATA["licence"]
    assert "not a typical" in DATA["period"]
    for c in ECONOMIZER_CONSTANTS.values():
        assert c.estimated and "http" in c.source or "estimate" in c.source


def test_without_a_request_the_summary_is_unchanged():
    r = CLIENT.post("/api/simulate", json={}).json()
    assert "economizer" not in r["summary"]


def test_moving_the_facility_supply_moves_the_year():
    body = {"economizer": {"station": "london"}}
    cold = CLIENT.post("/api/simulate", json=body).json()["summary"]["economizer"]
    warm = CLIENT.post("/api/simulate", json={
        **body, "environment": {"facilitySupplyC": 30}}).json()["summary"]["economizer"]
    assert cold["tReqC"] == 17 and warm["tReqC"] == 30
    assert warm["chillerOffH"] > cold["chillerOffH"]
    assert warm["chillerMwh"] < cold["chillerMwh"]
    assert "Open-Meteo" in warm["source"] and warm["stationName"].startswith("London")
    assert len(warm["curve"]) == 36


def test_derived_mode_reads_the_exchangers_wide_open_approach():
    r = CLIENT.post("/api/simulate", json={
        "economizer": {"station": "synthetic", "mode": "derived"}}).json()
    eco, last = r["summary"]["economizer"], r["trace"][-1]
    # The 32 °C setpoint less the wide-open approach at 200 kW (about 2.7 K).
    assert 28.5 < eco["tReqC"] < 30.0
    assert last["secSupplyC"] == 32.0


def test_the_module_is_pure():
    assert_engine_is_pure(E)


def test_a_request_round_trips():
    sc = Scenario(economizer=EconomizerRequest(station="phoenix"))
    again = Scenario.model_validate(sc.model_dump(by_alias=True))
    assert again.economizer.station == "phoenix"
