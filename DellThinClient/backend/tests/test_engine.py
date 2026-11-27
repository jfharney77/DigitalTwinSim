"""Full-trace invariants for the thin-client session engine: assert over the
whole simulate() trace, no HTTP layer. The test names state the claims."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    DEFAULT_ROUTE,
    DEVICE_CONFIG_KB,
    FRAME_MB,
    ROUTES,
    _steps,
    data_ledger,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "boot", "checkin", "signin", "connect",
    "work", "drop", "resume", "powerloss", "empty",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
ENDPOINT = {r.id for r in ANATOMY.regions if r.zone == "endpoint"}
DATACENTRE = {r.id for r in ANATOMY.regions if r.zone == "datacentre"}
BY_KIND = {r.kind: r.id for r in ANATOMY.regions}


def _first(phase: str) -> int:
    return next(s.step for s in simulate() if s.phase == phase)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_no_user_data_ever_lives_on_the_device():
    """The one idea: userDataOnDeviceMb is zero on every step."""
    for s in simulate():
        assert s.user_data_on_device_mb == 0, f"step {s.step} ({s.phase})"


def test_the_session_demonstrably_does_work():
    """Zero on the device proves nothing unless work happened. It did: a
    file was saved and megabytes were written, counted on the far side."""
    trace = simulate()
    assert trace[-1].files_saved >= 1
    assert trace[-1].session_data_mb > 4
    typed = sum(s["typed"] for s in _steps())
    assert typed >= 2000


def test_the_ledger_is_recomputed_from_the_writes():
    """sessionDataMb is the running sum of what the steps wrote to
    datacentre-routed kinds; nothing is asserted that is not computed."""
    total = 0.0
    for raw, s in zip(_steps(), simulate()):
        for kind, mb in raw["writes"]:
            if ROUTES.get(kind, DEFAULT_ROUTE) == "datacentre":
                total += mb
        assert abs(s.session_data_mb - total) < 1e-9, s.step


def test_an_unrouted_write_would_land_on_the_device():
    """The zero is not a copy. A kind of data the ledger has no route for
    lands on local storage, as on an ordinary PC, and the counter moves."""
    assert DEFAULT_ROUTE == "device"
    assert data_ledger([("document", 2.4)])["device"] == 0
    assert data_ledger([("document", 2.4)])["datacentre"] == 2.4
    assert data_ledger([("local-download", 2.4)])["device"] == 2.4
    assert data_ledger([("frame", FRAME_MB)]) == {
        "datacentre": 0.0, "volatile": FRAME_MB, "device": 0.0,
    }


def test_every_kind_the_session_writes_has_a_route():
    kinds = {kind for raw in _steps() for kind, _ in raw["writes"]}
    assert kinds and kinds <= set(ROUTES)
    assert "device" not in ROUTES.values()


def test_what_the_device_holds_is_configuration_and_it_never_changes():
    """The device is not literally empty: it holds an OS image and policy.
    That config is the same on the last step as on the first."""
    trace = simulate()
    assert DEVICE_CONFIG_KB > 0
    assert {s.device_config_kb for s in trace} == {DEVICE_CONFIG_KB}
    assert trace[0].active_regions == ["flash"]
    assert ENDPOINT & set(trace[-1].active_regions) == {"flash"}


def test_the_frame_is_volatile():
    """The picture on screen is in RAM while the device shows a session,
    one frame's worth, and gone the moment power is."""
    for s in simulate():
        showing = s.device_powered and s.session_status != "none"
        assert s.frames_in_ram_mb == (FRAME_MB if showing else 0), s.step
    assert abs(FRAME_MB - 1920 * 1080 * 4 / 1e6) < 0.05


def test_nothing_uses_the_network_before_the_image_is_verified():
    trace = simulate()
    boot = _first("boot")
    for s in trace[: boot + 1]:
        assert not s.link_up and "link" not in s.active_regions, s.step
    assert "secure-boot" in trace[boot].active_regions


def test_policy_then_identity_then_desktop():
    assert _first("boot") < _first("checkin") < _first("signin") < _first("connect")
    for s in simulate():
        if s.phase in ("off", "boot", "checkin", "signin"):
            assert s.session_status == "none", s.step
            assert not DATACENTRE & set(s.active_regions), s.step


def test_wms_configures_and_then_stands_aside():
    """Wyse Management Suite is lit in the check-in and in no session step:
    no pixel or keystroke passes through the management console."""
    lit = {s.phase for s in simulate() if BY_KIND["wms"] in s.active_regions}
    assert lit == {"checkin"}


def test_the_broker_introduces_and_reattaches_and_nothing_else():
    lit = {s.phase for s in simulate() if BY_KIND["broker"] in s.active_regions}
    assert lit == {"signin", "resume"}
    ident = {s.phase for s in simulate() if BY_KIND["identity"] in s.active_regions}
    assert ident == {"signin"}


def test_pixels_come_down_and_keystrokes_go_up_only_in_a_live_session():
    for s in simulate():
        live = s.session_status == "active" and s.link_up and s.device_powered
        assert (s.pixels_down_mbps > 0) == live, s.step
        assert (s.input_up_kbps > 0) == live, s.step
        assert (s.round_trip_ms > 0) == live, s.step
        if live:
            # The asymmetry: input is a small fraction of the pixel stream.
            assert s.input_up_kbps < s.pixels_down_mbps * 1000 / 10, s.step
            assert {"link", "gateway", "desktop"} <= set(s.active_regions), s.step


def test_the_link_is_lit_exactly_when_it_carries_something():
    for s in simulate():
        assert ("link" in s.active_regions) == s.link_up, s.step
        if not s.device_powered:
            assert not s.link_up, s.step


def test_a_save_lands_in_the_datacentre():
    trace = simulate()
    i = next(s.step for s in trace if s.files_saved == 1)
    assert trace[i].phase == "work"
    assert trace[i].session_data_mb > trace[i - 1].session_data_mb
    assert trace[i].unsaved_keystrokes_held == 0
    assert BY_KIND["userdata"] in trace[i].active_regions
    assert trace[i].user_data_on_device_mb == 0


def test_the_link_drop_pauses_the_work_without_losing_it():
    """The honest cost and its limit, on the same step."""
    trace = simulate()
    i = _first("drop")
    before, drop = trace[i - 1], trace[i]
    assert before.unsaved_keystrokes_held > 0, "nothing was at risk"
    assert not drop.link_up and drop.device_powered
    assert drop.pixels_down_mbps == 0 and drop.input_up_kbps == 0
    assert drop.session_status == "disconnected"
    assert drop.work_paused_seconds > before.work_paused_seconds
    assert drop.unsaved_keystrokes_held == before.unsaved_keystrokes_held
    assert drop.session_data_mb == before.session_data_mb
    assert drop.files_saved == before.files_saved
    assert {"desktop", "hosts"} <= set(drop.active_regions)
    assert "gateway" not in drop.active_regions


def test_only_the_link_drop_pauses_the_work():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        if b.work_paused_seconds > a.work_paused_seconds:
            assert b.phase == "drop", b.step
    assert trace[-1].work_paused_seconds > 0, "the cost must be shown"


def test_the_link_drop_is_the_longest_stage():
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == top]
    assert len(longest) == 1 and longest[0].phase == "drop"


def test_the_same_session_comes_back():
    trace = simulate()
    drop, resume = trace[_first("drop")], trace[_first("resume")]
    assert resume.session_status == "active" and resume.link_up
    assert resume.unsaved_keystrokes_held == drop.unsaved_keystrokes_held > 0
    assert resume.files_saved == drop.files_saved


def test_a_power_cut_takes_the_frame_and_nothing_else():
    trace = simulate()
    i = _first("powerloss")
    before, cut = trace[i - 1], trace[i]
    assert before.device_powered and not cut.device_powered
    assert before.frames_in_ram_mb > 0 and cut.frames_in_ram_mb == 0
    assert cut.session_status == "disconnected", "the session must survive"
    assert cut.unsaved_keystrokes_held == before.unsaved_keystrokes_held > 0
    assert cut.session_data_mb == before.session_data_mb
    assert cut.files_saved == before.files_saved
    assert not ENDPOINT & set(cut.active_regions)
    assert {"desktop", "hosts"} <= set(cut.active_regions)


def test_work_is_never_undone():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        assert b.session_data_mb >= a.session_data_mb, b.step
        assert b.files_saved >= a.files_saved, b.step
        if b.files_saved == a.files_saved:
            assert b.unsaved_keystrokes_held >= a.unsaved_keystrokes_held, b.step


def test_a_dark_device_lights_nothing_but_its_flash():
    for s in simulate():
        if not s.device_powered:
            assert ENDPOINT & set(s.active_regions) <= {"flash"}, s.step
