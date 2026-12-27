"""Invariants of the Pro 7 Webcam photon budget, recomputed from the trace."""

from __future__ import annotations

import math

import pytest

import app.constants as constants
import app.engine as engine
from app.anatomy import ANATOMY
from app.engine import (
    MODE_SPEC,
    SCENARIOS,
    bin_factor,
    expose,
    lux_for_snr,
    simulate,
    simulate_scenario,
    table,
)
from app.models import ModeSwitch, Scenario
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ["join", "daylight", "dusk", "evening", "end"]
TRACES = {name: simulate(name) for name in SCENARIOS}


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_trace_invariants(name):
    assert_trace_invariants(TRACES[name], TraceProfile(phases=PHASES, anatomy=ANATOMY))
    assert_deterministic(lambda: simulate(name))


def test_engine_and_constants_are_pure():
    assert_engine_is_pure(engine)
    assert_engine_is_pure(constants)


def test_unknown_scenario_is_refused():
    with pytest.raises(ValueError):
        simulate("4k120")


#: DCI-092's ten-row table, as the spec printed it (e- rounded, SNR to 0.1).
SPEC_TABLE = [
    (300, "2160p60", 16.7, 423, 20.5), (300, "2160p30", 33.3, 846, 29.0),
    (300, "1080p30", 33.3, 3386, 58.1), (100, "2160p60", 16.7, 141, 11.7),
    (100, "2160p30", 33.3, 282, 16.7), (100, "1080p30", 33.3, 1129, 33.4),
    (30, "2160p60", 16.7, 42, 6.2), (30, "1080p30", 33.3, 339, 18.0),
    (10, "2160p60", 16.7, 14, 3.3), (10, "1080p30", 33.3, 113, 9.9),
]


def test_the_spec_table_reproduces_from_the_engine():
    rows = table()
    assert len(rows) == len(SPEC_TABLE)
    for row, (lux, mode, t_ms, e, snr) in zip(rows, SPEC_TABLE):
        assert (row.lux, row.mode) == (lux, mode)
        assert round(row.exposure_ms, 1) == t_ms
        assert round(row.electrons) == e
        assert round(row.snr, 1) == snr


def test_exposure_never_passes_the_frame_time_and_the_physics_recomputes():
    r2 = constants.READ_NOISE_E.value ** 2
    for name, trace in TRACES.items():
        for s in trace:
            assert s.exposure_ms <= 1000.0 / s.fps + 1e-9
            assert s.exposure_ms <= s.exposure_limit_ms + 1e-9
            assert s.sensor_pixels_per_output == bin_factor(s.mode)
            assert math.isclose(s.snr, s.electrons / math.sqrt(s.electrons + s.sensor_pixels_per_output * r2))
            n = (s.scene_lux * engine.OPTICS * constants.pixel_area_m2() * s.sensor_pixels_per_output
                 * s.exposure_ms / 1000 * constants.PHOTONS_PER_LUX.value * constants.QE.value)
            assert math.isclose(n, s.electrons)
            if not s.frame_time_limited:
                assert s.gain_db == 0


def test_snr_is_monotone_in_lux_for_a_fixed_mode():
    for mode in MODE_SPEC:
        snrs = [expose(lux, mode)["snr"] for lux in (5, 10, 20, 50, 100, 200, 300, 400)]
        assert snrs == sorted(snrs), mode


def test_the_ratios_between_modes_are_root_two_and_the_bin_factor():
    """Exact with no read noise; within the read-noise term with it."""
    for lux in (10, 30, 100, 300):
        a, b, c = (expose(lux, m) for m in ("2160p60", "2160p30", "1080p30"))
        assert math.isclose(b["electrons"] / a["electrons"], 2.0)
        assert math.isclose(c["electrons"] / b["electrons"], 4.0)
        # doubling n: exactly root two from shot noise, more where read noise matters
        assert math.sqrt(2) - 1e-9 <= b["snr"] / a["snr"] < 2.0
        # four pixels summed: four times the signal and four read-noise terms
        assert math.isclose(c["snr"] / b["snr"], 2.0)


def test_sunset_crossings_match_the_spec():
    assert round(lux_for_snr(20, "2160p60")) == 286
    assert 73 < lux_for_snr(10, "2160p60") < 75
    t = TRACES["sunset-2160p60"]
    first20 = next(s for s in t if s.snr < 20)
    first10 = next(s for s in t if s.snr < 10)
    assert 260 < first20.scene_lux < 290 and first20.minute == 7
    assert 70 < first10.scene_lux < 75 and first10.minute == 31
    assert all(s.frame_time_limited for s in t), "at 2160p60 the exposure is at the frame time all call"


def test_switching_to_1080p30_lifts_snr_about_three_times_at_the_same_lux():
    a = TRACES["sunset-2160p60"][30]
    b = TRACES["switch-1080p30"][30]
    assert a.scene_lux == b.scene_lux
    assert 2.6 < b.snr / a.snr < 3.1


def test_gain_and_hdr_add_no_photons():
    plain, hdr = TRACES["sunset-2160p60"], TRACES["hdr-on"]
    for p, h in zip(plain, hdr):
        assert h.electrons <= p.electrons + 1e-9
        if h.hdr:
            assert h.snr < p.snr
    assert TRACES["lamp-on"][-1].snr > 15 > plain[-1].snr


def test_the_first_half_is_the_same_call_in_every_scenario():
    """Per anti-flicker setting, which is on or off for the whole call."""
    for name, trace in TRACES.items():
        ref = "sunset-50hz" if SCENARIOS[name].anti_flicker == "50" else "sunset-2160p60"
        base = [s.model_dump() for s in TRACES[ref][:30]]
        mine = [s.model_dump() for s in trace[:30]]
        assert [(m["snr"], m["mode"]) for m in mine] == [(b["snr"], b["mode"]) for b in base], name


def test_a_reader_call_follows_its_switches():
    t = simulate_scenario(Scenario(mode="2160p30", switches=[ModeSwitch(minute=10, mode="720p30")], call_minutes=20))
    assert len(t) == 21 and t[9].mode == "2160p30" and t[10].mode == "720p30"


def test_every_constant_names_a_source():
    for name, c in constants.ALL.items():
        assert c.source.strip() and c.unit, name
        if not c.estimated and "exact" not in c.source:
            assert "dell.com" in c.source, name
