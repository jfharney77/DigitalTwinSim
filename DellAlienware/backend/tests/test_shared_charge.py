"""DCI-305: every pack here charges on the shared rule in ``twinkit/charge.py``.

Until 2026-12-30 the bulk rate was a fixed 90 W (ExpressCharge) or 60 W
(standard), whatever the pack. This file pins the rate, the time to 80 % and
that neither twin number comes back.
"""

from __future__ import annotations

import pytest

from app import engine
from app.catalog import PROFILES
from app.diagnostics import TAPER_KNEE_PCT, TERMINATION_FRAC, taper_w
from app.engine import _cc_rate, analyze, simulate
from app.models import Scenario
from twinkit import charge


def ample(profile):
    return max((a for a in profile.adapters if a.recognized), key=lambda a: a.watts)


def mode_of(profile):
    return charge.MODES["express" if profile.battery.express_charge else "standard"]


def scenario(profile, start=10, workload="idle"):
    return Scenario(profile_id=profile.id, adapter_id=ample(profile).id,
                    start_battery_pct=start, thermal_mode="balanced", workload=workload)


def test_the_bulk_rate_and_the_minutes_to_80():
    got = {p.id: (round(_cc_rate(p, ample(p)), 1),
                  round(charge.time_to_pct(charge.Pack(p.battery.wh), 0, 80, mode_of(p), 1000.0), 1))
           for p in PROFILES.values()}
    assert got == {
        # Was 90 W: 51.7 and 51.2 minutes.
        "m18-r2": (77.6, 60.0),
        "area51-18": (76.8, 60.0),
        # Was 60 W: 76.8 minutes on 96 Wh and 48 on 60 Wh.
        "aurora-16": (48.0, 96.0),
        "aurora-16-60wh": (30.0, 96.0),
    }


def test_no_watt_constant_sets_the_charge_rate():
    for name in ("CC_EXPRESS_W", "CC_STANDARD_W"):
        assert not hasattr(engine, name)
    assert "charge_rule" not in Scenario.model_fields


@pytest.mark.parametrize("profile", PROFILES.values(), ids=lambda p: p.id)
def test_any_pack_reaches_80_pct_in_its_modes_time(profile):
    a, sc = ample(profile), scenario(profile, start=0)
    summary = analyze(profile, a, sc, simulate(profile, a, sc))
    assert summary.minutes_to_80_pct == (60.0 if profile.battery.express_charge else 96.0)


@pytest.mark.parametrize("profile", PROFILES.values(), ids=lambda p: p.id)
def test_the_trace_charges_at_the_rule_and_the_energy_closes(profile):
    want = charge.requested_power_w(charge.Pack(profile.battery.wh), 0, mode_of(profile))
    bulk = 0
    for s in simulate(profile, ample(profile), scenario(profile)):
        assert s.ac_w + s.battery_w == pytest.approx(s.system_w + s.charge_w, abs=0.5)
        assert s.charge_w <= want + 0.05
        if s.stage_id.startswith("s6-charge-cc"):
            bulk += 1
            assert s.charge_w == pytest.approx(want, abs=0.05)
    assert bulk == 2


def test_a_small_adapter_still_binds_first():
    p = PROFILES["area51-18"]
    tiny = ample(p).model_copy(update={"watts": 45.0})
    assert _cc_rate(p, tiny) == 45.0 - engine.EC_STANDBY_W


def test_the_diagnostics_taper_is_the_shared_one():
    m = charge.MODES["express"]
    assert m.knee_pct == TAPER_KNEE_PCT
    assert charge.Pack(97.0).termination_frac == TERMINATION_FRAC
    for pct in (50, 80, 85, 90, 97, 99, 100):
        assert taper_w(77.6, pct) == pytest.approx(charge.requested_power_w(charge.Pack(97.0), pct, m))
    assert charge.CHARGE_MAX_C == 45.0 and charge.CHARGE_RESUME_C == 42.0
