"""Full-trace invariants for the SD25TB5 plug-in engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims.

A note on the two ledgers. The trace is authored data, so "adapter equals the
sum of its parts" would be a tautology if it were the only check. What can
actually fail here are the constraints the sums must sit inside: the adapter's
rating, the contract, the published port budgets, the link's capacity in each
direction, and the standard's ladder. The identities are recomputed from the
parts anyway, so a hand-edited total cannot drift.
"""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    ADAPTER_RATING_W,
    DELL_HOST_W,
    DISPLAY_4K120_GBPS,
    DISPLAY_OUTPUTS,
    DOWNSTREAM_BUDGET_W,
    DOWNSTREAM_PORT_BUDGETS_W,
    EPR_VOLTS,
    FAN_ON_W,
    HOST_DEMAND_W,
    LINK_BOOST,
    LINK_SYMMETRIC,
    PD_MAX_AMPS,
    SPR_VOLTS,
    STANDARD_CEILING_W,
    contract_for,
    dock_overhead_watts,
    host_contracts,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "idle", "attach", "vsafe", "contract", "link", "tunnels", "displays",
    "network", "steady",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
DISPLAYS = {r.id for r in ANATOMY.regions if r.kind == "display"}


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


# --- the one idea ---------------------------------------------------------


def test_there_is_exactly_one_cable_to_the_host():
    """The hero counter: 0 before the attach, 1 from the attach on, and never
    anything else, whatever is added downstream."""
    trace = simulate()
    cables = [s.cables_to_host for s in trace]
    assert cables[0] == 0 and trace[0].phase == "idle"
    first = next(s for s in trace if s.cables_to_host == 1)
    assert first.phase == "attach"
    assert all(c == 1 for c in cables[first.step:])
    assert max(cables) == 1


def test_adding_displays_drives_and_network_adds_no_cable():
    trace = simulate()
    busiest = max(trace, key=lambda s: s.tunnelled_gbps)
    assert busiest.displays_lit == 3 and busiest.pcie_gbps > 0 and busiest.ethernet_mbps > 0
    assert busiest.cables_to_host == 1


def test_no_power_and_no_data_without_the_cable():
    for s in simulate():
        if s.cables_to_host == 0:
            assert s.host_watts == 0 and s.contract_watts == 0, s.step
            assert s.link_down_gbps == 0 and s.tunnelled_gbps == 0, s.step
            assert not {"host", "host-cable", "pd-controller"} & set(s.active_regions)
        else:
            assert {"host", "host-cable", "pd-controller"} <= set(s.active_regions), s.step


# --- the handshake decides the wattage -------------------------------------


def test_the_socket_is_cold_until_attach_and_starts_at_five_volts():
    """Attach is detected before any voltage is offered, and the first voltage
    is 5 V at no more than 3 A: the USB-C default, whatever the dock can do."""
    trace = simulate()
    attach = next(s for s in trace if s.phase == "attach")
    assert attach.pd_mode == "none" and attach.contract_watts == 0 and attach.host_watts == 0
    vsafe = next(s for s in trace if s.phase == "vsafe")
    assert vsafe.pd_mode == "default-5v"
    assert (vsafe.contract_volts, vsafe.contract_amps) == (5.0, 3.0)
    assert vsafe.contract_watts == 15.0


def test_the_contract_climbs_the_ladder_one_rung_at_a_time():
    """5 V default, then SPR, then EPR, then Dell's rung: in that order, never
    skipping the standard rungs and never stepping back down."""
    order = ["none", "default-5v", "spr", "epr", "dell-extended"]
    modes = [s.pd_mode for s in simulate()]
    seen = [m for i, m in enumerate(modes) if i == 0 or m != modes[i - 1]]
    assert seen == order
    watts = [s.contract_watts for s in simulate()]
    assert all(b >= a for a, b in zip(watts, watts[1:]))
    assert sorted(set(watts)) == [0.0, 15.0, 100.0, 240.0, 300.0]


def test_every_standard_contract_is_volts_times_amps_within_the_cable_limit():
    for s in simulate():
        if s.pd_mode in ("default-5v", "spr", "epr"):
            assert s.contract_amps <= PD_MAX_AMPS, s.step
            assert s.contract_watts == pytest.approx(s.contract_volts * s.contract_amps), s.step
        if s.pd_mode == "spr":
            assert s.contract_volts <= SPR_VOLTS
        if s.pd_mode == "epr":
            assert s.contract_volts in EPR_VOLTS


def test_the_standard_ceiling_is_240_watts():
    assert STANDARD_CEILING_W == 48.0 * 5.0 == 240.0
    assert max(s.contract_watts for s in simulate() if s.pd_mode == "epr") == 240.0


def test_dells_step_is_beyond_the_standard_and_its_volts_and_amps_are_not_invented():
    """300 W cannot be a standard EPR offer (it would need 6.25 A at 48 V), and
    Dell does not publish how it is done: the twin carries None, not a guess."""
    assert DELL_HOST_W > STANDARD_CEILING_W
    assert DELL_HOST_W / EPR_VOLTS[-1] > PD_MAX_AMPS
    dell = [s for s in simulate() if s.pd_mode == "dell-extended"]
    assert dell and all(s.contract_watts == DELL_HOST_W for s in dell)
    assert all(s.contract_volts is None and s.contract_amps is None for s in dell)


def test_the_host_never_draws_more_than_its_contract():
    for s in simulate():
        assert s.host_watts <= s.contract_watts, s.step


def test_the_contract_is_a_ceiling_not_a_draw():
    """In the last step the laptop's draw falls to a third while the contract
    stays where the handshake left it."""
    trace = simulate()
    peak, last = trace[-2], trace[-1]
    assert last.contract_watts == peak.contract_watts == DELL_HOST_W
    assert last.host_watts < peak.host_watts / 2
    assert last.adapter_watts < peak.adapter_watts


def test_the_power_is_settled_before_the_first_frame():
    trace = simulate()
    final_contract = next(s.step for s in trace if s.contract_watts == DELL_HOST_W)
    first_display = next(s.step for s in trace if s.displays_lit > 0)
    assert final_contract < first_display
    after = [s for s in trace if s.step >= final_contract]
    assert len({s.contract_watts for s in after}) == 1


# --- the honest contrast ----------------------------------------------------


def test_a_non_dell_laptop_gets_a_lower_contract_from_the_same_dock():
    rows = {r.host: r for r in host_contracts()}
    assert rows["dell-300"].contract_watts == 300.0
    assert rows["epr-48v"].contract_watts == 240.0
    assert rows["epr-36v"].contract_watts == 180.0
    assert rows["epr-28v"].contract_watts == 140.0
    assert rows["spr-20v"].contract_watts == 100.0
    assert rows["dell-300"].contract_watts > max(
        r.contract_watts for h, r in rows.items() if h != "dell-300"
    )
    watts = [r.contract_watts for r in host_contracts()]
    assert watts == sorted(watts, reverse=True)


def test_only_the_dell_row_has_unpublished_volts_and_amps():
    for r in host_contracts():
        if r.host == "dell-300":
            assert r.contract_volts is None and r.contract_amps is None
        else:
            assert r.contract_amps == PD_MAX_AMPS
            assert r.contract_watts == pytest.approx(r.contract_volts * r.contract_amps)
            assert r.contract_watts <= STANDARD_CEILING_W
        mode, volts, amps, watts = contract_for(r.host)
        assert (r.pd_mode, r.contract_volts, r.contract_amps, r.contract_watts) == (
            mode, volts, amps, watts,
        )


def test_the_contrast_ledger_closes_for_every_kind_of_laptop():
    """Same demand on every row: what the contract lets through plus the
    shortfall is the demand, and each row's adapter figure closes the same
    way the trace's does and stays inside the adapter."""
    for r in host_contracts():
        assert r.demand_watts == HOST_DEMAND_W
        assert r.delivered_watts == min(r.demand_watts, r.contract_watts)
        assert r.delivered_watts + r.shortfall_watts == pytest.approx(r.demand_watts)
        assert r.adapter_watts == pytest.approx(
            r.delivered_watts + 16.5 + dock_overhead_watts(r.delivered_watts)
        )
        assert r.adapter_watts <= ADAPTER_RATING_W
    rows = {r.host: r for r in host_contracts()}
    assert rows["dell-300"].shortfall_watts == 0
    assert rows["epr-48v"].shortfall_watts == 40.0


def test_the_contrast_dell_row_is_the_traces_peak_step():
    peak = max(simulate(), key=lambda s: s.adapter_watts)
    dell = next(r for r in host_contracts() if r.host == "dell-300")
    assert dell.adapter_watts == peak.adapter_watts
    assert dell.delivered_watts == peak.host_watts


def test_unknown_host_class_is_rejected():
    with pytest.raises(ValueError):
        contract_for("mystery")


# --- the power ledger -------------------------------------------------------


def test_the_power_ledger_closes_on_every_step():
    """Adapter in = laptop + downstream ports + the dock's own draw."""
    for s in simulate():
        assert s.adapter_watts == pytest.approx(
            s.host_watts + s.downstream_watts + s.dock_watts, abs=1e-9
        ), s.step
        assert s.host_watts >= 0 and s.downstream_watts >= 0 and s.dock_watts > 0


def test_the_adapter_is_never_asked_for_more_than_its_rating():
    for s in simulate():
        assert 0 < s.adapter_watts <= ADAPTER_RATING_W, s.step


def test_downstream_ports_stay_inside_their_published_budgets():
    assert DOWNSTREAM_BUDGET_W == pytest.approx(70.5)
    assert len(DOWNSTREAM_PORT_BUDGETS_W) == 8
    for s in simulate():
        assert s.downstream_watts <= DOWNSTREAM_BUDGET_W, s.step


def test_the_nameplates_do_not_all_fit_at_once():
    """300 W to the laptop plus every port at its published maximum is more
    than the adapter supplies, before the dock's own draw. The catalog says
    so; this pins the arithmetic behind the sentence."""
    assert DELL_HOST_W + DOWNSTREAM_BUDGET_W > ADAPTER_RATING_W
    assert DELL_HOST_W + DOWNSTREAM_BUDGET_W == pytest.approx(370.5)


def test_dock_heat_is_only_what_is_not_delivered():
    """Most of the adapter's output leaves the dock again. At the peak, the
    dock keeps under a tenth of it."""
    for s in simulate():
        delivered = s.host_watts + s.downstream_watts
        assert s.adapter_watts - delivered == pytest.approx(s.dock_watts), s.step
    peak = max(simulate(), key=lambda s: s.adapter_watts)
    assert peak.dock_watts < 0.1 * peak.adapter_watts


def test_steady_dock_draw_follows_the_stated_overhead_model():
    for s in simulate():
        if s.phase == "steady":
            assert s.dock_watts == dock_overhead_watts(s.host_watts), s.step


def test_the_fan_runs_exactly_when_the_dock_is_dissipating_enough():
    for s in simulate():
        assert ("fan" in s.active_regions) == (s.dock_watts >= FAN_ON_W), s.step
    assert any("fan" in s.active_regions for s in simulate())
    assert "fan" not in simulate()[-1].active_regions


# --- the bandwidth ledger ---------------------------------------------------


def test_tunnelled_traffic_fits_the_link_in_both_directions():
    for s in simulate():
        assert s.tunnelled_gbps == pytest.approx(
            s.display_gbps + s.usb_gbps + s.pcie_gbps + s.ethernet_gbps
        ), s.step
        assert s.tunnelled_gbps <= s.link_down_gbps, s.step
        assert s.upstream_gbps <= s.link_up_gbps, s.step


def test_no_tunnel_before_the_link_trains():
    trace = simulate()
    link_up = next(s.step for s in trace if s.link_down_gbps > 0)
    assert trace[link_up].phase == "link" and trace[link_up].tunnelled_gbps == 0
    for s in trace[:link_up]:
        assert s.tunnelled_gbps == 0 and s.displays_lit == 0 and s.ethernet_mbps == 0


def test_the_link_is_one_of_the_two_thunderbolt_5_modes_and_capacity_is_conserved():
    """Four lanes of 40 Gb/s: 80/80 or 120/40. Bandwidth Boost moves a lane,
    it does not add one."""
    assert sum(LINK_SYMMETRIC) == sum(LINK_BOOST) == 160.0
    for s in simulate():
        mode = (s.link_down_gbps, s.link_up_gbps)
        assert mode in ((0.0, 0.0), LINK_SYMMETRIC, LINK_BOOST), s.step
        assert s.bandwidth_boost == (mode == LINK_BOOST), s.step


def test_bandwidth_boost_is_on_exactly_when_the_traffic_needs_it():
    """The link turns a lane around when, and only when, what must go down
    would not fit in the symmetric 80 Gb/s."""
    trace = simulate()
    for s in trace:
        assert s.bandwidth_boost == (s.tunnelled_gbps > LINK_SYMMETRIC[0]), s.step
    first = next(s for s in trace if s.bandwidth_boost)
    assert first.displays_lit == 3 and trace[first.step - 1].displays_lit == 2


def test_displays_are_most_of_the_bandwidth():
    for s in simulate():
        assert s.display_gbps == s.displays_lit * DISPLAY_4K120_GBPS, s.step
        if s.displays_lit:
            assert s.display_gbps > 0.8 * s.tunnelled_gbps, s.step


def test_the_bandwidth_ledger_does_not_depend_on_the_wattage():
    trace = simulate()
    peak, last = trace[-2], trace[-1]
    assert last.host_watts != peak.host_watts
    assert (last.tunnelled_gbps, last.link_down_gbps) == (peak.tunnelled_gbps, peak.link_down_gbps)


# --- regions follow the numbers --------------------------------------------


def test_lit_regions_follow_the_counters():
    for s in simulate():
        lit = set(s.active_regions)
        assert {"adapter", "power-stage"} <= lit, s.step
        assert ("tb-router" in lit) == (s.link_down_gbps > 0), s.step
        assert len(DISPLAYS & lit) == s.displays_lit, s.step
        assert ("ethernet" in lit) == (s.ethernet_mbps > 0), s.step
        assert ("usb-hub" in lit) == (s.usb_gbps > 0), s.step
        assert ("tb-down" in lit) == (s.pcie_gbps > 0), s.step
    assert set(DISPLAY_OUTPUTS) == DISPLAYS


def test_the_dock_is_manageable_with_no_host_attached():
    first = simulate()[0]
    assert first.cables_to_host == 0 and "mgmt" in first.active_regions


def test_ethernet_comes_up_at_two_and_a_half_gigabits():
    speeds = {s.ethernet_mbps for s in simulate()}
    assert speeds == {0, 2500}
    for s in simulate():
        assert s.ethernet_gbps <= s.ethernet_mbps / 1000


# --- the longest stage ------------------------------------------------------


def test_lighting_the_displays_is_the_unique_longest_stage():
    """What you wait for at a desk is the monitors, not the power handshake:
    display link training holds the unique longest dwell, and every contract
    step costs strictly less."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1 and longest[0].phase == "displays"
    assert longest[0].displays_lit > 0
    assert all(s.cycle_cost < max_cost for s in trace if s.phase == "contract")
