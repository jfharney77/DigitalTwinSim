"""Full-trace invariants for the Pro Precision 7 R1 session engine: assert
over the whole simulate() trace, no HTTP layer. The test names state the
claims."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    DEFAULT_ROUTE,
    FRAME_MB,
    PSU_WATTS,
    ROUTES,
    _steps,
    data_ledger,
    power_ledger,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "racked", "wake", "boot", "connect", "load", "interact",
    "render", "drop", "resume", "finish", "signout",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
DESK = {r.id for r in ANATOMY.regions if r.zone == "desk"}
RACK = {r.id for r in ANATOMY.regions if r.zone in ("service", "compute")}
BY_KIND = {r.kind: r.id for r in ANATOMY.regions}
SESSION_PATH = {BY_KIND["link"], BY_KIND["nic"], BY_KIND["sender"]}


def _first(phase: str) -> int:
    return next(s.step for s in simulate() if s.phase == phase)


def _at(phase: str):
    return simulate()[_first(phase)]


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_every_phase_appears():
    assert [s.phase for s in simulate()] == PHASE_ORDER


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


# ---- The one idea: the workstation has left the desk -----------------------


def test_no_project_data_is_ever_at_the_desk():
    for s in simulate():
        assert s.project_data_at_desk_gb == 0, f"step {s.step} ({s.phase})"


def test_no_workstation_watt_is_ever_drawn_at_the_desk():
    for s in simulate():
        assert s.workstation_watts_at_desk == 0, f"step {s.step} ({s.phase})"


def test_the_session_demonstrably_does_work():
    """Zero at the desk proves nothing unless work happened. It did: over a
    hundred gigabytes moved, a GPU ran at its full rating, a job finished."""
    trace = simulate()
    assert trace[-1].project_data_in_rack_gb > 100
    assert max(s.rack_watts for s in trace) > 400
    assert max(s.gpu_load_percent for s in trace) == 100
    assert trace[-1].job_progress_percent == 100


def test_the_data_ledger_is_recomputed_from_the_placements():
    total = 0.0
    for raw, s in zip(_steps(), simulate()):
        for kind, gb in raw["placements"]:
            if ROUTES.get(kind, DEFAULT_ROUTE) == "rack":
                total += gb
        assert abs(s.project_data_in_rack_gb - total) < 1e-9, s.step


def test_an_unrouted_placement_would_land_at_the_desk():
    """The zero is not a copy. A kind of data the ledger has no route for
    lands at the desk, as with a tower, and the counter moves."""
    assert DEFAULT_ROUTE == "desk"
    assert data_ledger([("scene", 112.0)]) == {"rack": 112.0, "volatile": 0.0, "desk": 0.0}
    assert data_ledger([("local-copy", 112.0)])["desk"] == 112.0
    assert data_ledger([("frame", 0.03)])["volatile"] == 0.03


def test_every_kind_the_session_places_has_a_route():
    kinds = {kind for raw in _steps() for kind, _ in raw["placements"]}
    assert kinds == set(ROUTES)
    assert "desk" not in ROUTES.values()


def test_the_power_ledger_is_recomputed_from_the_map():
    """rackWatts is the sum of the step's loads whose regions are drawn in
    the chassis; the placement comes from the anatomy, not from the engine."""
    for raw, s in zip(_steps(), simulate()):
        assert set(raw["loads"]) <= RACK, s.step
        assert abs(s.rack_watts - sum(raw["loads"].values())) < 1e-9, s.step


def test_a_load_at_the_desk_would_move_the_desk_counter():
    """The other zero is not a copy either. The same 300 W drawn by a region
    at the desk, or by one that is not on the map, counts at the desk."""
    assert power_ledger({"gpu": 300.0}) == {"rack": 300.0, "desk": 0.0}
    assert power_ledger({"tower-space": 300.0}) == {"rack": 0.0, "desk": 300.0}
    assert power_ledger({"a-gpu-under-the-desk": 300.0})["desk"] == 300.0


def test_the_space_under_the_desk_is_never_lit():
    ghost = BY_KIND["ghost"]
    for s in simulate():
        assert ghost not in s.active_regions, s.step


def test_one_workstation_one_user():
    """Dell's 1:1: the host has no user or one, and a user exists exactly
    while a session does."""
    for s in simulate():
        assert s.users_on_host in (0, 1)
        assert (s.users_on_host == 1) == (s.session_status != "none"), s.step


# ---- Power, heat and noise stay in the rack --------------------------------


def test_one_supply_can_carry_the_peak():
    """Which is what makes the optional second supply redundancy."""
    peak = max(s.rack_watts for s in simulate())
    assert peak <= PSU_WATTS
    assert PSU_WATTS == 800


def test_the_long_job_is_the_power_peak_and_the_gpu_is_at_its_rating():
    trace = simulate()
    peak = max(s.rack_watts for s in trace)
    assert {s.phase for s in trace if s.rack_watts == peak} == {"render", "drop", "resume"}
    raw = _steps()[_first("render")]
    assert raw["loads"]["gpu"] == 300 and raw["loads"]["cpu"] == 125


def test_fans_follow_the_watts():
    """More heat never means slower fans, and the fans are lit whenever the
    host is powered."""
    trace = simulate()
    by_watts = sorted(trace, key=lambda s: s.rack_watts)
    for a, b in zip(by_watts, by_watts[1:]):
        assert a.fan_percent <= b.fan_percent, (a.step, b.step)
    for s in trace:
        assert (BY_KIND["cooling"] in s.active_regions) == s.host_powered, s.step
        assert (s.fan_percent > 0) == s.host_powered, s.step
        assert BY_KIND["power"] in s.active_regions, s.step


def test_standby_is_a_trickle():
    s = simulate()[0]
    assert not s.host_powered and 0 < s.rack_watts < 10


# ---- Management stands aside ------------------------------------------------


def test_vpro_wakes_the_machine_and_then_stands_aside():
    lit = {s.phase for s in simulate() if BY_KIND["management"] in s.active_regions}
    assert lit == {"racked", "wake"}
    trace = simulate()
    assert not trace[_first("racked")].host_powered
    assert trace[_first("wake")].host_powered


def test_nobody_at_the_desk_is_needed_to_start_it():
    for s in simulate():
        if s.phase in ("racked", "wake", "boot"):
            assert not DESK & set(s.active_regions), s.step
            assert not s.link_up and s.session_status == "none", s.step


# ---- The session path -------------------------------------------------------


def test_pixels_come_down_and_input_goes_up_only_in_a_live_session():
    for s in simulate():
        live = s.session_status == "active" and s.link_up and s.host_powered
        assert (s.pixels_down_mbps > 0) == live, s.step
        assert (s.input_up_kbps > 0) == live, s.step
        assert (s.round_trip_ms > 0) == live, s.step
        if live:
            # The asymmetry: input is a small fraction of the pixel stream.
            assert s.input_up_kbps < s.pixels_down_mbps * 1000 / 10, s.step
            assert SESSION_PATH | {BY_KIND["gpu"]} <= set(s.active_regions), s.step


def test_the_link_is_lit_exactly_when_it_carries_something():
    for s in simulate():
        assert (BY_KIND["link"] in s.active_regions) == s.link_up, s.step


def test_the_desk_holds_one_volatile_frame_and_only_while_a_session_exists():
    for s in simulate():
        showing = s.session_status != "none"
        assert s.desk_frame_mb == (FRAME_MB if showing else 0), s.step
    assert abs(FRAME_MB - 3840 * 2160 * 4 / 1e6) < 0.05


def test_the_project_loads_inside_the_chassis():
    trace = simulate()
    i = _first("load")
    assert trace[i].project_data_in_rack_gb - trace[i - 1].project_data_in_rack_gb == 112
    assert {BY_KIND["storage"], BY_KIND["memory"], BY_KIND["gpu"]} <= set(trace[i].active_regions)
    # The link carries a loading screen, not the project.
    assert trace[i].pixels_down_mbps < _at("interact").pixels_down_mbps


def test_interaction_is_the_heaviest_stream():
    """A changing 4K viewport, not a static progress view, sets the link's
    size; the bursts at connect and resume are repaints."""
    trace = simulate()
    steady = [s for s in trace if s.phase in ("load", "interact", "render", "finish")]
    assert max(steady, key=lambda s: s.pixels_down_mbps).phase == "interact"
    assert _at("interact").input_up_kbps == max(s.input_up_kbps for s in trace)


# ---- The honest cost, and its limit ------------------------------------------


def test_the_link_drop_blinds_the_user_and_does_not_stop_the_job():
    trace = simulate()
    i = _first("drop")
    before, drop = trace[i - 1], trace[i]
    assert 0 < before.job_progress_percent < 100, "nothing was running"
    assert not drop.link_up and drop.host_powered
    assert drop.pixels_down_mbps == 0 and drop.input_up_kbps == 0
    assert drop.session_status == "disconnected" and drop.users_on_host == 1
    assert drop.interactive_paused_seconds > before.interactive_paused_seconds
    # The limit of the cost: the workload is untouched and still advancing.
    assert drop.job_progress_percent > before.job_progress_percent
    assert drop.rack_watts == before.rack_watts
    assert drop.gpu_load_percent == 100
    assert drop.project_data_in_rack_gb == before.project_data_in_rack_gb
    assert not SESSION_PATH & set(drop.active_regions)
    assert BY_KIND["gpu"] in drop.active_regions


def test_only_the_link_drop_costs_interaction():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        if b.interactive_paused_seconds > a.interactive_paused_seconds:
            assert b.phase == "drop", b.step
    assert trace[-1].interactive_paused_seconds > 0, "the cost must be shown"


def test_the_same_session_comes_back_further_along():
    drop, resume = _at("drop"), _at("resume")
    assert resume.session_status == "active" and resume.link_up
    assert resume.job_progress_percent > drop.job_progress_percent
    assert resume.project_data_in_rack_gb == drop.project_data_in_rack_gb


def test_the_long_job_is_the_longest_stage():
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == top]
    assert len(longest) == 1 and longest[0].phase == "render"


def test_work_is_never_undone():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        assert b.project_data_in_rack_gb >= a.project_data_in_rack_gb, b.step
        assert b.job_progress_percent >= a.job_progress_percent, b.step


def test_the_output_is_written_in_the_rack():
    trace = simulate()
    i = _first("finish")
    assert trace[i].job_progress_percent == 100 > trace[i - 1].job_progress_percent
    assert trace[i].project_data_in_rack_gb - trace[i - 1].project_data_in_rack_gb == 38
    assert BY_KIND["storage"] in trace[i].active_regions


def test_afterwards_the_desk_is_dark_and_the_rack_is_still_on():
    end = simulate()[-1]
    assert not DESK & set(end.active_regions)
    assert end.host_powered and end.users_on_host == 0
    assert end.desk_frame_mb == 0 and end.project_data_at_desk_gb == 0
    assert BY_KIND["storage"] in end.active_regions
