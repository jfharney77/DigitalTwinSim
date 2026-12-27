"""Full-trace invariants for the co-packaged-optics engine, plus the
arithmetic the one idea rests on, pinned directly (house style: assert over
the whole simulate() trace, no HTTP layer)."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    ARITHMETIC,
    ASIC_PACKAGES,
    CF_SWITCH_WATTS,
    CPO_PATH,
    ELS_MODULES,
    ENGINES_PER_OSA,
    FAILED_ELS,
    FAILED_OSA,
    GHOST_CAGES,
    GHOST_TRACE,
    GHOSTS,
    LANES_PER_ENGINE,
    LASER_INPUTS_PER_ENGINE,
    LASERS_PER_ELS,
    OSAS,
    OSAS_PER_PACKAGE,
    PLUGGABLE_PATH,
    PORTS,
    REAL_REGIONS,
    SWITCH_WATTS,
    cf_lasers,
    electrical_loss_db,
    fibres_per_package,
    interfaces,
    lanes,
    lanes_per_laser,
    lasers,
    loss_ratio,
    optical_engines,
    optical_sub_assemblies,
    optics_watts,
    ports_lost,
    ports_of,
    ports_per_els,
    ports_per_osa,
    repairable_at_faceplate,
    simulate,
    transceivers_in,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "dark", "power", "light", "serdes", "modulate", "faceplate", "link",
    "ledger", "laserswap", "enginefault", "steady", "resiliency",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the arithmetic ----------------------------------------------------------


def test_the_published_counts_balance_exactly():
    """NVIDIA's numbers, cross-checked against each other with no tolerance:
    engines, lanes, lasers and fibres all close."""
    assert optical_sub_assemblies() == ASIC_PACKAGES * OSAS_PER_PACKAGE == 24
    assert optical_engines() == 24 * ENGINES_PER_OSA == 72
    # Lanes three ways: by port, by engine, by laser source.
    assert lanes(PORTS) == 144 * 4 == 576
    assert optical_engines() * LANES_PER_ENGINE == 576
    assert ELS_MODULES * 32 == 576  # NVIDIA: one ELS powers 32 of 576 lanes
    # Lasers two ways: by source module, by engine input.
    assert lasers() == ELS_MODULES * LASERS_PER_ELS == 144
    assert optical_engines() * LASER_INPUTS_PER_ENGINE == lasers()
    assert lanes_per_laser() == 4
    # Fibres per package: 288 data + 36 laser = 324 (APNIC's count).
    assert fibres_per_package() == 324
    assert fibres_per_package() == 18 * 16 + 18 * 2
    # Capacity: 72 engines at 1.6 Tb/s is 115.2 Tb/s, the switch's rating.
    assert optical_engines() * LANES_PER_ENGINE * 200 == 115_200


def test_the_transceiver_count_comes_from_the_path():
    """The hero counter, both halves: the real path has no cage in it, so it
    needs no modules; the pluggable path has one, so it needs a twin-port
    module for every two ports."""
    assert "cage" not in CPO_PATH and "cage" in PLUGGABLE_PATH
    assert transceivers_in(CPO_PATH, PORTS) == 0
    assert transceivers_in(PLUGGABLE_PATH, PORTS) == PORTS // 2 == 72
    assert transceivers_in(PLUGGABLE_PATH, 1) == 1  # a lone port still needs one
    assert transceivers_in(CPO_PATH, 10_000) == 0
    assert ARITHMETIC.cf_modules == 72


def test_the_laser_ratio_reproduces_nvidias_four_times():
    assert cf_lasers(PORTS) == 576
    assert cf_lasers(PORTS) / lasers() == 4


def test_the_loss_difference_is_nvidias_sixty_three():
    """22 dB - 4 dB = 18 dB = 10**1.8, which rounds to the 63x NVIDIA claims."""
    cpo, plug = electrical_loss_db(CPO_PATH), electrical_loss_db(PLUGGABLE_PATH)
    assert (cpo, plug) == (4, 22)
    assert loss_ratio(plug - cpo) == pytest.approx(63.1, abs=0.05)
    assert ARITHMETIC.loss_ratio == 63


def test_the_power_ledger_closes():
    """Integers, no tolerance: the optics ledger, and what it leaves
    unexplained of Lambda's whole-switch difference."""
    assert interfaces(PORTS) == 72
    w, cf_w = optics_watts(CPO_PATH, PORTS), optics_watts(PLUGGABLE_PATH, PORTS)
    assert (w, cf_w) == (72 * 9, 72 * 30) == (648, 2_160)
    assert ARITHMETIC.optics_watts_saved == cf_w - w == 1_512
    assert ARITHMETIC.switch_watts_saved == CF_SWITCH_WATTS - SWITCH_WATTS == 3_050
    assert (
        ARITHMETIC.optics_watts_saved + ARITHMETIC.switch_watts_not_itemised
        == ARITHMETIC.switch_watts_saved
    )
    assert ARITHMETIC.switch_watts_not_itemised == 1_538
    # The twin's ratio is not NVIDIA's 3.5x, and the copy says so.
    assert cf_w / w == pytest.approx(10 / 3)


def test_blast_radius_is_arithmetic_on_the_counts():
    """What sharing costs: a laser source reaches 8 ports and a
    sub-assembly 6, where any pluggable fault is one module, 2 ports."""
    assert ports_per_els() == 8 and ports_per_els() * ELS_MODULES == PORTS
    assert ports_per_osa() == 6 and ports_per_osa() * optical_sub_assemblies() == PORTS
    for unit in ("els", "osa"):
        assert ports_lost(PLUGGABLE_PATH, unit) == 2
        assert repairable_at_faceplate(PLUGGABLE_PATH, unit)
        assert ports_lost(CPO_PATH, unit) > ports_lost(PLUGGABLE_PATH, unit)
    assert repairable_at_faceplate(CPO_PATH, "els")
    assert not repairable_at_faceplate(CPO_PATH, "osa")


# --- the trace ---------------------------------------------------------------


def test_no_step_has_a_pluggable_transceiver():
    """The hero counter exists to be 0 — on every step, while the
    counterfactual holds 72 on every step. Neither is typed in."""
    for s in simulate():
        assert s.pluggable_transceivers == transceivers_in(CPO_PATH, PORTS) == 0
        assert s.cf_pluggable_transceivers == transceivers_in(PLUGGABLE_PATH, PORTS) == 72


def test_every_counter_is_the_arithmetic():
    lit_from = PHASE_ORDER.index("light")
    driven_from = PHASE_ORDER.index("serdes")
    for s in simulate():
        i = PHASE_ORDER.index(s.phase)
        lit, driven = i >= lit_from, i >= driven_from
        assert s.lasers_lit == (lasers() if lit else 0), s.step
        assert s.cf_lasers_lit == (cf_lasers(PORTS) if lit else 0), s.step
        assert s.optics_watts == (optics_watts(CPO_PATH, PORTS) if lit else 0)
        assert s.cf_optics_watts == (optics_watts(PLUGGABLE_PATH, PORTS) if lit else 0)
        assert s.electrical_loss_db == (4 if driven else 0), s.step
        assert s.cf_electrical_loss_db == (22 if driven else 0), s.step
        # Ours never uses more of anything than the counterfactual.
        assert s.lasers_lit <= s.cf_lasers_lit
        assert s.optics_watts <= s.cf_optics_watts
        assert s.electrical_loss_db <= s.cf_electrical_loss_db


def test_light_comes_before_any_bit():
    """A modulator has nothing to modulate until the lasers are on: lasers
    light strictly before the electrical hop, and no port is up before the
    far end answers."""
    trace = simulate()
    first_lit = next(i for i, s in enumerate(trace) if s.lasers_lit)
    first_driven = next(i for i, s in enumerate(trace) if s.electrical_loss_db)
    first_up = next(i for i, s in enumerate(trace) if s.ports_up)
    assert first_lit < first_driven < first_up
    assert trace[first_up].phase == "link"


def test_ports_up_and_down_always_sum_to_the_port_count_once_linked():
    for s in simulate():
        if PHASE_ORDER.index(s.phase) >= PHASE_ORDER.index("link"):
            assert s.ports_up + s.ports_down == PORTS, s.step
        else:
            assert s.ports_up == 0 and s.ports_down == 0, s.step
    assert simulate()[-1].ports_up == PORTS


def test_the_two_failures_are_the_cost_and_both_halves_are_shown():
    """The laser fault reaches further than a pluggable's and is a faceplate
    repair; the sub-assembly fault reaches further and is not. Exactly one
    step in the trace has no faceplate repair."""
    by_phase = {s.phase: s for s in simulate()}
    laser, engine = by_phase["laserswap"], by_phase["enginefault"]
    assert (laser.ports_down, laser.cf_ports_down) == (ports_per_els(), 2) == (8, 2)
    assert laser.repair_at_faceplate
    assert (engine.ports_down, engine.cf_ports_down) == (ports_per_osa(), 2) == (6, 2)
    assert not engine.repair_at_faceplate
    off_faceplate = [s for s in simulate() if not s.repair_at_faceplate]
    assert [s.phase for s in off_faceplate] == ["enginefault"]
    for s in simulate():
        if s.phase not in {"laserswap", "enginefault"}:
            assert s.ports_down == 0 and s.cf_ports_down == 0, s.step


# --- the drawing fields (DCI-126) ----------------------------------------------


def test_every_unit_owns_its_own_block_of_ports():
    """Laser module k lights ports 8k to 8k + 7 and sub-assembly j carries
    6j to 6j + 5 (the twin's reading); either way the blocks tile the 144
    ports exactly once."""
    assert ports_of("els", 0) == list(range(8))
    assert ports_of("els", 6) == list(range(48, 56))
    assert ports_of("osa", 1) == list(range(6, 12))
    for unit, count, size in (
        ("els", ELS_MODULES, ports_per_els()),
        ("osa", optical_sub_assemblies(), ports_per_osa()),
    ):
        blocks = [ports_of(unit, i) for i in range(count)]
        assert all(len(b) == size for b in blocks)
        assert sorted(p for b in blocks for p in b) == list(range(PORTS))
        for bad in (-1, count):
            with pytest.raises(ValueError):
                ports_of(unit, bad)


def test_dark_and_crossed_ports_are_exactly_the_ports_down():
    for s in simulate():
        assert len(s.dark_ports) + len(s.crossed_ports) == s.ports_down, s.step
        assert not set(s.dark_ports) & set(s.crossed_ports), s.step
        marked = s.dark_ports + s.crossed_ports
        assert len(set(marked)) == len(marked), s.step
        assert all(0 <= p < PORTS for p in marked), s.step


def test_ports_are_crossed_only_where_no_faceplate_repair_brings_them_back():
    trace = simulate()
    assert [s.phase for s in trace if s.crossed_ports] == ["enginefault"]
    assert [s.phase for s in trace if s.dark_ports] == ["laserswap"]
    for s in trace:
        assert bool(s.crossed_ports) == (not s.repair_at_faceplate), s.step
        assert (s.failed_osa is not None) == bool(s.crossed_ports), s.step


def test_the_marks_name_the_unit_the_step_fails():
    by_phase = {s.phase: s for s in simulate()}
    laser, engine = by_phase["laserswap"], by_phase["enginefault"]
    assert laser.dark_ports == ports_of("els", FAILED_ELS - 1)
    assert len(laser.dark_ports) == 8 and laser.failed_osa is None
    # The hatched sub-assembly is the one the step leaves lit alone.
    assert engine.failed_osa == FAILED_OSA
    assert engine.failed_osa in engine.active_regions
    assert engine.failed_osa in {r.id for r in ANATOMY.regions}
    assert engine.crossed_ports == ports_of("osa", OSAS.index(FAILED_OSA))
    assert len(engine.crossed_ports) == 6


def test_the_sub_assembly_fault_is_the_longest_stage():
    """The honest cost of deleting the transceiver holds the unique maximum
    dwell, and costs strictly more than the laser swap."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1 and longest[0].phase == "enginefault"
    laser = next(s for s in trace if s.phase == "laserswap")
    assert laser.cycle_cost < max_cost


def test_ghosts_light_only_where_the_counterfactual_path_is_compared():
    """The dashed trace lights on the step that compares the electrical
    hop; the dashed cages light on the steps that count the modules. No
    other step lights a ghost, and the steady state lights every real
    region and no ghost."""
    for s in simulate():
        active = set(s.active_regions)
        assert (GHOST_TRACE in active) == (s.phase == "serdes"), s.step
        assert (GHOST_CAGES in active) == (s.phase in {"faceplate", "ledger"}), s.step
    final = simulate()[-1]
    assert set(final.active_regions) == set(REAL_REGIONS)
    assert not set(final.active_regions) & set(GHOSTS)


def test_sub_assemblies_light_as_a_set_except_the_one_that_fails():
    for s in simulate():
        lit = set(s.active_regions) & set(OSAS)
        if s.phase == "enginefault":
            assert lit == {FAILED_OSA}, s.step
        else:
            assert not lit or lit == set(OSAS), f"step {s.step}: {sorted(lit)}"


def test_the_signature_step_has_fibre_and_connectors_and_no_electronics():
    """At the faceplate step the light is already light: the ASIC is not
    lit, the fibre and the connectors are."""
    s = next(s for s in simulate() if s.phase == "faceplate")
    assert {"data-fiber", "mpo", GHOST_CAGES} <= set(s.active_regions)
    assert "asic" not in s.active_regions
    assert s.label == "Out through the faceplate: 0 transceivers, not 72"


def test_vendor_figures_are_labelled_in_the_ledger():
    s = next(s for s in simulate() if s.phase == "ledger")
    assert "NVIDIA" in s.description and "Lambda" in s.description
    assert "twin" in s.description
    assert "not itemised" in s.description


def test_the_laser_swap_follows_the_hardware_manual():
    """NVIDIA's manual (v1.6): one laser per MPO connector, replacement with
    the system powered, a 30-minute limit, and NVIDIA service does it."""
    s = next(x for x in simulate() if x.phase == "laserswap")
    assert s.repair_at_faceplate and s.ports_down == 8
    for word in ("manual", "30 minutes", "NVIDIA service", "one-to-one"):
        assert word in s.description, word
    assert "worst case" not in s.description


def test_the_sub_assembly_is_not_among_the_documented_frus():
    s = next(x for x in simulate() if x.phase == "enginefault")
    assert not s.repair_at_faceplate
    assert "laser modules and fans" in s.description
    assert "reading" in s.description
