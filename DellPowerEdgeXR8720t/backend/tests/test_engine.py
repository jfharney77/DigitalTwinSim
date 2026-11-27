"""Full-trace invariants for the XR8720t cell-site engine (style of the GPU,
R760 and R770 twins): assert over the whole simulate() trace, no HTTP
layer."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    ACCELERATOR_ROLE,
    FITTED_CARDS,
    PORTS_PER_REGION,
    PREVIOUS_SLED,
    PSU_WATTS,
    SITE,
    SLED,
    SLED_HCC,
    STANDBY_MAX_WATTS,
    accelerator_cards,
    cores_needed,
    fronthaul_ports_needed,
    ports_needed,
    servers_needed,
    simulate,
    site_arithmetic,
    unsynced_sectors,
)
from app.models import PORT_KINDS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["off", "power", "boot", "timing", "fronthaul", "layer1", "onair"]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

KIND = {r.id: r.kind for r in ANATOMY.regions}


def _first(trace, phase):
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- one sled is the whole site -------------------------------------------


def test_servers_per_site_is_computed_and_is_one():
    """The hero counter is the site's demand divided into the sled's
    capacity, on every step, and for this site it comes to one."""
    expected = servers_needed(SITE, SLED)
    assert expected == 1
    for s in simulate():
        assert s.servers_per_site == expected, s.step


def test_the_site_fits_one_sled_on_both_axes():
    """Ports and cores each fit, and the port demand sits inside the 16 to
    24 that Dell's blog says demanding sites need."""
    assert ports_needed(SITE) <= SLED["ports"]
    assert cores_needed(SITE) <= SLED["cores"]
    assert 16 <= ports_needed(SITE) <= 24
    assert ports_needed(SITE) == fronthaul_ports_needed(SITE) + SITE["transport_ports"]


def test_the_sled_capacity_is_the_drawn_ports():
    """24 is not typed in: it is the cages on the drawn port regions, and
    every port-bearing region on the map is counted."""
    port_regions = {r.id for r in ANATOMY.regions if r.kind in PORT_KINDS}
    assert set(PORTS_PER_REGION) == port_regions
    assert SLED["ports"] == sum(PORTS_PER_REGION.values()) == 24
    assert SLED["cores"] == 72


def test_the_counter_would_catch_a_site_that_does_not_fit():
    """Not a constant. Half the ports (Dell: this sled has double its
    predecessor's) needs two servers; so does the 40-core processor; so
    does a fourth sector on the full sled."""
    assert PREVIOUS_SLED["ports"] * 2 == SLED["ports"]
    assert SLED["cores"] > 2 * PREVIOUS_SLED["cores"]  # "more than double"
    assert servers_needed(SITE, PREVIOUS_SLED) == 2
    assert servers_needed(SITE, {"ports": 12, "cores": 72}) == 2  # ports alone
    assert servers_needed(SITE, SLED_HCC) == 2  # cores alone
    assert servers_needed({**SITE, "sectors": 4}, SLED) == 2
    assert servers_needed({**SITE, "sectors": 1}, PREVIOUS_SLED) == 1


def test_the_served_arithmetic_matches_the_engine():
    a = site_arithmetic()
    assert a.ports_needed == ports_needed(SITE) == 20
    assert a.cores_needed == cores_needed(SITE) == 54
    assert (a.sled_ports, a.sled_cores) == (SLED["ports"], SLED["cores"])
    assert a.servers_per_site == 1
    assert a.previous_servers_per_site == 2
    assert a.hcc_servers_per_site == 2
    assert "illustrative" in a.note


# --- no accelerator card ----------------------------------------------------


def test_accelerator_cards_is_counted_from_the_fitted_cards_and_is_zero():
    for s in simulate():
        assert s.accelerator_cards == accelerator_cards(FITTED_CARDS) == 0, s.step


def test_the_card_counter_would_catch_a_card():
    assert accelerator_cards({**FITTED_CARDS, "slot-3": ACCELERATOR_ROLE}) == 1
    assert accelerator_cards({}) == 0


def test_the_fitted_cards_are_the_cards_on_the_map():
    """Every fitted card is a drawn region, every drawn card is listed, and
    all of them are network cards."""
    assert set(FITTED_CARDS) == {r.id for r in ANATOMY.regions if r.kind == "nic"}
    assert set(FITTED_CARDS.values()) == {"ethernet"}


def test_layer_one_runs_on_the_accelerator_inside_the_processor():
    """When layer 1 starts, the accelerator region lights, with the cores;
    it is never lit before, and layer 1 never runs without it."""
    trace = simulate()
    accel = {r.id for r in ANATOMY.regions if r.kind == "accelerator"}
    assert accel == {"vran-boost"}
    for s in trace:
        lit = accel <= set(s.active_regions)
        assert lit == s.phy_running, s.step
        if s.phy_running:
            assert "cores" in s.active_regions, s.step
    first = next(i for i, s in enumerate(trace) if s.phy_running)
    assert trace[first].phase == "layer1"


# --- no carrier before the clock is locked ---------------------------------


def test_unsynced_sectors_is_zero_on_every_step():
    """Computed, not typed in: sectors on air while the clock is unlocked."""
    for s in simulate():
        assert s.unsynced_sectors == unsynced_sectors(
            s.sectors_on_air, s.timing_locked
        ), s.step
        assert s.unsynced_sectors == 0, s.step


def test_the_counter_would_catch_an_early_carrier():
    assert unsynced_sectors(3, False) == 3
    assert unsynced_sectors(3, True) == 0
    assert unsynced_sectors(0, False) == 0


def test_timing_locks_strictly_before_the_first_sector():
    trace = simulate()
    locked_at = next(i for i, s in enumerate(trace) if s.timing_locked)
    first_sector = next(i for i, s in enumerate(trace) if s.sectors_on_air > 0)
    assert trace[locked_at].phase == "timing"
    assert locked_at < first_sector
    assert trace[first_sector].phase == "onair"
    # Lock, once reached, is not lost mid-sequence.
    flags = [s.timing_locked for s in trace]
    assert flags == sorted(flags)


def test_frequency_locks_before_phase():
    """SyncE first, then PTP: frequency is locked on a step where phase is
    not, and phase is never locked without frequency."""
    trace = simulate()
    assert any(s.frequency_locked and not s.timing_locked for s in trace)
    for s in trace:
        if s.timing_locked:
            assert s.frequency_locked, s.step
    assert [s.frequency_locked for s in trace] == sorted(
        s.frequency_locked for s in trace
    )


def test_nothing_downstream_of_the_clock_starts_before_lock():
    """Fronthaul links, layer 1 and sectors all wait for the lock; the two
    fronthaul cards are dark until then."""
    for s in simulate():
        if not s.timing_locked:
            assert s.fronthaul_links_up == 0, s.step
            assert not s.phy_running, s.step
            assert s.sectors_on_air == 0, s.step
            assert not {r for r in s.active_regions if KIND[r] == "nic"}, s.step


def test_the_lock_uses_the_timing_hardware_and_a_transport_port():
    trace = simulate()
    for s in trace:
        if s.phase == "timing":
            assert {"timing", "ports-embedded"} <= set(s.active_regions), s.step


def test_timing_lock_is_the_longest_stage():
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1
    assert longest[0].phase == "timing"
    assert longest[0].label == "Phase and time lock over PTP"
    assert longest[0].timing_locked
    # It is also the longest in illustrative seconds.
    spans = {b.step: b.elapsed_seconds - a.elapsed_seconds for a, b in zip(trace, trace[1:])}
    assert max(spans, key=lambda k: spans[k]) == longest[0].step


# --- the bring-up order ------------------------------------------------------


def test_the_order_is_boot_then_lock_then_links_then_layer_one_then_air():
    trace = simulate()
    cores_up = next(i for i, s in enumerate(trace) if s.cores_online > 0)
    locked = next(i for i, s in enumerate(trace) if s.timing_locked)
    links = next(i for i, s in enumerate(trace) if s.fronthaul_links_up > 0)
    phy = next(i for i, s in enumerate(trace) if s.phy_running)
    air = next(i for i, s in enumerate(trace) if s.sectors_on_air > 0)
    assert cores_up < locked < links < phy < air


def test_fronthaul_links_match_the_site_and_fit_the_lit_ports():
    trace = simulate()
    want = fronthaul_ports_needed(SITE)
    for s in trace:
        assert s.fronthaul_links_up in (0, want), s.step
        if s.fronthaul_links_up:
            lit_ports = sum(
                PORTS_PER_REGION[r] for r in s.active_regions if r in PORTS_PER_REGION
            )
            assert s.fronthaul_links_up + SITE["transport_ports"] <= lit_ports, s.step
            assert {r.id for r in ANATOMY.regions if r.kind in PORT_KINDS} <= set(
                s.active_regions
            ), s.step


def test_sectors_come_up_together_and_match_the_site():
    for s in simulate():
        assert s.sectors_on_air in (0, SITE["sectors"]), s.step
        if s.sectors_on_air:
            assert s.phy_running and s.fronthaul_links_up > 0 and s.timing_locked


def test_cores_come_up_at_boot_as_the_whole_processor():
    trace = simulate()
    boot = _first(trace, "boot")
    for i, s in enumerate(trace):
        assert s.cores_online == (0 if i < boot else SLED["cores"]), s.step
        assert ("cores" in s.active_regions) == (s.cores_online > 0), s.step


def test_management_wakes_first_and_stays_up():
    """From DC onward the management controller and the DC feed are lit on
    every step; on standby nothing else is, and the draw is small."""
    trace = simulate()
    assert trace[0].power_watts == 0 and trace[0].active_regions == []
    standby = trace[_first(trace, "power")]
    assert set(standby.active_regions) == {"power-in", "mgmt"}
    assert 0 < standby.power_watts <= STANDBY_MAX_WATTS
    assert standby.fan_percent == 0 and standby.cores_online == 0
    for s in trace[1:]:
        assert {"power-in", "mgmt"} <= set(s.active_regions), s.step


def test_fans_run_whenever_the_processor_does():
    fans = {r.id for r in ANATOMY.regions if r.kind == "cooling"}
    for s in simulate():
        if s.cores_online > 0:
            assert s.fan_percent > 0, s.step
            assert fans <= set(s.active_regions), s.step
        else:
            assert s.fan_percent == 0, s.step
            assert not fans & set(s.active_regions), s.step


def test_twinned_regions_light_together():
    """Two memory banks, two network cards, four fans: where one is lit, so
    are the others."""
    groups = [
        [r.id for r in ANATOMY.regions if r.kind == kind]
        for kind in ("memory", "nic", "cooling")
    ]
    for s in simulate():
        active = set(s.active_regions)
        for group in groups:
            lit = active & set(group)
            assert not lit or lit == set(group), (s.step, sorted(lit))


def test_the_final_step_lights_the_whole_sled():
    last = simulate()[-1]
    assert last.phase == "onair"
    assert set(last.active_regions) == {r.id for r in ANATOMY.regions}
    assert last.timing_locked and last.phy_running
    assert last.sectors_on_air == SITE["sectors"]


def test_power_never_falls_and_fits_one_shared_supply():
    """Illustrative watts rise through the bring-up and stay inside one of
    the chassis's two 1,400 W supplies, with room for a second sled."""
    watts = [s.power_watts for s in simulate()]
    assert watts == sorted(watts)
    assert 2 * max(watts) <= PSU_WATTS
