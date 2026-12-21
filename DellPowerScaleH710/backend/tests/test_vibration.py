"""Fan tones and the H710 pool's write rate (DCI-323).

The chain itself is tested in ``twinkit/tests/test_vibration.py``, against
the independent ``tools/h710_vibration_tables.py``. These tests pin what
this twin serves, the catalog spec's figures beside the ones the Exos X18
manual moved, and that nothing here reaches the trace.
"""

import dataclasses

import pytest
from fastapi.testclient import TestClient

from app import vibration as M
from app.engine import pools, simulate
from app.main import app
from twinkit import vibration as V
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)


def served(drive, forcing):
    return client.get(f"/api/vibration?drive={drive}&forcing={forcing}").json()


def test_module_is_pure():
    assert_engine_is_pure(M)


def test_the_catalog_specs_drive_gives_the_catalog_specs_figures():
    r = M.vibration("no-feed-forward", 3.0)
    # Spec: band 6,370 to 11,480 rpm, worst 7,780 rpm at 1.2 %, 146 MB/s,
    # "5.85 times" the fan power. Computed: 6,368 to 11,480, 7,784, 5.86.
    assert (r.band_low_rpm, r.band_high_rpm) == (6368, 11480)
    assert r.worst.fan_rpm == 7784
    assert r.worst.write_fraction == pytest.approx(0.0122, abs=5e-5)
    assert r.worst.write_ceiling_mbps == pytest.approx(146.1, abs=0.05)
    assert r.band_power_ratio == 5.86
    assert min(row.read_fraction for row in r.sweep) > 0.999
    by_rpm = {row.fan_rpm: row.write_fraction for row in r.sweep}
    assert by_rpm[6000] == pytest.approx(0.969, abs=0.0006)
    assert by_rpm[7000] == pytest.approx(0.243, abs=0.0006)
    assert by_rpm[12000] == pytest.approx(0.932, abs=0.0006)


def test_the_hot_aisle_case_the_spec_describes():
    """Inlet rises, the curve asks for 7,700 rpm, the write runs at about
    150 MB/s; holding the band's low edge brings it back to 10,800."""
    r = M.vibration("no-feed-forward", 3.0)
    d = next(x for x in r.demands if x.fan_rpm == 7700)
    assert d.inlet_c == 34.25 and M.demanded_rpm(34.25) == 7700
    assert d.write_ceiling_mbps == pytest.approx(151.6, abs=0.05)  # 146 is at 7,784
    cool = next(c for c in d.choices if c.drive_max_c == 60)
    hot = next(c for c in d.choices if c.drive_max_c == 45)
    assert (cool.choice, cool.run_rpm, cool.write_ceiling_mbps) == ("hold-low", 6368, 10800.0)
    assert cool.drive_temp_c == 45.6 and cool.fan_power_ratio == 0.57
    assert (hot.choice, hot.run_rpm, hot.write_ceiling_mbps) == ("jump-high", 11480, 10800.0)
    assert hot.fan_power_ratio == 3.31
    for x in r.demands:
        for c in x.choices:
            assert not (r.band_low_rpm < c.run_rpm < r.band_high_rpm)
            assert c.write_fraction >= 0.9 - 1e-4


def test_the_manuals_figures_move_the_answer():
    """The Exos X18 manual: 482 ktracks/in and more than 90 % of write
    throughput at 12.5 rad/s^2 of random rotary vibration. A drive fitted to
    that keeps 98 % at the spec's forcing: the cliff needs a chassis that
    shakes harder than the manual's test, or a drive without feed-forward."""
    cfg = M.config("exos-x18", 3.0)
    assert cfg.track_pitch_nm == pytest.approx(52.70, abs=0.005)
    assert cfg.ff_gain == pytest.approx(0.2101, abs=5e-5)
    assert V.eta_random(M.EXOS_RV_RMS, *M.EXOS_RV_BAND_HZ, cfg.write_limit_nm, cfg) == pytest.approx(0.9)
    r = M.vibration()
    assert (r.drive, r.forcing) == ("exos-x18", 3.0)
    assert r.band_low_rpm is None and r.band_high_rpm is None and r.band_power_ratio is None
    assert r.worst.write_fraction == pytest.approx(0.981, abs=5e-4)
    assert r.peak_accel_rms_rad_per_s_sq == pytest.approx(9.16, abs=0.005)
    assert r.peak_accel_rms_rad_per_s_sq < M.EXOS_RV_RMS
    assert all(c.choice == "demanded" for d in r.demands for c in d.choices)


@pytest.mark.parametrize("forcing,band,worst,rms", [
    (6.0, (7377, 8290), 0.7766, 18.33), (12.0, (6712, 9956), 0.0630, 36.65),
])
def test_the_fitted_drive_shows_a_band_once_the_tone_passes_the_manuals_level(forcing, band, worst, rms):
    r = M.vibration("exos-x18", forcing)
    assert (r.band_low_rpm, r.band_high_rpm) == band
    assert r.worst.write_fraction == pytest.approx(worst, abs=5e-5)
    assert r.peak_accel_rms_rad_per_s_sq == pytest.approx(rms, abs=0.005)
    assert r.peak_accel_rms_rad_per_s_sq > M.EXOS_RV_RMS
    assert min(row.read_fraction for row in r.sweep) > 0.999999


def test_a_far_edge_past_the_fans_top_speed_is_not_jumped_to():
    r = M.vibration("no-feed-forward", 6.0)
    assert r.band_high_rpm > r.fan_max_rpm
    d = next(x for x in r.demands if x.fan_rpm == 7700)
    hot = next(c for c in d.choices if c.drive_max_c == 45)
    assert hot.choice == "hold-low-hot" and hot.run_rpm == r.band_low_rpm
    assert hot.drive_temp_c > hot.drive_max_c
    assert all(c.run_rpm <= r.fan_max_rpm for x in r.demands for c in x.choices)


def test_only_what_was_read_is_marked_sourced():
    fitted = {i.id: i for i in M.vibration("exos-x18", 3.0).inputs}
    assert {k for k, i in fitted.items() if i.sourced} == {"track_pitch_nm", "spindle_rpm"}
    assert M.EXOS_MANUAL in fitted["track_pitch_nm"].basis
    assert "fitted" in fitted["ff_gain"].basis and "flat spectrum" in fitted["ff_gain"].basis
    spec = M.vibration("no-feed-forward", 3.0).inputs
    assert not any(i.sourced for i in spec)
    assert all("estimate" in i.basis or i.id == "ff_gain" for i in spec)


def test_the_forcing_scales_the_spec_constant():
    assert M.config("no-feed-forward", 3.0) == V.DEFAULT
    assert V.alpha_rad_s2(6000, M.config("no-feed-forward", 3.0)) == pytest.approx(3.0, abs=0.005)
    assert M.config("exos-x18", 12.0).k_alpha == pytest.approx(4 * V.DEFAULT.k_alpha)


def test_the_route_and_what_it_leaves_alone():
    assert client.get("/api/vibration").json() == served("exos-x18", 3)
    assert client.get("/api/vibration?drive=nope").status_code == 422
    assert client.get("/api/vibration?forcing=5").status_code == 422
    body = served("no-feed-forward", 3)
    assert body["bandLowRpm"] == 6368 and body["worst"]["accelRadPerSSq"] == pytest.approx(12.95, abs=0.01)
    assert body["benchCeilingMbps"] == 12000 == next(p for p in pools() if p.id == "h710").disk_ceiling_mbps
    assert len(body["sweep"]) == 101 and len(body["demands"]) == 7
    # The trace has no write path and no fans: its read ceilings are as they were.
    assert [s.read_mbps for s in simulate()] == [36000, 36000, 12000, 12000, 8000, 8000, 12000]


def test_the_frontends_options_are_the_backends():
    import json
    from pathlib import Path

    front = Path(__file__).resolve().parents[2] / "frontend"
    static = json.loads((front / "static.json").read_text())["params"]
    assert static["drive"] == list(M.DRIVES)
    assert static["forcing"] == [str(int(f)) for f in M.FORCINGS]
    panel = (front / "src/components/FanTonePanel.tsx").read_text()
    assert 'const DRIVES = ["exos-x18", "no-feed-forward"];' in panel
    assert "const FORCINGS = [3, 6, 12];" in panel
    assert dataclasses.is_dataclass(M.config())
