"""The ``wired-only`` scenario: the monitor's Ethernet port is the laptop's only
network, so the switch drops the call itself. The default trace carries none of
these fields (``test_trace_pin.py`` holds it to that)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine import (
    CALL_HOST,
    LAPTOP_NETWORKS,
    SCENARIOS,
    comparison,
    simulate,
    simulate_network,
)
from app.leveling import LEVELS, leveled, registry
from app.main import app
from twinkit.testing import assert_deterministic, assert_trace_invariants

from tests.test_engine import PROFILE

CLIENT = TestClient(app)
WIRED = simulate_network("wired-only")
NEW_FIELDS = {"laptopNetwork", "networkPath", "callState", "callDropReason"}


def _switch_back(trace):
    return next(i for i, s in enumerate(trace) if s.phase == "return")


@pytest.mark.parametrize("setting", LAPTOP_NETWORKS)
def test_trace_invariants_hold_for_both_settings(setting):
    assert_trace_invariants(simulate_network(setting), PROFILE)
    assert_deterministic(lambda: simulate_network(setting))


def test_the_fallback_setting_is_the_default_trace_plus_the_network_fields():
    plain = [s.model_dump(by_alias=True) for s in simulate()]
    extended = [s.model_dump(by_alias=True) for s in simulate_network("wifi-fallback")]
    assert [{k: v for k, v in s.items() if k not in NEW_FIELDS} for s in extended] == plain
    switched = [s for s in extended if s["usbHost"] == "desktop"]
    assert switched and all(s["networkPath"] == "wifi" and s["callState"] == "active" for s in switched)


def test_away_from_the_laptop_there_is_no_network_and_no_active_call():
    away = [s for s in WIRED if s.usb_host != CALL_HOST]
    assert [s for s in away if s.usb_host == "desktop"]
    for s in away:
        assert s.network_path == "none"
        assert s.call_state != "active" and not s.call_active


def test_a_call_is_never_up_without_a_network():
    for s in WIRED:
        assert s.call_active == (s.call_state == "active")
        if s.call_active:
            assert s.network_path == "monitor-ethernet"
        assert bool(s.call_drop_reason) == (s.call_state in ("dropped", "reconnecting"))


def test_devices_are_never_split():
    assert all(s.devices_split == 0 for s in WIRED)


def test_after_switching_back_the_call_waits_for_a_rejoin_and_a_reselection():
    after = WIRED[_switch_back(WIRED):]
    assert [s.call_state for s in after] == ["dropped", "reconnecting", "active", "active", "none"]
    assert [s.network_path for s in after[:3]] == ["none", "monitor-ethernet", "monitor-ethernet"]
    # Not in use until reselected, which is after the rejoin.
    assert [s.call_devices for s in after] == [0, 0, 0, 3, 0]
    assert after[2].reselect_pending == 3


def test_the_comparison_reports_three_devices_and_then_the_call():
    fallback, wired = comparison()
    assert (fallback.devices_lost, fallback.call_lost) == (3, False)
    assert (wired.devices_lost, wired.call_lost) == (3, True)
    assert (fallback.network_path_after_switch, wired.network_path_after_switch) == ("wifi", "none")
    assert WIRED[-1].call_devices_lost == 3


def test_the_routes():
    listing = CLIENT.get("/api/scenarios").json()
    assert [s["id"] for s in listing] == SCENARIOS
    assert listing[0]["callSurvivesSwitch"] is False
    body = CLIENT.get("/api/desk", params={"scenario": "wired-only"}).json()
    assert NEW_FIELDS <= set(body["trace"][0])
    assert len(body["comparison"]) == 2 and body["fix"]
    assert not NEW_FIELDS & set(CLIENT.get("/api/desk").json()["trace"][0])
    assert CLIENT.get("/api/desk", params={"scenario": "nope"}).status_code == 404


def test_the_new_prose_is_authored_at_all_five_levels():
    steps = WIRED[3:4] + WIRED[6:11]
    for step in steps:
        assert set(registry()[step.description]) == set(LEVELS), step.label
        assert len({leveled(step, level).description for level in LEVELS}) == 5
