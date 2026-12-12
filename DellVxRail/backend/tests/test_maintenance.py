"""The drain line (DCI-129): how full a vSAN ESA cluster may be before a host
can leave with its data, and the three traces played against it.

The helper is pinned to the item's table; the traces carry the shared
invariants from ``twinkit.testing`` and then what must hold because of the
line: a trace that runs never has fill above it, a refused request moves no
data, and the six-host line drops when the away clock passes 24 hours.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMIES, ANATOMY, SIX_HOST_ANATOMY
from app.engine import NODES, simulate
from app.main import SCENARIOS, app
from app.maintenance import (
    ADAPTIVE_RELAYOUT_H,
    FILL,
    MAINTENANCE_ID,
    PHASE_ORDER,
    SIX_HOSTS_ID,
    SIX_HOST_PHASES,
    SOURCES,
    TOO_FULL_FILL,
    TOO_FULL_ID,
    TOO_FULL_PHASES,
    can_leave,
    drain_line,
    drain_table,
    esa_raid5_layout,
    layout_for,
    overhead,
    simulate_maintenance,
    simulate_six_hosts,
    simulate_too_full,
)
from app.nodeadd import TB_PER_NODE, simulate_node_add
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

client = TestClient(app)

TRACES = {
    MAINTENANCE_ID: (simulate_maintenance, PHASE_ORDER, ANATOMY),
    TOO_FULL_ID: (simulate_too_full, TOO_FULL_PHASES, ANATOMY),
    SIX_HOSTS_ID: (simulate_six_hosts, SIX_HOST_PHASES, SIX_HOST_ANATOMY),
}


# --- the helper --------------------------------------------------------------


def test_the_raid5_layout_follows_the_host_count():
    assert [esa_raid5_layout(n) for n in range(1, 9)] == [
        None, None, (2, 1), (2, 1), (2, 1), (4, 1), (4, 1), (4, 1),
    ]
    assert overhead((2, 1)) == 1.5
    assert overhead((4, 1)) == 1.25
    assert overhead((1, 1)) == 2.0


def test_the_acceptance_values():
    assert drain_line(4, 1) == 0.75
    assert drain_line(6, 1) == pytest.approx(0.8333, abs=5e-5)
    assert drain_line(6, 48) == pytest.approx(0.6944, abs=5e-5)
    assert drain_line(7, 48) == pytest.approx(0.8571, abs=5e-5)


# The item's table, percent to one decimal: (hosts, under 24 h, 24 h or more).
TABLE = [
    (3, None, None),
    (4, 75.0, 75.0),
    (5, 80.0, 80.0),
    (6, 83.3, 69.4),
    (7, 85.7, 85.7),
    (8, 87.5, 87.5),
]


@pytest.mark.parametrize("hosts,short,long", TABLE)
def test_the_table_to_a_tenth_of_a_percent(hosts, short, long):
    for away_h, want in ((1, short), (ADAPTIVE_RELAYOUT_H, long), (48, long)):
        got = drain_line(hosts, away_h)
        if want is None:
            assert got is None
        else:
            assert round(got * 100, 1) == want
    row = next(r for r in drain_table() if r["hosts"] == hosts)
    assert (row["shortPct"], row["longPct"]) == (short, long)


def test_the_window_is_twenty_four_hours_and_closed_below():
    assert ADAPTIVE_RELAYOUT_H == 24
    assert drain_line(6, 23.99) == drain_line(6, 0)
    assert drain_line(6, 24) < drain_line(6, 23.99)


def test_more_hosts_never_lower_the_line_inside_the_window():
    lines = [drain_line(n, 1) for n in range(4, 33)]
    assert lines == sorted(lines) and len(set(lines)) == len(lines)


def test_the_one_exception_is_five_to_six_hosts_on_a_long_absence():
    """Past 24 hours the line rises with every host added except the sixth:
    six hosts fall back into the 2+1 band and land below five."""
    lines = {n: drain_line(n, 48) for n in range(4, 33)}
    drops = [n for n in range(5, 33) if lines[n] < lines[n - 1]]
    assert drops == [6]
    assert lines[6] < lines[4], "six hosts sit below even four on a long absence"
    assert lines[7] > lines[5], "the seventh host is the one that buys headroom"


def test_a_host_cannot_leave_a_cluster_too_small_for_the_layout():
    for hosts in (1, 2, 3):
        assert drain_line(hosts, 1) is None
        assert can_leave(hosts, 0.01, 1) == (False, "no-layout", None)


def test_can_leave_names_what_binds():
    assert can_leave(4, 0.60, 2) == (True, None, 0.75)
    assert can_leave(4, 0.75, 2).ok, "exactly on the line still fits"
    assert can_leave(4, 0.80, 2)[:2] == (False, "capacity")
    # Six hosts at 75%: fits for a short absence, not past the re-layout.
    assert can_leave(6, 0.75, 2).ok
    assert can_leave(6, 0.75, 30)[:2] == (False, "re-layout")
    assert can_leave(6, 0.90, 30)[:2] == (False, "capacity")
    # Slack comes straight off the line.
    assert can_leave(4, 0.70, 2, slack=0.10)[:2] == (False, "capacity")
    assert can_leave(4, 0.70, 2, slack=0.10).line == pytest.approx(0.65)


def test_the_twin_s_four_nodes_get_75_percent_under_either_policy_they_can_carry():
    """The first-run trace promises one node can fail without data loss. On
    four hosts that is RAID-5 2+1 or a RAID-1 mirror; three hosts keep the
    same layout either way, so the line is 3/4 for both. RAID-6 needs six
    hosts and cannot be the twin's policy."""
    assert drain_line(len(NODES), 1, "raid5") == 0.75
    assert drain_line(len(NODES), 1, "raid1") == 0.75
    assert drain_line(len(NODES), 48, "raid5") == 0.75
    assert drain_line(len(NODES), 48, "raid1") == 0.75
    assert layout_for("raid6", len(NODES)) is None
    # RAID-6 at six hosts has no host to spare; seven do.
    assert drain_line(6, 1, "raid6") is None
    assert drain_line(7, 1, "raid6") == pytest.approx(6 / 7)
    with pytest.raises(ValueError):
        layout_for("raid0", 4)


def test_the_helper_agrees_with_fitting_the_bytes():
    """The formula against a direct count: data at ``fill`` fits on N - 1
    hosts, in the layout they imply, exactly when fill is at or under the
    line."""
    for hosts in range(4, 13):
        for away_h in (1, 48):
            line = drain_line(hosts, away_h)
            before = esa_raid5_layout(hosts)
            after = esa_raid5_layout(hosts - 1) if away_h >= 24 else before
            for fill in (line - 0.01, line + 0.01):
                data = fill * hosts / overhead(before)  # in host-capacities
                fits = data * overhead(after) <= hosts - 1
                assert fits == can_leave(hosts, fill, away_h).ok, (hosts, away_h, fill)


# --- the traces: shared invariants -------------------------------------------


@pytest.mark.parametrize("scenario", sorted(TRACES))
def test_trace_invariants(scenario):
    fn, phases, anatomy = TRACES[scenario]
    assert_trace_invariants(fn(), TraceProfile(phases=phases, anatomy=anatomy))
    assert_deterministic(fn)


def test_engine_is_pure():
    import app.maintenance as module

    assert_engine_is_pure(module)


# --- the traces: what the line decides ---------------------------------------


@pytest.mark.parametrize("fn", [simulate_maintenance, simulate_six_hosts])
def test_a_trace_that_runs_holds_zero_above_the_line(fn):
    trace = fn()
    assert [s.phase for s in trace][-1] == "restored"
    for s in trace:
        assert s.fill_above_drain_line_pct == 0, f"step {s.step}"
        # Recount it from the state rather than trusting the field.
        assert s.fill_above_drain_line_pct == round(
            max(0.0, s.fill_pct - s.applied_line_pct), 1
        )


def test_the_happy_path_evacuates_and_returns():
    trace = simulate_maintenance()
    assert [s.phase for s in trace] == PHASE_ORDER
    hosts = len(NODES)
    by = {s.phase: s for s in trace}
    assert by["request"].fill_pct == FILL * 100
    assert by["check"].drain_line_pct == 75.0
    assert by["check"].evacuated_tb == 0, "the check moves nothing"
    # One host's equal share leaves, and the others absorb exactly that.
    used = hosts * TB_PER_NODE * FILL
    assert by["evacuate"].evacuated_tb == used / hosts
    assert by["evacuate"].node_fill_pct == [80.0, 80.0, 80.0, 0.0]
    assert by["service"].vsan_nodes == hosts - 1
    assert by["service"].datastore_tb == (hosts - 1) * TB_PER_NODE
    assert by["service"].used_tb <= by["service"].datastore_tb
    assert "storage-n4" not in by["service"].active_regions
    assert by["return"].vsan_nodes == hosts
    assert by["restored"].node_fill_pct == by["request"].node_fill_pct
    assert by["restored"].used_tb == by["request"].used_tb
    assert {s.raid_layout for s in trace} == {"2+1"}
    assert {s.applied_line_pct for s in trace} == {75.0}, "one line on four hosts"


@pytest.mark.parametrize("fn", [simulate_maintenance, simulate_six_hosts, simulate_too_full])
def test_the_bytes_balance_on_every_step(fn):
    """Each host's fill times its capacity sums to the raw TB in use, the
    data never exceeds the hosts holding it, and no VM stops."""
    trace = fn()
    assert len({s.vms_running for s in trace}) == 1
    for s in trace:
        held = sum(p / 100 * TB_PER_NODE for p in s.node_fill_pct)
        assert held == pytest.approx(s.used_tb, abs=0.05), f"step {s.step}"
        assert all(0 <= p <= 100 for p in s.node_fill_pct), f"step {s.step}"
        assert s.used_tb <= s.datastore_tb, f"step {s.step}"
        assert s.datastore_tb == s.vsan_nodes * TB_PER_NODE


def test_too_full_is_refused_at_the_check_and_no_data_moves():
    trace = simulate_too_full()
    assert [s.phase for s in trace] == ["request", "check", "refuse"]
    assert trace[0].fill_pct == TOO_FULL_FILL * 100 == 80.0
    for s in trace:
        assert s.evacuated_tb == 0, f"step {s.step}: data moved"
        assert s.node_fill_pct == [80.0] * len(NODES), f"step {s.step}"
        assert s.vsan_nodes == len(NODES), f"step {s.step}: a host left vSAN"
        assert s.used_tb == trace[0].used_tb
        assert s.fill_above_drain_line_pct == 5.0
        assert s.failed_regions == [], "nothing is broken; the request is refused"
        # Every host, the leaving one included, is still doing its work.
        for n in NODES:
            assert f"storage-{n}" in s.active_regions
    assert trace[-1].progress_percent == 0, "a refused request leaves nothing half-done"
    assert not can_leave(len(NODES), TOO_FULL_FILL, 2).ok


def test_the_six_host_line_drops_when_the_away_clock_passes_24_hours():
    trace = simulate_six_hosts()
    assert [s.phase for s in trace] == SIX_HOST_PHASES
    assert {s.drain_line_pct for s in trace} == {83.3}
    for s in trace:
        long_absence = s.away_hours >= ADAPTIVE_RELAYOUT_H
        assert s.applied_line_pct == (69.4 if long_absence else 83.3), f"step {s.step}"
    relayout = next(s for s in trace if s.phase == "relayout")
    service = next(s for s in trace if s.phase == "service")
    assert relayout.away_hours == ADAPTIVE_RELAYOUT_H
    assert relayout.elapsed_seconds - service.elapsed_seconds == ADAPTIVE_RELAYOUT_H * 3600
    assert (service.raid_layout, relayout.raid_layout) == ("4+1", "2+1")
    # 2+1 costs 1.5x where 4+1 cost 1.25x: the same data, 20% more raw.
    assert relayout.used_tb == pytest.approx(service.used_tb * 1.5 / 1.25)
    assert relayout.used_tb <= relayout.datastore_tb
    # The host returns and the layout with it.
    assert trace[-1].raid_layout == "4+1"
    assert trace[-1].applied_line_pct == 83.3
    assert trace[-1].used_tb == trace[0].used_tb


def test_the_six_host_prose_names_the_cliff():
    text = " ".join(s.description for s in simulate_six_hosts())
    for figure in ("83.3%", "69.4%", "80%", "85.7%"):
        assert figure in text, figure


def test_every_percentage_in_the_trace_comes_from_the_helper():
    for fn, hosts in ((simulate_maintenance, 4), (simulate_too_full, 4), (simulate_six_hosts, 6)):
        for s in fn():
            assert s.drain_line_pct == round(drain_line(hosts, 0) * 100, 1)
            assert s.applied_line_pct == round(drain_line(hosts, s.away_hours) * 100, 1)


# --- the wire ----------------------------------------------------------------


def test_the_scenarios_are_served_listed_and_sourced():
    listed = {s["id"]: s for s in client.get("/api/scenarios").json()}
    assert [s.id for s in SCENARIOS] == list(listed)
    assert set(listed) == set(ANATOMIES)
    assert listed[MAINTENANCE_ID]["kind"] == "happy"
    assert listed[TOO_FULL_ID]["kind"] == "failure"
    for sid, (fn, phases, anatomy) in TRACES.items():
        assert listed[sid]["phases"] == phases
        assert [s["url"] for s in listed[sid]["sources"]] == [s.url for s in SOURCES]
        r = client.get(f"/api/firstrun?scenario={sid}")
        assert r.status_code == 200
        assert [s["phase"] for s in r.json()["trace"]] == [s.phase for s in fn()]
        regions = client.get(f"/api/anatomy?scenario={sid}").json()["regions"]
        assert len(regions) == len(anatomy.regions)
    refuse = client.get(f"/api/firstrun?scenario={TOO_FULL_ID}").json()["trace"][-1]
    assert refuse["fillAboveDrainLinePct"] == 5.0 and refuse["evacuatedTb"] == 0


def test_the_other_traces_carry_none_of_the_new_fields():
    """The fields are additive: the first-run and node-add traces leave every
    one unset, so their wire format has not moved."""
    new = (
        "raid_layout", "fill_pct", "drain_line_pct", "applied_line_pct",
        "fill_above_drain_line_pct", "node_fill_pct", "used_tb",
        "evacuated_tb", "away_hours",
    )
    for s in [*simulate(), *simulate_node_add()]:
        for name in new:
            assert getattr(s, name) is None, (s.phase, name)
    for path in ("/api/firstrun", "/api/firstrun?scenario=node-add-mismatch"):
        body = client.get(path).content
        assert b"drainLinePct" not in body and b"nodeFillPct" not in body


def test_the_drain_table_route_is_the_helper():
    body = client.get("/api/drainline").json()
    assert body["relayoutHours"] == ADAPTIVE_RELAYOUT_H
    assert body["rows"] == drain_table()
    assert client.get("/api/drainline?level=1").json() == body


def test_the_six_host_map_is_additive_and_identical():
    four = [r.model_dump() for r in ANATOMY.regions]
    six = [r.model_dump() for r in SIX_HOST_ANATOMY.regions]
    assert six[: len(four)] == four
    kinds = lambda n: {r.kind: (r.x, r.w, r.h) for r in SIX_HOST_ANATOMY.regions if r.id.endswith(f"-{n}")}
    assert kinds("n6") == kinds("n5") == kinds("n4")
    assert max(r.y + r.h for r in SIX_HOST_ANATOMY.regions) <= SIX_HOST_ANATOMY.height


def test_the_prose_is_leveled_and_the_scale_is_not_inverted():
    for sid in TRACES:
        def prose(level):
            r = client.get(f"/api/firstrun?scenario={sid}&level={level}")
            return [s["description"] for s in r.json()["trace"]]

        for n, s, e in zip(prose(1), prose(3), prose(5)):
            assert n != s != e
            assert len(n) > len(e), (sid, "the scale is inverted")


def test_the_tour_names_the_cliff_at_six_hosts():
    last = client.get("/api/tour").json()["tour"]["steps"][-1]["script"]
    for figure in ("75%", "83.3%", "69.4%"):
        assert figure in last
