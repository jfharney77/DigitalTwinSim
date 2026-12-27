"""``twinkit.charge``: one laptop charge model in pack-relative rates (DCI-305)."""

from __future__ import annotations

import math

import pytest

import twinkit.charge as ch
from twinkit.charge import MODES, Pack
from twinkit.testing import assert_engine_is_pure

PACKS = (45, 54, 60, 64, 68, 72, 90, 96, 97)
AMPLE = 1000.0


def numeric_minutes(pack: Pack, start: float, target: float, mode, available: float,
                    dt_s: float = 0.05) -> float:
    """The same charge stepped in time, sharing only charge_power_w."""
    cap = ch.capacity_wh(pack)
    soc, t = start, 0.0
    while soc < target - 1e-9:
        soc += 100.0 * ch.charge_power_w(pack, soc, mode, available) * dt_s / 3600.0 / cap
        t += dt_s
        assert t < 6 * 3600
    return t / 60.0


def test_the_module_is_pure():
    assert_engine_is_pure(ch)


def test_every_mode_says_where_its_rate_came_from():
    assert set(MODES) == {"standard", "express", "boost"}
    for m in MODES.values():
        assert m.source.strip()
    assert MODES["standard"].estimated
    # The two Dell figures were not re-read on the build day, and say so.
    for name in ("express", "boost"):
        assert "000123069" in MODES[name].source and "403" in MODES[name].source


@pytest.mark.parametrize("wh", PACKS)
def test_the_two_fitted_points_hold_for_every_pack(wh):
    pack = Pack(wh)
    assert ch.time_to_pct(pack, 0, 80, MODES["express"], AMPLE) == pytest.approx(60.0, rel=1e-9)
    assert ch.time_to_pct(pack, 0, 35, MODES["boost"], AMPLE) == pytest.approx(20.0, rel=1e-9)
    # Boost is the express rate above 35 %: 20 min, then 45 % at 0.8 C.
    assert ch.time_to_pct(pack, 0, 80, MODES["boost"], AMPLE) == pytest.approx(53.75, rel=1e-9)
    assert ch.time_to_pct(pack, 0, 80, MODES["standard"], AMPLE) == pytest.approx(96.0, rel=1e-9)


def test_a_fixed_wattage_is_what_made_small_packs_fast():
    """The catalog item's table: 90 W into each pack."""
    want = {45: (2.00, 24.0), 68: (1.32, 36.3), 90: (1.00, 48.0), 96: (0.94, 51.2), 97: (0.93, 51.7)}
    for wh, (c, minutes) in want.items():
        assert round(ch.c_rate_at(wh, 90.0), 2) == c
        assert round(ch.fixed_watt_minutes(wh, 90.0), 1) == minutes
    # 80 % of 97 Wh in an hour is 77.6 W, not 90.
    assert ch.requested_power_w(Pack(97), 50, MODES["express"]) == pytest.approx(77.6)


def test_the_taper_ends_at_a_definite_time_at_the_termination_rate():
    pack = Pack(68)
    m = MODES["express"]
    cc = ch.requested_power_w(pack, 10, m)
    assert cc == pytest.approx(54.4)
    assert ch.requested_power_w(pack, 80, m) == pytest.approx(cc)
    just_under = ch.requested_power_w(pack, 100 - 1e-9, m)
    assert just_under == pytest.approx(0.05 * cc, rel=1e-6)
    assert ch.requested_power_w(pack, 100, m) == 0.0
    tau = ch.cv_tau_min(pack, m)
    assert tau == pytest.approx(60 * 0.2 / (0.8 * 0.95))          # 15.79 min
    knee_to_full = ch.time_to_pct(pack, 80, 100, m, AMPLE)
    assert knee_to_full == pytest.approx(tau * math.log(20.0))    # 47.3 min
    assert math.isfinite(knee_to_full)
    # The same for any pack size: the taper is pack-relative too.
    assert ch.time_to_pct(Pack(45), 80, 100, m, AMPLE) == pytest.approx(knee_to_full)
    # In time, the power falls as exp(-t / tau): one tau after the knee it is 1/e.
    soc_at_tau = 80 + 20 * (1 - math.exp(-1)) / 0.95
    assert ch.requested_power_w(pack, soc_at_tau, m) == pytest.approx(cc / math.e)


def test_stages():
    m = MODES["boost"]
    assert ch.stage(10, m) == "cc" and ch.active_mode(m, 10).name == "boost"
    assert ch.stage(50, m) == "cc" and ch.active_mode(m, 50).name == "express"
    assert ch.stage(90, m) == "cv"
    assert ch.stage(100, m) == "done"


def test_an_undersized_adapter_still_binds():
    """A 65 W adapter under a 40 W system with 3 W of standby leaves 22 W;
    with no standby, 25 W."""
    pack = Pack(97)
    assert ch.surplus_w(65, 40) == 25
    assert ch.surplus_w(65, 40, 3) == 22
    assert ch.surplus_w(65, 90) == 0
    m = MODES["express"]
    assert ch.charge_power_w(pack, 30, m, ch.surplus_w(65, 40)) == 25
    assert ch.charge_power_w(pack, 30, m, 0) == 0
    assert ch.time_to_pct(pack, 0, 80, m, 25) == pytest.approx(60 * 77.6 / 25)
    assert ch.time_to_pct(pack, 0, 80, m, 0) == math.inf


@pytest.mark.parametrize("mode", ["standard", "express", "boost"])
@pytest.mark.parametrize("available", [12.0, 25.0, 40.0, 1000.0])
@pytest.mark.parametrize("span", [(0, 80), (10, 100), (85, 99), (30, 95)])
def test_the_closed_form_agrees_with_stepping_the_charge(mode, available, span):
    pack = Pack(68, health_pct=90)
    closed = ch.time_to_pct(pack, span[0], span[1], MODES[mode], available)
    stepped = numeric_minutes(pack, span[0], span[1], MODES[mode], available)
    assert closed == pytest.approx(stepped, abs=0.02)


def test_health_scales_the_rate_and_leaves_the_time():
    worn, new = Pack(90, health_pct=80), Pack(90)
    m = MODES["express"]
    assert ch.requested_power_w(worn, 20, m) == pytest.approx(0.8 * ch.requested_power_w(new, 20, m))
    assert ch.time_to_pct(worn, 0, 80, m, AMPLE) == pytest.approx(60.0)


def test_the_temperature_window_and_its_hysteresis():
    assert not ch.inhibited(25)
    assert ch.inhibited(-1) and ch.inhibited(45.5)
    assert not ch.inhibited(44, was_inhibited=False)
    assert ch.inhibited(44, was_inhibited=True)        # still above the 42 C resume
    assert not ch.inhibited(41.9, was_inhibited=True)
    pack = Pack(68)
    assert ch.charge_power_w(pack, 30, MODES["express"], 200, temp_c=50) == 0
    assert ch.charge_power_w(pack, 30, MODES["express"], 200, temp_c=44, was_inhibited=True) == 0
    assert ch.charge_power_w(pack, 30, MODES["express"], 200, temp_c=30) == pytest.approx(54.4)


def test_bad_spans_are_refused():
    with pytest.raises(ValueError):
        ch.time_to_pct(Pack(68), 50, 40, MODES["express"], 100)
    assert ch.time_to_pct(Pack(68), 50, 50, MODES["express"], 100) == 0.0
