"""DCI-305: this twin's charge rate beside the shared rule in
``twinkit/charge.py``.

The default is unchanged: 90 W (ExpressCharge) or 60 W (standard), because every
served trace, the summary's ``minutesTo80Pct`` and the golden store would move,
and that needs the owner's eye. ``Scenario.charge_rule = "shared"`` opts one run
into the shared rule. This file pins what the fixed watts are in pack-relative
terms, what the shared rule gives, and that only an opted-in run uses it.
"""

from __future__ import annotations

import pytest

from app.catalog import PROFILES
from app.diagnostics import TAPER_KNEE_PCT, TERMINATION_FRAC
from app.engine import CC_EXPRESS_W, CC_STANDARD_W, _cc_rate, analyze, simulate
from app.labs import GAMING_ATTEMPTS, REFERENCE_SOLUTIONS, grade_scenario
from app.models import Scenario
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


# --- the opt-in ----------------------------------------------------------------


def scenario(profile, rule="fixed", start=10, workload="idle"):
    return Scenario(profile_id=profile.id, adapter_id=ample(profile).id,
                    start_battery_pct=start, thermal_mode="balanced",
                    workload=workload, charge_rule=rule)


def test_fixed_is_the_default_and_sends_nothing_new():
    p = PROFILES["m18-r2"]
    assert scenario(p).model_dump(by_alias=True).keys() == {
        "profileId", "adapterId", "startBatteryPct", "thermalMode", "workload"}
    assert scenario(p, "shared").model_dump(by_alias=True)["chargeRule"] == "shared"


@pytest.mark.parametrize("profile", PROFILES.values(), ids=lambda p: p.id)
def test_the_shared_rule_reaches_80_pct_in_the_same_time_on_any_pack(profile):
    a, sc = ample(profile), scenario(profile, "shared", start=0)
    summary = analyze(profile, a, sc, simulate(profile, a, sc))
    assert summary.minutes_to_80_pct == (60.0 if profile.battery.express_charge else 96.0)
    assert any(n.startswith("Shared charge rule") for n in summary.notes)


@pytest.mark.parametrize("profile", PROFILES.values(), ids=lambda p: p.id)
def test_only_the_charge_moves_and_the_energy_still_closes(profile):
    a = ample(profile)
    fixed, shared = (simulate(profile, a, scenario(profile, r)) for r in ("fixed", "shared"))
    mode = charge.MODES["express" if profile.battery.express_charge else "standard"]
    want = charge.requested_power_w(charge.Pack(profile.battery.wh), 0, mode)
    assert [s.stage_id for s in fixed] == [s.stage_id for s in shared]
    for f, s in zip(fixed, shared):
        assert (f.system_w, f.cpu_w, f.gpu_w, f.fan_pct) == (s.system_w, s.cpu_w, s.gpu_w, s.fan_pct)
        assert s.ac_w + s.battery_w == pytest.approx(s.system_w + s.charge_w, abs=0.5)
        assert s.charge_w <= f.charge_w
        if s.stage_id.startswith("s6-charge-cc"):
            assert s.charge_w == pytest.approx(want, abs=0.05)


def test_a_small_adapter_still_binds_first():
    p = PROFILES["area51-18"]
    small = min((a for a in p.adapters if a.recognized), key=lambda a: a.watts)
    assert _cc_rate(p, small, "shared") <= small.watts


def test_the_labs_grade_the_fixed_rate_whatever_the_scenario_says():
    cases = list(REFERENCE_SOLUTIONS.items()) + [
        (lab, sc) for lab, tries in GAMING_ATTEMPTS.items() for sc in tries.values()]
    for lab, sc in cases:
        assert grade_scenario(lab, sc) == grade_scenario(
            lab, sc.model_copy(update={"charge_rule": "shared"}))
