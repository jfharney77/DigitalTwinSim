"""The false-alarm page (TI-049). ``tools/cloudiq_alarm_check.py`` recomputes
the numbers by simulation and imports nothing from this app."""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import alarms as al
from app.alarms_view import alarm_response
from app.engine import simulate
from app.leveling import leveled
from app.main import app
from app.models import AlarmRequest
from twinkit.testing import assert_deterministic, assert_engine_is_pure

SCRIPT = Path(__file__).resolve().parents[3] / "tools" / "cloudiq_alarm_check.py"
FLEET = 500 * 10 * 288


def _script():
    spec = importlib.util.spec_from_file_location("cloudiq_alarm_check", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_alarms_is_pure_and_deterministic():
    assert_engine_is_pure(al)
    assert_deterministic(lambda: al.drawn_series(0.8, 3.0, 2.0, 5.0))


@pytest.mark.parametrize("persist", [1, 2, 3, 4])
def test_independent_samples_give_samples_times_tail_to_the_persist(persist):
    q = math.erfc(3.0 / math.sqrt(2.0))
    r = alarm_response(AlarmRequest(persist=persist))
    assert r.samples_per_day == FLEET
    assert r.flags_per_day == pytest.approx(FLEET * q**persist, rel=1e-5)
    # Alarms count runs, so they differ from flags by the chance a run goes on.
    assert r.alarms_per_day == pytest.approx(r.flags_per_day * (1 - q), rel=1e-5)


def test_the_headline_numbers():
    one = alarm_response(AlarmRequest(persist=1))
    three = alarm_response(AlarmRequest(persist=3))
    assert one.flags_per_day == pytest.approx(3887.7, abs=0.1)
    assert three.flags_per_day == pytest.approx(0.0283, abs=0.0001)
    rows = {row.persist: row for row in three.persist_rows}
    # Ten more minutes for a jump far outside the band, a day for a 2 sigma one.
    assert rows[3].spike_delay_minutes - rows[1].spike_delay_minutes == pytest.approx(10.6, abs=0.05)
    assert rows[3].shift_delay_minutes == pytest.approx(1477, abs=1)


def test_quadrature_agrees_with_the_closed_form_at_tiny_rho():
    for persist in (1, 3, 6):
        assert al.rates(3.0, persist, 1e-9).flagged == pytest.approx(
            al.rates(3.0, persist, 0.0).flagged, rel=1e-8
        )
        assert al.samples_to_alarm(2.0, 3.0, persist, 1e-9) == pytest.approx(
            al.samples_to_alarm(2.0, 3.0, persist, 0.0), rel=1e-6
        )
        assert al.flat_baseline_flag_rate(3.0, persist, 1e-9, 3.0) == pytest.approx(
            al.flat_baseline_flag_rate(3.0, persist, 0.0, 3.0), rel=1e-7
        )


def test_flags_fall_as_sigma_rises_and_delay_rises_with_persistence():
    for rho in (0.0, 0.8):
        r = alarm_response(AlarmRequest(rho=rho))
        flags = [row.flags_per_day for row in r.sigma_rows]
        assert flags == sorted(flags, reverse=True) and len(set(flags)) == len(flags)
        for field in ("shift_delay_minutes", "spike_delay_minutes"):
            delays = [getattr(row, field) for row in r.persist_rows]
            assert delays == sorted(delays) and len(set(delays)) == len(delays)


def test_correlation_leaves_single_flags_alone_and_keeps_more_persisted_ones():
    independent = alarm_response(AlarmRequest())
    correlated = alarm_response(AlarmRequest(rho=0.8))
    assert correlated.flags_per_day > 1000 * independent.flags_per_day
    rows = independent.rho_rows
    assert len({row.flags_per_day_single for row in rows}) == 1
    persisted = [row.flags_per_day for row in rows]
    assert persisted == sorted(persisted)


def test_fleet_size_scales_flags_linearly():
    base = alarm_response(AlarmRequest(persist=1))
    double = alarm_response(AlarmRequest(persist=1, systems=1000))
    triple = alarm_response(AlarmRequest(persist=1, metrics=30))
    assert double.flags_per_day == pytest.approx(2 * base.flags_per_day, rel=1e-5)
    assert triple.flags_per_day == pytest.approx(3 * base.flags_per_day, rel=1e-5)


def test_a_daily_cycle_flags_a_flat_baseline():
    r = alarm_response(AlarmRequest(cycle=3.0))
    case = r.cycle_case
    assert case.seasonal_flags_per_day == r.flags_per_day
    assert case.flat_flags_per_day > 10_000 * case.seasonal_flags_per_day
    # Fitting the flat band to the whole day hides the flags and widens it.
    assert case.fitted_half_width == pytest.approx(3.0 * math.sqrt(5.5), rel=1e-5)
    assert case.fitted_flat_flags_per_day < case.flat_flags_per_day
    assert r.flat_marks.flagged and not r.seasonal_marks.flagged
    assert alarm_response(AlarmRequest()).cycle_case is None


def test_the_one_sample_spike_is_lost_to_persistence():
    rows = {row.persist: row for row in alarm_response(AlarmRequest()).persist_rows}
    assert rows[1].one_sample_spike_caught == pytest.approx(0.977, abs=0.001)
    assert rows[3].one_sample_spike_caught < 1e-4


def test_simulation_agrees():
    s = _script()
    assert s.tail(3.0) == pytest.approx(al.outside_probability(3.0))
    for k, persist, rho in ((2.0, 2, 0.0), (2.0, 3, 0.8)):
        flagged, opened = s.simulate_rates(k, persist, rho, 600_000)
        exact = al.rates(k, persist, rho)
        assert flagged == pytest.approx(exact.flagged, rel=0.12)
        assert opened == pytest.approx(exact.opened, rel=0.12)
    swing, _ = s.simulate_rates(3.0, 2, 0.8, 300_000, swing=3.0)
    assert swing == pytest.approx(al.flat_baseline_flag_rate(3.0, 2, 0.8, 3.0), rel=0.05)
    for shift, persist, rho in ((2.0, 3, 0.8), (5.0, 3, 0.0), (2.0, 2, 0.4)):
        assert s.simulate_delay(shift, 3.0, persist, rho, 4_000) == pytest.approx(
            al.samples_to_alarm(shift, 3.0, persist, rho), rel=0.06
        )


def test_the_drawn_series_marks_follow_the_rule():
    values = [0.0, 4.0, 4.0, 4.0, -4.0, 0.0, 4.0]
    assert al.marks(values, 3.0, 3) == ([1, 2, 3, 4, 6], [3, 4])


def test_endpoints_and_levels():
    client = TestClient(app)
    got = client.get("/api/alarms").json()
    assert got["samplesPerDay"] == FLEET
    assert got["heading"] == "What a plain threshold would flag"
    assert "Dell does not publish" in got["honesty"]
    assert len(got["series"]) == 288
    body = {"systems": 500, "metrics": 10, "sigma": 3, "persist": 3, "rho": 0.8}
    posted = client.post("/api/alarms/check", json=body).json()
    assert posted == client.get("/api/alarms", params=body).json()
    assert client.get("/api/alarms", params={"rho": 0.99}).status_code == 422
    assert client.post("/api/alarms/check", json={"persist": 0}).status_code == 422
    texts = {client.get("/api/alarms", params={"level": n}).json()["intro"] for n in (1, 3, 5)}
    assert len(texts) == 3
    base = alarm_response(AlarmRequest())
    assert leveled(base, 3).model_dump() == base.model_dump()


def test_the_pipeline_trace_is_untouched():
    """The page hangs off the detect step in the UI only."""
    detect = next(s for s in simulate() if s.phase == "detect")
    assert "alarm" not in detect.model_dump_json().lower()
