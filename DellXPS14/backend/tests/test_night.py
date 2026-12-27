"""The hot-bag night (TI-027): the ledger, the closed form, the guard, and
that the default day is untouched."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import night
from app.anatomy import ANATOMY
from app.engine import XPS13_ABSENT, simulate, wh_at_lid_close
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
MACHINES = ("xps14", "xps13")
PACK = {"xps14": 70.0, "xps13": 52.0}
BIG = {r.id for r in ANATOMY.regions if r.kind in ("pcore", "ecore", "ring", "cooling")}


def _night(trace):
    return [s for s in trace if s.phase == "standby"]


def test_night_module_is_pure():
    assert_engine_is_pure(night, also_ban=("random",))


@pytest.mark.parametrize("machine", MACHINES)
def test_the_day_is_shared_up_to_the_lid_closing(machine):
    plain, bag = simulate(machine), simulate(machine, "hot-bag")
    assert bag[: len(plain) - 1] == plain[:-1]
    assert all("deepIdleSharePct" not in s.model_dump(by_alias=True) for s in plain)


@pytest.mark.parametrize("machine", MACHINES)
@pytest.mark.parametrize("share", (100, 90, 50, 10, 0))
def test_the_ledger_closes_on_every_stretch(machine, share):
    trace = simulate(machine, "hot-bag", share)
    drawn, clock = 0.0, 0
    for i, s in enumerate(trace):
        assert s.step == i and s.elapsed_seconds == clock
        clock += s.duration_seconds
        drawn += s.system_watts * s.duration_seconds / 3600
        assert abs((PACK[machine] - s.battery_wh_remaining) - drawn) < 4e-3, i
        assert s.battery_wh_remaining >= 0
    assert sum(s.duration_seconds for s in _night(trace)) == night.NIGHT_SECONDS


@pytest.mark.parametrize("machine", MACHINES)
def test_all_deep_idle_is_the_default_night(machine):
    bag = simulate(machine, "hot-bag", 100)
    assert bag[-1].battery_wh_remaining == simulate(machine)[-1].battery_wh_remaining
    assert sum(s.system_watts * s.duration_seconds for s in _night(bag)) / 3600 == pytest.approx(1.2)


def test_the_stated_night_matches_the_closed_form():
    """Half the night at 8 W and half at 0.15 W: 4 x 8 + 4 x 0.15 = 32.6 Wh."""
    trace = simulate("xps14", "hot-bag")
    spent = wh_at_lid_close("xps14") - trace[-1].battery_wh_remaining
    assert spent == pytest.approx(32.6, abs=2e-3)
    assert [s.deep_idle_share_pct for s in _night(trace)] == [50] * 16


@pytest.mark.parametrize("machine", MACHINES)
def test_the_breakeven_share_empties_the_pack_exactly_at_morning(machine):
    wh = wh_at_lid_close(machine)
    a = night.breakeven_awake_share_pct(wh)
    assert a == pytest.approx(100 * (wh / 8 - 0.15) / (8 - 0.15))
    stretches = night.run_night(wh, 100 - a)
    # The split is rounded to whole seconds, so within a few of them.
    assert stretches[-1]["wh_after"] == pytest.approx(0.0, abs=0.02)
    assert night.run_night(wh, 100 - a + 2)[-1]["wh_after"] > 0.5
    assert night.run_night(wh, 100 - a - 2)[-1]["kind"] == "flat"


def test_awake_all_night_is_flat_before_morning_and_the_smaller_pack_sooner():
    times = {}
    for machine in MACHINES:
        trace = simulate(machine, "hot-bag", 0)
        assert trace[-1].label.endswith("the pack is empty")
        assert trace[-1].system_watts == 0 and trace[-1].battery_wh_remaining < 0.01
        times[machine] = trace[-1].elapsed_seconds
    assert times["xps13"] < times["xps14"] < simulate("xps14")[-1].elapsed_seconds + 28_800


def test_p_cores_and_fans_stay_off_all_night():
    for machine in MACHINES:
        for share in (100, 50, 0):
            for s in _night(simulate(machine, "hot-bag", share)):
                assert s.p_cores_awake == s.e_cores_awake == 0
                assert s.package_watts < 5.0
                assert not BIG & set(s.active_regions)
                if machine == "xps13":
                    assert not set(XPS13_ABSENT) & set(s.active_regions)


def test_the_guard_stops_the_night_at_its_budget_and_not_before_the_grace():
    wh = wh_at_lid_close("xps14")
    budget = 3.5
    fired = night.run_night(wh, 0, hibernate_budget_wh=budget)
    assert [s["kind"] for s in fired] == ["awake", "hibernate"]
    assert fired[0]["seconds"] == round(budget / 8 * 3600)
    assert wh - fired[-1]["wh_after"] == pytest.approx(budget, abs=2e-3)
    tiny = night.run_night(wh, 0, hibernate_budget_wh=0.1)
    assert tiny[0]["seconds"] == night.GUARD_GRACE_SECONDS
    quiet = night.run_night(wh, 100, hibernate_budget_wh=budget)
    assert all(s["kind"] == "drips" for s in quiet), "a healthy night never trips it"


def test_on_mains_the_battery_supplies_nothing():
    wh = wh_at_lid_close("xps14")
    assert night.run_night(wh, 0, on_mains=True)[-1]["wh_after"] == wh


def test_the_route():
    base = client.get("/api/day").json()
    assert "night" not in base
    bag = client.get("/api/day?scenario=hot-bag").json()
    assert bag["night"]["deepIdleSharePct"] == 50
    assert bag["night"]["breakevenAwakeSharePct"] == pytest.approx(94.42, abs=0.02)
    assert {l["id"] for l in bag["night"]["lines"]} == {"deep-100", "deep-90", "deep-50"}
    assert [c["id"] for c in bag["night"]["counterfactuals"]] == ["hibernate", "mains"]
    assert bag["night"]["thisNight"]["whLeft"] == pytest.approx(bag["trace"][-1]["batteryWhRemaining"], abs=2e-3)
    small = client.get("/api/day?scenario=hot-bag&machine=xps13").json()
    assert small["night"]["thisNight"]["whLeft"] < bag["night"]["thisNight"]["whLeft"]
    assert client.get("/api/day?scenario=nope").status_code == 404
    assert client.get("/api/day?deep_idle_share_pct=50").status_code == 422
    assert client.get("/api/day?scenario=hot-bag&deep_idle_share_pct=101").status_code == 422
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["hot-bag"]
    novice = client.get("/api/day?scenario=hot-bag&level=1").json()
    assert novice["night"]["summary"] != bag["night"]["summary"]
    assert novice["trace"][-1]["description"] != bag["trace"][-1]["description"]
