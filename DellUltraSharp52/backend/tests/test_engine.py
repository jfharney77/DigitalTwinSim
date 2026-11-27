"""Full-trace invariants for the U5226KW desk engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims.

A note on what can fail here. A step authors only who is connected, who is
shown, who has the keyboard and a few watts; the pixel, cable, bandwidth and
power figures are computed. The tests recompute them independently, and check
the things the sums must sit inside: the panel's pixel count, the port list on
the map, the input links, the 140 W contract and Dell's 430 W maximum.
"""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    BITS_PER_PIXEL,
    DP14_HBR3_GBPS,
    LAYOUTS,
    LINK_GBPS,
    LOSS_FRACTION,
    MAX_WALL_W,
    OPERATING_W,
    PANEL_HEIGHT_PX,
    PANEL_PIXELS,
    PANEL_PPI,
    PANEL_WIDTH_PX,
    PD_AMPS,
    PD_VOLTS,
    PD_WATTS,
    REFRESH_HZ,
    SOURCE_IDS,
    SOURCES,
    STANDBY_W,
    cables_for,
    compression_needed,
    diagonal_inches,
    layout_table,
    quads_for,
    raw_gbps,
    simulate,
    split,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "standby", "attach", "display", "hub", "second", "split", "kvm", "four",
    "roam", "steady",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
BY_ID = {r.id: r for r in ANATOMY.regions}
QUADS = {r.id for r in ANATOMY.regions if r.kind == "panel"}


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


# --- the one idea: the monitor is the hub -----------------------------------


def test_no_dock_and_no_extra_monitor_on_any_step():
    for s in simulate():
        assert s.docks_on_desk == 0 and s.extra_monitors == 0, s.step
        assert s.keyboards_on_desk == 1, s.step


def test_the_zero_docks_is_what_the_map_shows():
    """The counter is not asserted in a vacuum: on the drawn map the number
    of non-cable regions between a computer and the monitor is counted, and
    it is the counter's value."""
    cable_kinds = {"cable", "videolink", "usblink"}
    boxes_between = 0
    for src in (r for r in ANATOMY.regions if r.kind == "source"):
        for n in _neighbours(src.id):
            if BY_ID[n].kind not in cable_kinds:
                boxes_between += 1
            else:
                boxes_between += sum(
                    1 for m in _neighbours(n) - {src.id} if BY_ID[m].zone != "monitor"
                )
    assert boxes_between == 0
    assert all(s.docks_on_desk == boxes_between for s in simulate())
    monitors = {r.zone for r in ANATOMY.regions if r.kind == "panel"}
    assert len(monitors) - 1 == 0 == simulate()[-1].extra_monitors


def test_a_conventional_desk_would_need_four_monitors_two_docks_four_keyboards():
    last = simulate()[-1]
    assert (last.cf_monitors, last.cf_docks, last.cf_keyboards) == (4, 2, 4)
    assert (1 + last.extra_monitors, last.docks_on_desk, last.keyboards_on_desk) == (1, 0, 1)


def test_the_counterfactual_is_computed_from_who_is_on_the_desk():
    laptops = {sid for sid, *_mid, laptop in SOURCES if laptop}
    assert laptops == {"pc-a", "pc-c"}
    for s in simulate():
        connected = {x.id for x in s.sources if x.connected}
        shown = {x.id for x in s.sources if x.shown}
        assert s.cf_monitors == len(shown) == s.sources_shown, s.step
        assert s.cf_keyboards == len(connected) == s.sources_connected, s.step
        assert s.cf_docks == len(laptops & connected), s.step
        assert shown <= connected, s.step


def test_one_laptop_gets_power_display_usb_and_network_on_one_cable():
    hub = next(s for s in simulate() if s.phase == "hub")
    assert hub.cables_to_monitor == 1 and hub.sources_connected == 1
    a = hub.sources[0]
    assert a.id == "pc-a" and a.cables == 1
    assert a.charge_watts > 0 and a.shown and a.has_keyboard
    assert {"tb-in", "scaler", "kvm", "usb-hub", "peripherals", "ethernet", "psu"} <= set(
        hub.active_regions
    )


# --- the pixel ledger -------------------------------------------------------


def test_region_pixels_sum_exactly_to_the_panel_whenever_anything_is_shown():
    assert PANEL_PIXELS == 6144 * 2560 == 15_728_640
    for s in simulate():
        total = sum(x.region_width_px * x.region_height_px for x in s.sources)
        assert s.pixels_assigned == total, s.step
        if s.sources_shown:
            assert total == PANEL_PIXELS, s.step
        else:
            assert total == 0 and s.layout == "none", s.step
        for x in s.sources:
            assert x.pixels == x.region_width_px * x.region_height_px
            assert (x.pixels > 0) == x.shown, (s.step, x.id)


def test_sharing_creates_no_pixels():
    """One computer has the panel; two have half each; four a quarter each."""
    per = {}
    for s in simulate():
        if s.sources_shown:
            sizes = {(x.region_width_px, x.region_height_px) for x in s.sources if x.shown}
            assert len(sizes) == 1, s.step
            per[s.sources_shown] = sizes.pop()
    assert per == {1: (6144, 2560), 2: (3072, 2560), 4: (3072, 1280)}
    for n, (w, h) in per.items():
        assert n * w * h == PANEL_PIXELS


@pytest.mark.parametrize("cols,rows", [(1, 1), (2, 1), (2, 2), (4, 1), (3, 1), (4, 2), (1, 2), (8, 4)])
def test_split_tiles_the_panel_with_no_gap_and_no_overlap(cols, rows):
    tiles = split(cols, rows)
    assert len(tiles) == cols * rows
    assert sum(w * h for _x, _y, w, h in tiles) == PANEL_PIXELS
    for i, (ax, ay, aw, ah) in enumerate(tiles):
        assert 0 <= ax and ax + aw <= PANEL_WIDTH_PX and 0 <= ay and ay + ah <= PANEL_HEIGHT_PX
        for bx, by, bw, bh in tiles[i + 1:]:
            assert ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay


def test_split_refuses_a_cut_that_leaves_a_pixel_over():
    with pytest.raises(ValueError):
        split(5, 1)  # 6144 is not divisible by 5
    with pytest.raises(ValueError):
        split(1, 3)  # 2560 is not divisible by 3
    with pytest.raises(ValueError):
        split(0, 1)


def test_the_layout_matches_the_number_shown():
    for s in simulate():
        cols, rows = LAYOUTS[s.layout]
        assert cols * rows == s.sources_shown, s.step


def test_drawn_quarters_are_owned_exactly_when_something_is_shown():
    for s in simulate():
        if not s.sources_shown:
            assert s.region_owners == {}, s.step
            assert not QUADS & set(s.active_regions)
            continue
        assert set(s.region_owners) == QUADS, s.step
        assert QUADS <= set(s.active_regions)
        shown = [x.id for x in s.sources if x.shown]
        counts = {sid: list(s.region_owners.values()).count(sid) for sid in shown}
        # Equal shares of the drawing, like equal shares of the pixels.
        assert set(counts.values()) == {4 // len(shown)}, s.step


def test_two_way_split_gives_left_and_right_columns():
    assert quads_for("2x1", 0) == ["panel-q1", "panel-q3"]
    assert quads_for("2x1", 1) == ["panel-q2", "panel-q4"]
    left = BY_ID["panel-q1"].x
    assert BY_ID["panel-q3"].x == left < BY_ID["panel-q2"].x == BY_ID["panel-q4"].x


def test_the_panels_diagonal_follows_from_dells_resolution_and_density():
    """6144 x 2560 at 129 ppi is 51.6 inches: Dell's 51.5-inch panel, flat."""
    assert abs(diagonal_inches(PANEL_WIDTH_PX, PANEL_HEIGHT_PX) - 51.5) < 0.3
    assert PANEL_PPI == 129.0


def test_the_layout_table_closes_on_every_row():
    rows = {r.layout: r for r in layout_table()}
    assert list(rows) == ["1x1", "2x1", "2x2", "4x1"]
    for r in rows.values():
        assert r.pixels_each * r.regions == r.pixels_total == PANEL_PIXELS
        assert r.pixels_each == r.region_width_px * r.region_height_px
    assert rows["2x1"].diagonal_inches == 31.0
    assert rows["2x2"].diagonal_inches == 25.8
    assert rows["1x1"].dp14_compression > 2 > rows["2x1"].dp14_compression > 1
    assert rows["2x2"].dp14_compression == 1.0 == rows["4x1"].dp14_compression


# --- the cable ledger: the honest cost --------------------------------------


def test_cables_are_one_for_thunderbolt_and_two_for_each_other_source():
    assert [cables_for(s) for s in SOURCE_IDS] == [1, 2, 2, 2]
    seen = []
    for s in simulate():
        expect = sum(cables_for(x.id) for x in s.sources if x.connected)
        assert s.cables_to_monitor == expect, s.step
        seen.append(s.cables_to_monitor)
    assert seen[0] == 0 and seen[-1] == 7
    assert sorted(set(seen)) == [0, 1, 3, 7]
    assert seen == sorted(seen)


def test_the_cable_count_is_the_wire_count_on_the_map():
    for sid in SOURCE_IDS:
        assert cables_for(sid) == len(_neighbours(sid)), sid


def test_four_upstream_paths_is_where_four_computers_comes_from():
    upstream = [r for r in ANATOMY.regions if r.kind in {"thunderbolt", "usbup"}]
    assert len(upstream) == len(SOURCES) == 4
    assert max(s.sources_connected for s in simulate()) == 4


# --- the keyboard -----------------------------------------------------------


def test_exactly_one_computer_has_the_keyboard_once_the_hub_is_up():
    trace = simulate()
    hub = next(s for s in trace if s.phase == "hub")
    for s in trace:
        holders = [x.id for x in s.sources if x.has_keyboard]
        if s.step < hub.step:
            assert s.kvm_owner is None and holders == [], s.step
            assert not {"kvm", "usb-hub", "peripherals", "ethernet"} & set(s.active_regions)
        else:
            assert holders == [s.kvm_owner], s.step
            owner = next(x for x in s.sources if x.id == s.kvm_owner)
            assert owner.connected, s.step
            assert {"kvm", "usb-hub", "peripherals"} <= set(s.active_regions)


def test_the_keyboard_visits_more_than_one_computer_and_never_changes_the_picture():
    trace = simulate()
    owners = [s.kvm_owner for s in trace if s.kvm_owner]
    assert len(set(owners)) >= 3
    for prev, cur in zip(trace, trace[1:]):
        if cur.phase in {"kvm", "roam"}:
            assert cur.kvm_owner != prev.kvm_owner, cur.step
            assert cur.layout == prev.layout and cur.region_owners == prev.region_owners
            assert cur.pd_contract_watts == prev.pd_contract_watts
            assert cur.host_watts == prev.host_watts


def test_power_does_not_follow_the_keyboard():
    """Only the Thunderbolt computer is ever charged, whoever has the keyboard."""
    roam = next(s for s in simulate() if s.phase == "roam")
    holder = next(x for x in roam.sources if x.has_keyboard)
    assert holder.id == "pc-c" and holder.charge_watts == 0
    a = next(x for x in roam.sources if x.id == "pc-a")
    assert not a.has_keyboard and a.charge_watts > 0
    for s in simulate():
        for x in s.sources:
            if x.input != "thunderbolt":
                assert x.charge_watts == 0, (s.step, x.id)
        assert sum(x.charge_watts for x in s.sources) == s.host_watts, s.step


# --- bandwidth --------------------------------------------------------------


def test_raw_stream_is_pixels_times_refresh_times_depth():
    assert (REFRESH_HZ, BITS_PER_PIXEL) == (120, 30)
    assert raw_gbps(6144, 2560) == pytest.approx(56.623, abs=1e-3)
    assert raw_gbps(3072, 2560) == pytest.approx(28.312, abs=1e-3)
    assert raw_gbps(3072, 1280) == pytest.approx(14.156, abs=1e-3)
    assert DP14_HBR3_GBPS == pytest.approx(25.92)
    for s in simulate():
        for x in s.sources:
            assert x.raw_gbps == raw_gbps(x.region_width_px, x.region_height_px)
            assert x.link_gbps == LINK_GBPS[x.input]
            assert x.compression_needed == compression_needed(x.raw_gbps, x.link_gbps)
            assert x.raw_gbps / x.compression_needed <= x.link_gbps + 1e-3


def test_the_full_panel_needs_compression_and_a_quarter_does_not():
    trace = simulate()
    full = next(s for s in trace if s.layout == "1x1").sources[0]
    assert full.compression_needed > 2.18
    four = next(s for s in trace if s.layout == "2x2")
    assert all(x.compression_needed == 1.0 for x in four.sources)
    assert compression_needed(10, 20) == 1.0


# --- power ------------------------------------------------------------------


def test_the_power_ledger_closes_on_every_step_inside_dells_maximum():
    for s in simulate():
        parts = s.display_watts + s.host_watts + s.downstream_watts + s.loss_watts
        assert s.wall_watts == pytest.approx(parts, abs=1e-6), s.step
        assert s.loss_watts == pytest.approx(
            LOSS_FRACTION * (s.host_watts + s.downstream_watts), abs=1e-3
        )
        assert s.wall_watts <= MAX_WALL_W, s.step


def test_standby_is_dells_half_watt_and_the_contract_is_dells_140():
    trace = simulate()
    assert trace[0].wall_watts == STANDBY_W == 0.5
    assert PD_VOLTS * PD_AMPS == PD_WATTS == 140.0
    for s in trace:
        connected = any(x.id == "pc-a" and x.connected for x in s.sources)
        assert s.pd_contract_watts == (PD_WATTS if connected else 0), s.step
        assert s.host_watts <= s.pd_contract_watts, s.step
    assert max(s.host_watts for s in trace) > 100  # the contract is used


def test_display_power_does_not_depend_on_how_the_panel_is_shared():
    """One backlight: the display draws Dell's operating figure with one
    region lit or four."""
    by_layout = {}
    for s in simulate():
        if s.sources_shown:
            by_layout.setdefault(s.layout, set()).add(s.display_watts)
            assert "backlight" in s.active_regions and "scaler" in s.active_regions
        else:
            assert "backlight" not in s.active_regions
    assert by_layout == {"1x1": {OPERATING_W}, "2x1": {OPERATING_W}, "2x2": {OPERATING_W}}


def test_most_of_the_wall_draw_at_steady_use_is_hub_not_display():
    last = simulate()[-1]
    assert last.wall_watts == pytest.approx(239.64)
    assert last.display_watts / last.wall_watts < 0.3
    assert MAX_WALL_W - OPERATING_W > PD_WATTS


# --- shape of the trace -----------------------------------------------------


def test_the_four_way_split_is_the_unique_longest_stage():
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    longest = max(trace, key=lambda s: s.cycle_cost)
    assert costs.count(max(costs)) == 1
    assert longest.phase == "four" and longest.layout == "2x2"
    # Re-detection is what costs: every layout change dwells longer than any
    # keyboard switch.
    changes = [
        cur.cycle_cost for prev, cur in zip(trace, trace[1:]) if cur.layout != prev.layout
    ]
    switches = [s.cycle_cost for s in trace if s.phase in {"kvm", "roam"}]
    assert min(changes) > max(switches)


def test_a_connected_computer_lights_its_cables_and_sockets_and_nothing_else_does():
    for s in simulate():
        lit = set(s.active_regions)
        for sid, _label, _input, video, usb, vin, uup, _laptop in SOURCES:
            mine = {sid, video, vin} | ({usb, uup} if usb else set())
            x = next(x for x in s.sources if x.id == sid)
            if x.connected:
                assert mine <= lit, (s.step, sid)
            else:
                assert not mine & lit, (s.step, sid)
        assert "psu" in lit


def test_connected_is_not_shown():
    second = next(s for s in simulate() if s.phase == "second")
    b = next(x for x in second.sources if x.id == "pc-b")
    assert b.connected and not b.shown and b.pixels == 0 and b.cables == 2
    assert second.pixels_assigned == PANEL_PIXELS  # all still laptop A's


def test_sources_arrive_in_order_and_never_leave():
    prev = 0
    for s in simulate():
        ids = [x.id for x in s.sources]
        assert ids == SOURCE_IDS
        connected = [x.connected for x in s.sources]
        assert connected == sorted(connected, reverse=True), s.step
        assert s.sources_connected >= prev
        prev = s.sources_connected
