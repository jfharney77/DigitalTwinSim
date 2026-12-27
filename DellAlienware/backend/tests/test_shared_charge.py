"""DCI-305: this twin's charge rate beside the shared rule in
``twinkit/charge.py``.

The twin is **not** ported: its engine still charges at a fixed 90 W
(ExpressCharge) or 60 W (standard), because every served trace, the summary's
``minutesTo80Pct`` and the golden store would move, and that needs the owner's
eye. This file pins what the fixed watts are in pack-relative terms and what
the shared rule would give instead, so the gap is a number and a port has a
target.
"""

from __future__ import annotations

import pytest

from app.catalog import PROFILES
from app.diagnostics import TAPER_KNEE_PCT, TERMINATION_FRAC
from app.engine import CC_EXPRESS_W, CC_STANDARD_W, _cc_rate
from twinkit import charge


def ample(profile):
    return max((a for a in profile.adapters if a.recognized), key=lambda a: a.watts)


def test_the_fixed_watts_as_c_rates_and_minutes_to_80():
    """(C-rate, minutes from empty to 80 %) at the twin's fixed rate, and the
    shared rule's minutes for the same pack and mode."""
    got = {}
    for p in PROFILES.values():
        w = _cc_rate(p, ample(p))
        mode = charge.MODES["express" if p.battery.express_charge else "standard"]
        shared = charge.time_to_pct(charge.Pack(p.battery.wh), 0, 80, mode, 1000.0)
        got[p.id] = (
            w, round(charge.c_rate_at(p.battery.wh, w), 2),
            round(charge.fixed_watt_minutes(p.battery.wh, w), 1), round(shared, 1),
        )
    assert got == {
        # 80 % of 97 Wh in an hour is 77.6 W; at 90 W the pack is there in 51.7 min.
        "m18-r2": (90.0, 0.93, 51.7, 60.0),
        "area51-18": (90.0, 0.94, 51.2, 60.0),
        # The standard packs: 60 W is 0.62 C on 96 Wh and a full 1 C on 60 Wh.
        "aurora-16": (60.0, 0.62, 76.8, 96.0),
        "aurora-16-60wh": (60.0, 1.0, 48.0, 96.0),
    }
    assert (CC_EXPRESS_W, CC_STANDARD_W) == (90.0, 60.0)


def test_the_shared_express_rate_on_this_twins_packs():
    assert charge.requested_power_w(charge.Pack(97.0), 50, charge.MODES["express"]) == pytest.approx(77.6)
    assert charge.requested_power_w(charge.Pack(96.0), 50, charge.MODES["express"]) == pytest.approx(76.8)
    # A 100 W USB-C adapter under the 18-inch machine's idle draw still binds first.
    assert charge.charge_power_w(charge.Pack(96.0), 50, charge.MODES["express"],
                                 charge.surplus_w(100, 40, 3)) == 57


def test_the_two_rules_share_the_knee_and_the_termination_share():
    """The diagnostics walk tapers from the same knee to the same floor; the
    shapes differ (a line to zero, floored, against a line to the floor)."""
    m = charge.MODES["express"]
    assert m.knee_pct == TAPER_KNEE_PCT
    assert charge.Pack(97.0).termination_frac == TERMINATION_FRAC
    assert charge.CHARGE_MAX_C == 45.0 and charge.CHARGE_RESUME_C == 42.0
