"""Full-trace invariants for the P2726DEB call engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims.

A note on what can fail here. A step authors only who is plugged in, whose
picture is shown, which upstream the hub faces, what the call is using, where
the shutter is and three wattages. The device map, the call counters, the
camera image and the wall draw are computed. The tests recompute them
independently and check the things the sums must sit inside: the device list,
the map's wiring, the 90 W contract, the ports' ceilings and Dell's 205 W
maximum.
"""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    CALL_DEVICES,
    CALL_HOST,
    DEVICE_REGION,
    DEVICES,
    DOWNSTREAM_MAX_W,
    FRONT_USB_A_BC12_W,
    FRONT_USB_C_W,
    HANDED_ON_MAX_W,
    HOST_IDS,
    MAX_WALL_W,
    OPERATING_W,
    OWN_MAX_W,
    PD_AMPS,
    PD_VOLTS,
    PD_WATTS,
    REAR_USB_A_PORTS,
    REAR_USB_A_W,
    STANDBY_W,
    USB_OWNED_REGIONS,
    camera_image,
    devices_on,
    simulate,
    wall_watts,
)
from app.usecases import USE_CASES
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["off", "plug", "enumerate", "join", "shutter", "kvm", "return", "end"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
BY_ID = {r.id: r for r in ANATOMY.regions}
TRACE = simulate()


def _only(phase: str):
    (state,) = [s for s in TRACE if s.phase == phase]
    return state


def _neighbours(rid: str) -> set[str]:
    return {w.b for w in ANATOMY.wires if w.a == rid} | {
        w.a for w in ANATOMY.wires if w.b == rid
    }


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


# --- the one idea: the devices follow the USB upstream ----------------------


def test_every_device_is_on_the_usb_host_and_none_is_ever_split():
    """The spec's first invariant: the camera, microphones, speakers and
    network port never divide between two computers."""
    for s in TRACE:
        assert set(s.devices_on) <= set(DEVICES)
        assert all(host == s.usb_host for host in s.devices_on.values()), s.step
        assert s.devices_split == 0
        assert len(set(s.devices_on.values())) <= 1


def test_devices_are_all_present_or_all_absent():
    for s in TRACE:
        assert set(s.devices_on) in (set(), set(DEVICES)), s.step


def test_nothing_is_enumerated_before_a_host_enumerates_the_hub():
    off, plug, enum = TRACE[0], TRACE[1], TRACE[2]
    assert off.usb_host == "none" and off.devices_on == {}
    assert plug.usb_host == "laptop" and plug.devices_on == {}
    assert enum.devices_on == {d: "laptop" for d in DEVICES}


def test_the_switch_moves_every_device_to_the_desktop_in_one_step():
    """Acceptance: the KVM step moves every conferencing device at once, and
    the counters say the laptop's call lost its camera and microphones."""
    kvm = _only("kvm")
    before = TRACE[kvm.step - 1]
    assert before.devices_on == {d: "laptop" for d in DEVICES}
    assert kvm.devices_on == {d: "desktop" for d in DEVICES}
    assert kvm.video_host == "desktop" and kvm.usb_host == "desktop"
    assert before.call_camera and before.call_microphones and before.call_speakers
    assert kvm.call_active
    assert not kvm.call_camera and not kvm.call_microphones and not kvm.call_speakers
    assert before.call_devices == 3 and kvm.call_devices == 0
    assert kvm.call_devices_lost - before.call_devices_lost == 3


def test_the_call_only_ever_uses_devices_that_are_on_its_own_computer():
    for s in TRACE:
        using = [d for d, on in zip(CALL_DEVICES, (s.call_camera, s.call_microphones, s.call_speakers)) if on]
        assert s.call_devices == len(using)
        for d in using:
            assert s.call_active and s.devices_on[d] == CALL_HOST, (s.step, d)
        if not s.call_active:
            assert s.call_devices == 0 and s.reselect_pending == 0


def test_hosts_agree_with_the_device_map():
    for s in TRACE:
        assert [h.id for h in s.hosts] == HOST_IDS
        for h in s.hosts:
            assert h.devices == [d for d in DEVICES if s.devices_on.get(d) == h.id]
            assert h.has_usb == bool(h.devices)
            assert h.has_video == (s.video_host == h.id)
            assert h.in_call == (s.call_active and h.id == CALL_HOST)
        assert sum(h.has_video for h in s.hosts) <= 1
        assert sum(h.has_usb for h in s.hosts) <= 1


def test_switching_back_returns_the_devices_but_not_the_call():
    """Present is not the same as in use: the first return step has three
    devices on the laptop and none in the call."""
    first, second = [s for s in TRACE if s.phase == "return"]
    assert first.devices_on == {d: "laptop" for d in DEVICES}
    assert first.call_devices == 0 and first.reselect_pending == 3
    assert second.call_devices == 3 and second.reselect_pending == 0
    assert second.call_devices_lost == first.call_devices_lost == 3


def test_reselect_pending_is_recomputed_from_the_device_map():
    for s in TRACE:
        present = sum(1 for d in CALL_DEVICES if s.devices_on.get(d) == CALL_HOST)
        want = present - s.call_devices if s.call_active else 0
        assert s.reselect_pending == want, s.step


def test_devices_lost_is_a_running_count_of_what_the_call_stopped_using():
    lost = 0
    prev = 0
    for s in TRACE:
        if s.call_active and s.call_devices < prev:
            lost += prev - s.call_devices
        prev = s.call_devices
        assert s.call_devices_lost == lost, s.step
    assert TRACE[-1].call_devices_lost == 3


def test_a_webcam_on_the_laptop_itself_would_have_kept_the_call_whole():
    """The contrast column: host-attached devices are not behind the
    monitor's switch, so the count holds at 3 for as long as the call runs."""
    for s in TRACE:
        assert s.cf_call_devices == (3 if s.call_active else 0)
        assert s.call_devices <= s.cf_call_devices
    assert _only("kvm").cf_call_devices - _only("kvm").call_devices == 3


def test_the_map_says_the_same_thing_as_the_engine():
    """Every device region reaches a computer only through the hub and the
    one switch, which is why the engine can give one answer for all five."""
    for device, rid in DEVICE_REGION.items():
        if device == "hub":
            assert _neighbours(rid) >= {"kvm"}
        else:
            assert _neighbours(rid) == {"usb-hub"}, rid
    assert {r for r in _neighbours("kvm") if BY_ID[r].kind == "usbup"} == {"usbc-up", "usbb-up"}
    assert set(DEVICES) == set(DEVICE_REGION)


def test_region_owners_tint_the_panel_by_video_and_the_devices_by_usb():
    for s in TRACE:
        assert set(s.region_owners) <= set(BY_ID)
        assert s.region_owners.get("panel") == (None if s.video_host == "none" else s.video_host)
        for rid in USB_OWNED_REGIONS:
            assert s.region_owners.get(rid) == (s.usb_host if s.devices_on else None), (s.step, rid)


def test_devices_on_is_one_answer_or_none():
    assert devices_on("none", True) == {}
    assert devices_on("laptop", False) == {}
    assert devices_on("desktop", True) == {d: "desktop" for d in DEVICES}


# --- the shutter ------------------------------------------------------------


def test_no_image_whenever_the_shutter_is_closed_whatever_the_host():
    """The spec's second invariant."""
    for s in TRACE:
        if s.shutter_closed:
            assert not s.camera_image
    for in_use in (True, False):
        assert camera_image(in_use, True) is False
    assert camera_image(True, False) is True and camera_image(False, False) is False


def test_closing_the_shutter_leaves_the_camera_enumerated_and_selected():
    """Acceptance: closed shutter, camera still enumerated, no image."""
    closed, opened = [s for s in TRACE if s.phase == "shutter"]
    assert closed.shutter_closed and not closed.camera_image
    assert closed.devices_on["camera"] == "laptop"
    assert closed.call_camera and closed.camera_in_use and closed.call_devices == 3
    assert closed.call_microphones
    assert not opened.shutter_closed and opened.camera_image
    assert opened.call_devices_lost == 0 and opened.reselect_pending == 0


def test_the_shutter_and_the_switch_lose_the_image_in_different_ways():
    closed = [s for s in TRACE if s.shutter_closed][0]
    kvm = _only("kvm")
    assert not closed.camera_image and not kvm.camera_image
    assert closed.call_camera and not kvm.call_camera
    assert closed.devices_on["camera"] == CALL_HOST != kvm.devices_on["camera"]


def test_an_image_needs_an_application_using_the_camera():
    for s in TRACE:
        assert s.camera_in_use == s.call_camera
        assert s.camera_image == (s.camera_in_use and not s.shutter_closed)
    assert not TRACE[2].camera_image  # enumerated, nobody using it
    assert not TRACE[-1].camera_image  # call over


# --- power ------------------------------------------------------------------


def test_the_power_ledger_closes_exactly_on_every_step_inside_dells_maximum():
    """The spec's third invariant, and the acceptance check."""
    for s in TRACE:
        assert s.wall_watts == pytest.approx(
            s.monitor_watts + s.pd_watts_to_laptop + s.downstream_watts, abs=1e-9
        )
        assert s.wall_watts <= MAX_WALL_W == 205.0


def test_power_delivery_never_exceeds_ninety_watts_and_is_zero_unplugged():
    """The spec's fourth invariant."""
    assert PD_WATTS == 90.0 == PD_VOLTS * PD_AMPS
    for s in TRACE:
        assert s.pd_watts_to_laptop <= s.pd_contract_watts <= PD_WATTS
        if not s.laptop_plugged:
            assert s.pd_watts_to_laptop == 0 and s.pd_contract_watts == 0
        laptop, desktop = s.hosts
        assert laptop.charge_watts == s.pd_watts_to_laptop
        assert desktop.charge_watts == 0
    assert not TRACE[0].laptop_plugged and all(s.laptop_plugged for s in TRACE[1:])


def test_power_does_not_follow_the_switch():
    kvm = _only("kvm")
    before = TRACE[kvm.step - 1]
    assert kvm.usb_host == "desktop"
    assert kvm.pd_watts_to_laptop == before.pd_watts_to_laptop > 0
    assert kvm.pd_contract_watts == PD_WATTS
    assert "pd" in kvm.active_regions
    assert "kvm" not in _neighbours("pd")


def test_downstream_ports_stay_inside_their_published_ceilings():
    assert DOWNSTREAM_MAX_W == REAR_USB_A_PORTS * REAR_USB_A_W + FRONT_USB_A_BC12_W + FRONT_USB_C_W == 34.0
    for s in TRACE:
        assert 0 <= s.downstream_watts <= DOWNSTREAM_MAX_W


def test_most_of_dells_maximum_is_power_handed_on():
    """Arithmetic on Dell's figures, independent of the illustrative draws."""
    assert HANDED_ON_MAX_W == 124.0
    assert OWN_MAX_W == 81.0
    assert HANDED_ON_MAX_W / MAX_WALL_W > 0.6
    assert OPERATING_W == 20.9 and OPERATING_W < OWN_MAX_W
    for s in TRACE:
        assert s.monitor_watts <= OWN_MAX_W


def test_standby_and_on_mode_are_dells_figures():
    assert TRACE[0].monitor_watts == STANDBY_W == 0.5 == TRACE[0].wall_watts
    assert TRACE[1].monitor_watts == OPERATING_W == TRACE[-1].monitor_watts


def test_most_of_the_wall_draw_in_the_call_is_not_the_monitor():
    join = _only("join")
    assert join.wall_watts == 119.0
    assert (join.pd_watts_to_laptop + join.downstream_watts) / join.wall_watts > 0.75


@pytest.mark.parametrize(
    "monitor,pd,down,contract",
    [
        (26.0, 91.0, 0.0, 91.0),   # a contract above Dell's 90 W
        (26.0, 80.0, 0.0, 60.0),   # drawing more than the contract
        (26.0, 80.0, 35.0, 90.0),  # more than the ports can give
        (90.0, 90.0, 34.0, 90.0),  # past the 205 W maximum
    ],
)
def test_the_engine_refuses_a_step_past_a_published_ceiling(monitor, pd, down, contract):
    with pytest.raises(ValueError):
        wall_watts(monitor, pd, down, contract)


def test_wall_watts_at_every_ceiling_is_exactly_dells_maximum():
    assert wall_watts(OWN_MAX_W, PD_WATTS, DOWNSTREAM_MAX_W, PD_WATTS) == MAX_WALL_W


# --- what is lit ------------------------------------------------------------


def test_lit_regions_follow_from_the_facts_of_the_step():
    for s in TRACE:
        lit = set(s.active_regions)
        assert "psu" in lit
        assert ({"laptop", "cable-usbc", "usbc-up", "pd"} <= lit) == s.laptop_plugged
        assert ({"scaler", "panel"} <= lit) == (s.video_host != "none")
        assert ({"desktop", "cable-hdmi", "hdmi-in"} <= lit) == (s.video_host == "desktop")
        assert ({"cable-usbb", "usbb-up"} <= lit) == (s.usb_host == "desktop")
        assert (set(DEVICE_REGION.values()) <= lit) == bool(s.devices_on)
        assert len(s.active_regions) == len(lit)


def test_the_switch_is_the_unique_longest_stage():
    costs = [s.cycle_cost for s in TRACE]
    assert costs.index(max(costs)) == _only("kvm").step
    assert costs.count(max(costs)) == 1


# --- the use cases quote the trace ------------------------------------------


def test_use_case_outcomes_quote_the_trace():
    shared, hot = USE_CASES
    values = {o.label: o.value for o in shared.outcomes + hot.outcomes}
    kvm = _only("kvm")
    first_return = [s for s in TRACE if s.phase == "return"][0]
    assert values["Call devices before, at and after the switch"] == (
        f"{TRACE[kvm.step - 1].call_devices}, {kvm.call_devices}, then {first_return.call_devices} until reselected"
    )
    assert values["Devices the laptop finds"].startswith(f"{len(DEVICES)}:")
    assert values["Wall draw in the trace's call (illustrative)"].startswith(f"{_only('join').wall_watts:.0f} W")
    assert f"{MAX_WALL_W:.0f} W" in values["Wall draw in the trace's call (illustrative)"]
