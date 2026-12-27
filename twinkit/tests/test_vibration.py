"""DCI-323: ``twinkit.vibration``, fan tones and a hard drive's write rate.

Two implementations are compared. ``twinkit/vibration.py`` works with
magnitudes, a midpoint rule and bisection. ``tools/h710_vibration_tables.py``
imports nothing from twinkit: complex transfer functions, Simpson's rule,
``math.erf`` and a scan of every rpm. The randomness (seed 321) lives in the
tool and in this file, never in the module.
"""

from __future__ import annotations

import dataclasses
import importlib.util
import math
import random
from pathlib import Path

import pytest

import twinkit.vibration as v
from twinkit.testing import assert_engine_is_pure

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "h710_vibration_tables.py"
_spec = importlib.util.spec_from_file_location("h710_vibration_tables", SCRIPT)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

C = v.DEFAULT
#: The catalog spec's results table: rpm, f_bp, alpha, A nm, write eta.
SPEC_ROWS = (
    (4000, 467, 0.75, 0.33, 0.997), (5000, 583, 1.46, 0.68, 0.994),
    (6000, 700, 3.00, 1.46, 0.969), (6500, 758, 4.57, 2.28, 0.837),
    (7000, 817, 7.43, 3.80, 0.243), (7500, 875, 11.84, 6.21, 0.019),
    (7700, 898, 12.89, 6.83, 0.013), (8000, 933, 12.21, 6.56, 0.015),
    (9000, 1050, 6.95, 3.87, 0.223), (10000, 1167, 4.92, 2.78, 0.656),
    (12000, 1400, 3.53, 1.83, 0.932),
)


def normals(seed: int):
    rng = random.Random(seed)
    while True:
        yield rng.gauss(0.0, 1.0)


def exos_cfg(alpha_at_6000: float = 3.0) -> v.VibrationConfig:
    c = dataclasses.replace(C, track_pitch_nm=25.4e6 / 482e3,
                            k_alpha=C.k_alpha * alpha_at_6000 / 3.0)
    return dataclasses.replace(c, ff_gain=v.calibrate_ff_gain(12.5, 20, 1500, 0.9, c))


def test_module_is_pure():
    assert_engine_is_pure(v, also_ban=("random",))


@pytest.mark.parametrize("rpm,f,alpha,amp,eta", SPEC_ROWS)
def test_the_specs_table_is_reproduced_by_both(rpm, f, alpha, amp, eta):
    assert v.blade_pass_hz(rpm, 7) == pytest.approx(f, abs=0.5)
    assert v.alpha_rad_s2(rpm) == pytest.approx(alpha, abs=0.006)
    assert v.residual_nm(rpm) == pytest.approx(amp, abs=0.006)
    assert v.write_eta(rpm) == pytest.approx(eta, abs=0.0006)
    assert v.alpha_rad_s2(rpm) == pytest.approx(tool.alpha(rpm, tool.SPEC), rel=1e-9)
    assert v.residual_nm(rpm) == pytest.approx(tool.amplitude(rpm, tool.SPEC), rel=1e-9)
    assert v.write_eta(rpm) == pytest.approx(tool.eta_write(rpm, tool.SPEC), abs=1e-6)
    assert v.read_eta(rpm) == pytest.approx(tool.eta_read(rpm, tool.SPEC), abs=1e-9)


def test_the_band_the_worst_speed_and_the_power_ratio():
    lo, hi = v.skip_band()
    # Spec: 6,370 to 11,480 rpm, worst 7,780, 1.2 %, 146 MB/s, "5.85 times".
    assert (lo, hi) == pytest.approx((6368.3, 11479.2), abs=0.1)
    assert v.worst_rpm() == 7784
    assert v.write_eta(7784) == pytest.approx(0.01217, abs=5e-5)
    assert 4 * 15 * 200 * v.write_eta(7784) == pytest.approx(146.1, abs=0.1)
    # (11,480 / 6,370)^3 from the rounded edges is 5.853; from the edges
    # themselves it is 5.857.
    assert v.fan_power_ratio(hi, lo) == pytest.approx(5.857, abs=0.001)
    assert (11480 / 6370) ** 3 == pytest.approx(5.853, abs=0.001)
    scan = tool.band(tool.SPEC, lo=6000, hi=12000)
    assert scan == (math.ceil(lo), math.floor(hi)) == (6369, 11479)
    assert tool.worst(tool.SPEC, 7000, 8500) == 7784


def test_reads_are_spared_because_the_read_limit_is_twice_the_write_limit():
    assert C.read_limit_nm == 2 * C.write_limit_nm
    worst = min(v.read_eta(n) for n in range(1000, 20001, 20))
    assert worst == pytest.approx(0.99969, abs=1e-5)
    assert worst > 0.99
    # The largest residual (6.83 nm) is past the write limit (6.75 nm) and
    # 4.5 runout deviations short of the read limit (13.5 nm).
    amp = v.residual_nm(7784)
    assert amp > C.write_limit_nm
    assert (C.read_limit_nm - amp) / C.runout_nm > 4.4


def test_ninety_percent_takes_about_four_and_a_half_times_more_for_reads():
    for f in (467, 700, 900, 1050, 1400):
        w = v.alpha_for_eta(0.9, f, C.write_limit_nm)
        r = v.alpha_for_eta(0.9, f, C.read_limit_nm)
        assert 3.6 <= w <= 4.53 and 16.3 <= r <= 20.5
        assert r / w == pytest.approx(4.51, abs=0.01)
    assert v.residual_per_alpha_nm(700) == pytest.approx(0.49, abs=0.005)
    assert v.residual_per_alpha_nm(1050) == pytest.approx(0.56, abs=0.005)


def test_properties():
    amps = [i * 0.25 for i in range(0, 80)]
    etas = [v.eta(a, C.write_limit_nm, C.runout_nm, C.wedges) for a in amps]
    assert all(0 < e <= 1 for e in etas)
    assert all(b <= a + 1e-15 for a, b in zip(etas, etas[1:]))
    for a in amps:
        assert v.eta(a, C.read_limit_nm, C.runout_nm, C.wedges) >= v.eta(
            a, C.write_limit_nm, C.runout_nm, C.wedges)
    double = dataclasses.replace(C, k_alpha=2 * C.k_alpha)
    for n in (3000, 7784, 15000):
        assert v.residual_nm(n, double) == pytest.approx(2 * v.residual_nm(n))
    assert v.residual_nm(0) == 0
    assert v.write_eta(0) == pytest.approx(0.9977, abs=5e-5)
    assert v.carrier_gain(900, 900, 0.08) == pytest.approx(6.33, abs=0.01)
    assert v.sensitivity(1e-3, 1400, 0.4) < 1e-9 and v.sensitivity(1e7, 1400, 0.4) == pytest.approx(1)


def test_the_closed_form_is_within_two_hundredths_of_the_wedge_count():
    worst = 0.0
    for rpm, f, *_ in SPEC_ROWS:
        f = v.blade_pass_hz(rpm, 7)
        amp = v.residual_nm(rpm)
        mine = v.simulate_wedges(amp, f, C.write_limit_nm, C.runout_nm, 420, 7200, 400, normals(321))
        theirs = tool.eta_sim(amp, f, C.write_limit_nm, tool.SPEC, 400, 321)
        assert mine == pytest.approx(theirs, rel=1e-9)  # same seed, same count
        worst = max(worst, abs(mine - v.write_eta(rpm)))
    print(f"largest closed-form to simulation gap: {worst:.4f}")
    assert worst < 0.02


def test_where_independence_fails_the_closed_form_is_too_kind():
    """At 7,700 rpm the tone is 898.3 Hz, 7.486 turns per disk revolution. A
    wedge that aborts comes back half a tone period later, at the same size
    of excursion with the sign flipped, so its retries fail together. The
    count is under half the closed form there, and both are under 2 %."""
    f = v.blade_pass_hz(7700, 7)
    assert (f / 120) % 1 == pytest.approx(0.486, abs=0.001)
    amp = v.residual_nm(7700)
    sim = v.simulate_wedges(amp, f, C.write_limit_nm, C.runout_nm, 420, 7200, 400, normals(321))
    closed = v.write_eta(7700)
    assert sim < 0.5 * closed < 0.01


def test_the_published_drive_is_fitted_not_typed():
    cfg = exos_cfg()
    assert cfg.track_pitch_nm == pytest.approx(52.70, abs=0.005)
    assert cfg.ff_gain == pytest.approx(0.2101, abs=5e-5)
    assert v.eta_random(12.5, 20, 1500, cfg.write_limit_nm, cfg) == pytest.approx(0.9, abs=1e-9)
    theirs = tool.exos()
    assert cfg.ff_gain == pytest.approx(theirs["g"], rel=1e-5)
    assert tool.eta_random(12.5, theirs, 20, 1500) == pytest.approx(0.9, abs=1e-6)
    # Without feed-forward the same drive would write at about 1 % there.
    bare = dataclasses.replace(cfg, ff_gain=1.0)
    assert v.eta_random(12.5, 20, 1500, bare.write_limit_nm, bare) == pytest.approx(0.0109, abs=1e-4)


@pytest.mark.parametrize("forcing,eta,band", [
    (3.0, 0.9810, None), (6.0, 0.7766, (7378, 8289)), (12.0, 0.0630, (6713, 9955)),
])
def test_the_published_drive_under_three_forcings(forcing, eta, band):
    cfg = exos_cfg(forcing)
    assert v.worst_rpm(cfg) == 7784
    assert v.write_eta(7784, cfg) == pytest.approx(eta, abs=5e-5)
    assert min(v.read_eta(n, cfg) for n in range(1000, 20001, 50)) > 0.999999
    got = v.skip_band(cfg)
    theirs = tool.forced(tool.exos(), forcing)
    assert v.write_eta(7784, cfg) == pytest.approx(tool.eta_write(7784, theirs), abs=1e-6)
    if band is None:
        assert got is None and tool.band(theirs, lo=7000, hi=8500) is None
    else:
        assert (math.ceil(got[0]), math.floor(got[1])) == band
        assert tool.band(theirs, lo=band[0] - 300, hi=band[1] + 300) == band


def test_the_skip_decision_and_its_hysteresis():
    band = v.skip_band()
    kw = dict(rise_ref_c=12.0, rpm_ref=6000.0)
    out = v.skip_decision(5000, band, 27.5, 60, **kw)
    assert (out.choice, out.run_rpm, out.fan_power_ratio) == ("demanded", 5000, 1.0)
    cool = v.skip_decision(7700, band, 34.25, 60, **kw)
    assert cool.choice == "hold-low" and cool.run_rpm == band[0]
    assert cool.drive_temp_c == pytest.approx(45.56, abs=0.01)
    hot = v.skip_decision(7700, band, 34.25, 45, **kw)
    assert hot.choice == "jump-high" and hot.run_rpm == band[1]
    assert hot.fan_power_ratio == pytest.approx(3.313, abs=0.001)
    assert v.skip_decision(7700, None, 34.25, 45, **kw).choice == "demanded"

    lo, hi = 6000.0, 10000.0
    ran = v.skip_with_hysteresis([5000, 6100, 5950, 6050, 5900, 5700, 8500, 10100, 9900, 10300, 9000], (lo, hi))
    assert ran == [5000, 6000, 5950, 6000, 5900, 5700, 10000, 10100, 10000, 10300, 10000]
    assert not any(lo < n < hi for n in ran)
