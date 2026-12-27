"""The ``reload`` scenario (TI-058): devices dark from the reload until PoE
returns plus their own boot, and nothing else moved."""

from __future__ import annotations

from fastapi.testclient import TestClient

import app.reload as reload_module
from app.anatomy import ANATOMY
from app.engine import simulate
from app.main import app
from app.reload import FORWARDING_S, POE_S, device_groups, device_minutes
from twinkit.testing import assert_deterministic, assert_engine_is_pure
from twinkit.viz import assert_viz

client = TestClient(app)


def _trace():
    return simulate("reload")


def _at(label):
    return next(s for s in _trace() if s.label == label)


def test_shape_and_determinism():
    trace = _trace()
    assert [s.step for s in trace] == list(range(len(trace)))
    times = [s.elapsed_seconds for s in trace]
    assert times == sorted(times)
    ids = {r.id for r in ANATOMY.regions}
    assert all(set(s.active_regions) <= ids for s in trace)
    assert_deterministic(_trace)
    assert_engine_is_pure(reload_module)


def test_the_devices_are_the_boot_traces_mix():
    groups = {g.kind: g.count for g in device_groups()}
    assert groups == {"ap": 4, "camera": 4, "phone": 3, "small": 1}


def test_no_device_is_up_from_the_reload_until_poe_returns():
    trace = _trace()
    off, back = _at("Reload: PoE off"), _at("PoE restored")
    window = trace[off.step:back.step]
    assert window and all(s.devices_up == 0 and s.devices_powered == 0 for s in window)
    assert back.devices_powered == 12 and back.devices_up == 0


def test_dark_time_is_time_to_poe_plus_the_devices_own_boot():
    for g in device_groups():
        assert g.dark_seconds == POE_S + g.boot_seconds
        for s in _trace()[2:]:
            if s.elapsed_seconds < g.dark_seconds:
                assert s.devices_up < 12
    assert _trace()[-1].device_dark_seconds == max(g.dark_seconds for g in device_groups())
    assert _trace()[-1].devices_up == 12
    assert device_minutes(device_groups()) == 53.5


def test_each_step_counts_exactly_the_devices_that_have_booted():
    for s in _trace()[2:]:
        want = sum(g.count for g in device_groups() if s.elapsed_seconds >= g.dark_seconds)
        assert s.devices_up == want, s.label


def test_no_device_is_counted_up_before_the_switch_forwards():
    assert FORWARDING_S <= min(g.dark_seconds for g in device_groups())
    for s in _trace()[2:]:
        if s.elapsed_seconds < FORWARDING_S:
            assert s.devices_up == 0


def test_power_falls_by_the_poe_share_while_dark():
    boot = simulate()
    share = boot[10].power_watts - boot[9].power_watts
    trace = _trace()
    assert trace[0].power_watts - _at("Reload: PoE off").power_watts == share == 650
    assert all(s.power_watts <= trace[0].power_watts - share + 40
               for s in trace if s.devices_powered == 0)


def test_the_route():
    body = client.get("/api/boot?scenario=reload").json()
    assert body["trace"][2]["devicesUp"] == 0
    assert "53.5" in body["planner"] and "Assumption" in body["assumption"]
    assert [d["darkSeconds"] for d in body["devices"]] == [300, 270, 240, 210]
    assert_viz(body)
    for level in range(1, 6):
        assert client.get(f"/api/boot?scenario=reload&level={level}").status_code == 200
