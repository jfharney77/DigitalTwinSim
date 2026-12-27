"""Full-trace invariants for the Pro 14 Premium repair engine: assert over
the whole simulate() trace, no HTTP layer. The test names state the claims."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    FLEET,
    OOB_PHASES,
    OS_KINDS,
    channel_for,
    os_hops,
    reachable,
    shipments,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "working", "failure", "off", "connect", "poweron", "consent", "repair",
    "reboot", "handback",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
BY_ID = {r.id: r for r in ANATOMY.regions}
PATHS = {p.id: p for p in ANATOMY.paths}
HOST = {r.id for r in ANATOMY.regions if r.zone == "host"}


def test_trace_invariants():
    trace = simulate()
    assert_trace_invariants(trace, PROFILE)
    assert_deterministic(simulate)
    assert {s.phase for s in trace} == set(PHASE_ORDER)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


# -- the hero counter -------------------------------------------------------

def test_nothing_is_shipped():
    """The one idea: devicesShipped is zero on every step."""
    assert all(s.devices_shipped == 0 for s in simulate())


def test_devices_shipped_is_computed_from_reachability():
    """The counter is not a constant. It is the count of steps whose need no
    channel could meet, recomputed here from the trace's own fields."""
    trace = simulate()
    for s in trace:
        if s.channel == "in-band":
            assert s.in_band_reachable, s.step
        if s.channel == "out-of-band":
            assert s.out_of_band_reachable, s.step
    assert [s.devices_shipped for s in trace] == shipments(**FLEET)


def test_the_same_steps_without_out_of_band_ship_one_laptop():
    """Take the out-of-band channel away and the same steps end in a box,
    at the first step that needs anything below the operating system."""
    trace = simulate()
    without = shipments(**{**FLEET, "provisioned": False})
    assert [s.shipped_without_oob for s in trace] == without
    assert without[-1] == 1
    first = without.index(1)
    assert trace[first].phase == "connect"
    assert all(not s.os_running for s in trace[first:-1])
    assert all(v == 0 for v in without[:first])


def test_a_cellular_only_laptop_is_shipped_too():
    """The honest limit: AMT has no path over the 5G modem, so on cellular
    alone the same failure ends the same way as having no AMT at all."""
    assert shipments(**{**FLEET, "network": "cellular"})[-1] == 1
    assert shipments(**{**FLEET, "network": "none"})[-1] == 1


# -- reachability truth table -----------------------------------------------

def _oob(**kw) -> bool:
    base = dict(provisioned=True, host_on=False, os_running=False, on_ac=True, network="wifi")
    return reachable(**{**base, **kw})[1]


def _in_band(**kw) -> bool:
    base = dict(provisioned=True, host_on=True, os_running=True, on_ac=True, network="wifi")
    return reachable(**{**base, **kw})[0]


def test_off_and_on_ac_is_reachable_off_and_on_battery_is_not():
    assert _oob(host_on=False, on_ac=True)
    assert not _oob(host_on=False, on_ac=False)
    assert _oob(host_on=True, on_ac=False), "host on: the pack powers the engine"


def test_out_of_band_needs_wifi_and_provisioning():
    assert not _oob(network="cellular")
    assert not _oob(network="cellular", host_on=True)
    assert not _oob(network="none")
    assert not _oob(provisioned=False)


def test_in_band_needs_windows_and_works_over_cellular():
    assert _in_band(network="cellular")
    assert not _in_band(os_running=False)
    assert not _in_band(network="none")


def test_out_of_band_does_not_depend_on_windows():
    for os_running in (True, False):
        assert _oob(host_on=True, os_running=os_running)


def test_channel_choice():
    assert channel_for("none", False, False) == "none"
    assert channel_for("manage", True, True) == "in-band"
    assert channel_for("manage", False, True) == "out-of-band"
    assert channel_for("below-os", True, True) == "out-of-band"
    assert channel_for("below-os", True, False) is None
    assert channel_for("manage", False, False) is None


# -- the path ---------------------------------------------------------------

def test_os_hops_are_counted_from_the_path_data():
    for s in simulate():
        if s.active_path is None:
            assert s.os_hops_on_path == 0
            continue
        hops = PATHS[s.active_path].hops
        counted = sum(1 for h in hops if BY_ID[h].kind in OS_KINDS)
        assert s.os_hops_on_path == counted == os_hops(s.active_path), s.step


def test_out_of_band_steps_have_zero_os_hops_and_in_band_steps_do_not():
    trace = simulate()
    oob = [s for s in trace if s.channel == "out-of-band"]
    inb = [s for s in trace if s.channel == "in-band"]
    assert oob and inb
    assert all(s.os_hops_on_path == 0 for s in oob)
    assert all(s.os_hops_on_path >= 1 for s in inb)


def test_the_path_matches_the_channel_and_is_lit():
    for s in simulate():
        if s.channel == "none":
            assert s.active_path is None, s.step
            continue
        path = PATHS[s.active_path]
        assert path.kind == s.channel, s.step
        for hop in path.hops:
            if hop == "ec" and s.phase != "poweron":
                continue  # the EC is lit when it acts, not whenever it could
            assert hop in s.active_regions, (s.step, hop)


def test_the_channel_follows_the_operating_system():
    """In-band while Windows runs, out-of-band in every phase where IT acts
    with Windows down, and nothing in between."""
    for s in simulate():
        if s.phase in OOB_PHASES:
            assert s.channel == "out-of-band" and not s.os_running, s.step
            assert not s.in_band_reachable, s.step
        elif s.os_running:
            assert s.channel == "in-band", s.step
        else:
            assert s.channel == "none", s.step


def test_in_band_dies_with_windows_and_returns_with_it():
    for s in simulate():
        assert s.in_band_reachable == s.os_running, s.step
        assert ("windows" in s.active_regions) == (
            s.os_running or s.host_state == "booting"
        ), s.step


# -- the always-on band -----------------------------------------------------

def test_the_management_engine_is_lit_on_every_step():
    for s in simulate():
        assert "csme" in s.active_regions, s.step
        assert "ac-adapter" in s.active_regions and s.on_ac, s.step
        assert s.out_of_band_reachable, s.step


def test_with_the_host_off_nothing_in_the_host_band_is_lit():
    off = [s for s in simulate() if s.host_state == "off"]
    assert len(off) >= 2
    for s in off:
        assert not HOST & set(s.active_regions), s.step
        assert "panel" not in s.active_regions, s.step
        assert "wifi" in s.active_regions or s.channel == "none", s.step


def test_it_reaches_the_laptop_while_it_is_off():
    """Connecting and reading inventory happen with the host powered off."""
    connect = [s for s in simulate() if s.phase == "connect"]
    assert all(s.host_state == "off" and s.channel == "out-of-band" for s in connect)
    assert any("me-flash" in s.active_regions for s in connect)


def test_the_modem_and_the_battery_carry_nothing():
    for s in simulate():
        assert "wwan" not in s.active_regions, s.step
        assert "battery" not in s.active_regions, s.step


def test_remote_power_on_goes_through_the_embedded_controller():
    trace = simulate()
    (on,) = [s for s in trace if s.phase == "poweron"]
    assert "ec" in on.active_regions and on.active_path == "oob-control"
    assert trace[on.step - 1].host_state == "off" and on.host_state == "recovery"
    assert [s.step for s in trace if "ec" in s.active_regions] == [on.step]


# -- consent and the session ------------------------------------------------

def test_the_screen_is_never_watched_before_consent():
    trace = simulate()
    consent = next(s for s in trace if s.phase == "consent")
    assert not consent.kvm_session_open
    assert consent.user_actions == trace[consent.step - 1].user_actions + 1
    for s in trace:
        if s.kvm_session_open:
            assert s.step > consent.step
            assert s.active_path == "oob-kvm" and "panel" in s.active_regions


def test_the_session_is_closed_at_hand_back():
    trace = simulate()
    assert not trace[-1].kvm_session_open
    assert {s.phase for s in trace if s.kvm_session_open} == {"repair", "reboot"}


def test_the_user_does_two_things_and_ships_nothing():
    trace = simulate()
    actions = [s.user_actions for s in trace]
    assert actions == sorted(actions) and actions[0] == 0 and actions[-1] == 2


# -- the cost ---------------------------------------------------------------

def test_the_repair_is_the_unique_longest_stage():
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == top]
    assert len(longest) == 1 and longest[0].phase == "repair"
    assert longest[0].duration_minutes == max(s.duration_minutes for s in trace)


def test_the_clock_is_the_sum_of_the_durations():
    total = 0.0
    for s in simulate():
        total += s.duration_minutes
        assert abs(s.elapsed_minutes - total) < 1e-9, s.step


def test_the_repair_takes_about_an_hour_not_a_week():
    from app.engine import SHIP_ROUND_TRIP_DAYS

    trace = simulate()
    failed = next(s for s in trace if s.phase == "failure")
    outage = trace[-1].elapsed_minutes - (failed.elapsed_minutes - failed.duration_minutes)
    assert 30 <= outage <= 120
    assert SHIP_ROUND_TRIP_DAYS * 8 * 60 > 10 * outage


def test_the_trace_starts_and_ends_managed_in_band():
    trace = simulate()
    for s in (trace[0], trace[-1]):
        assert s.host_state == "running" and s.channel == "in-band"
        assert s.active_path == "in-band"
