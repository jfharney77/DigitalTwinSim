"""The rack-boundary ledger: what still reaches the room (DCI-403).

Three kinds of check. The lemmas of ``spec_room.md`` as properties of
``app.room``; the numbers the spec's tables print, pinned; and the second
implementation, ``tools/xe8812_room_tables.py``, run and compared figure by
figure. The pinned constants were printed by that tool, so a figure here that
moves has moved in two programs that share no code.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from app import room
from app.engine import (
    _FULL,
    BOARDS_PER_RACK,
    COOLANT_CP_J_PER_KG_K,
    COOLANT_DENSITY_KG_PER_L,
    DESIGN_FLOW_LPM,
    coolant_rise_c,
    heat_ledger,
    room_fields,
    simulate,
)
from app.scenarios import board_leak
from twinkit import air
from twinkit.golden import _load_app, answers, digest, static_config
from twinkit.testing import assert_engine_is_pure

BACKEND = Path(__file__).resolve().parents[1]
TOOL = BACKEND.parents[1] / "tools" / "xe8812_room_tables.py"

IT_FULL = heat_ledger(_FULL)[0]
RISE = coolant_rise_c(IT_FULL, DESIGN_FLOW_LPM)
ROOM_C = 25.0

FACE, _, TOP = room.rack_surfaces("in-row")


def _case(supply, position="in-row"):
    return room.RoomCase(supply, ROOM_C, position)


# --- the engine figures the ledger stands on -----------------------------------

def test_the_inputs_are_the_engines():
    """299,880 W at the trays and a 10.0 °C rise. The catalog item wrote
    10.3 °C, from coolant figures the engine stopped using when it moved to
    Dow's table; the mean coolant temperature here is supply + 5.0."""
    assert IT_FULL == 299_880 == sum(_FULL.values()) * BOARDS_PER_RACK
    assert RISE == 10.0
    unrounded = IT_FULL / (DESIGN_FLOW_LPM / 60 * COOLANT_DENSITY_KG_PER_L * COOLANT_CP_J_PER_KG_K)
    assert unrounded == pytest.approx(10.0479, abs=1e-4)


def test_room_is_pure():
    assert_engine_is_pure(room)


# --- Lemma 2: one root, monotone in the coupling, bounded ----------------------

@pytest.mark.parametrize("surface", [FACE, TOP], ids=["face", "top"])
@pytest.mark.parametrize("coolant_c", [30.0, 37.0, 45.0, 55.0, 70.0])
@pytest.mark.parametrize("coupling", [0.5, 5.0, 50.0])
def test_the_balance_is_strictly_decreasing_in_skin_temperature(surface, coolant_c, coupling):
    """f(T_s) on a 2,000-point grid from room to coolant: positive at the
    room end, negative at the coolant end, and every step down. So there is
    exactly one root."""
    n = 2000
    grid = [ROOM_C + (coolant_c - ROOM_C) * i / n for i in range(n + 1)]
    f = [room.balance(surface, coupling, coolant_c, t, ROOM_C) for t in grid]
    assert f[0] == pytest.approx(coupling * (coolant_c - ROOM_C))
    assert f[0] > 0 > f[-1]
    assert all(a > b for a, b in zip(f, f[1:]))


@pytest.mark.parametrize("surface", [FACE, TOP], ids=["face", "top"])
def test_the_loss_itself_rises_with_skin_temperature(surface):
    """The step the proof needs: (h_c + h_r)(T_s − T_a) is increasing even
    though air's properties drift with the film temperature, and the
    upward-plate correlation has no step where its two branches meet."""
    grid = [ROOM_C + 60.0 * i / 6000 for i in range(6001)]
    loss = [room.loss_flux(surface, t, ROOM_C) for t in grid]
    assert loss[0] == 0.0
    assert all(a < b for a, b in zip(loss, loss[1:]))
    steps = [b - a for a, b in zip(loss[1:], loss[2:])]
    assert max(steps) < 3 * min(steps), "a jump: the correlation is not continuous"


@pytest.mark.parametrize("surface", [FACE, TOP], ids=["face", "top"])
def test_the_root_is_a_root_and_is_found_to_a_millikelvin(surface):
    for coupling in (0.5, 5.0, 50.0, 1000.0):
        skin, flux = room.solve_skin(surface, 45.0, ROOM_C, coupling)
        assert ROOM_C < skin < 45.0
        assert room.balance(surface, coupling, 45.0, skin, ROOM_C) == pytest.approx(0.0, abs=1e-6)
        assert room.balance(surface, coupling, 45.0, skin - 1e-3, ROOM_C) > 0
        assert room.balance(surface, coupling, 45.0, skin + 1e-3, ROOM_C) < 0
        assert flux == pytest.approx(room.loss_flux(surface, skin, ROOM_C), abs=1e-6)


@pytest.mark.parametrize("surface", [FACE, TOP], ids=["face", "top"])
def test_the_loss_rises_with_the_coupling_and_the_bound_is_above_all_of_it(surface):
    couplings = [0.1 * 1.5 ** i for i in range(40)]            # 0.1 to 7 x 10^5
    solved = [room.solve_skin(surface, 45.0, ROOM_C, g) for g in couplings]
    skins = [s for s, _ in solved]
    fluxes = [q for _, q in solved]
    assert all(a < b for a, b in zip(skins, skins[1:]))
    assert all(a < b for a, b in zip(fluxes, fluxes[1:]))
    bound_skin, bound = room.solve_skin(surface, 45.0, ROOM_C, None)
    assert bound_skin == 45.0
    assert all(q < bound for q in fluxes)
    assert fluxes[-1] == pytest.approx(bound, rel=1e-4)        # and it is approached


def test_a_surface_no_warmer_than_the_room_loses_nothing():
    assert room.solve_skin(FACE, 25.0, ROOM_C, None) == (25.0, 0.0)
    assert room.solve_skin(FACE, 20.0, ROOM_C, 5.0) == (25.0, 0.0)
    assert room.h_vertical(25.0, 25.0, 2.2) == 0.0 and room.h_up(24.0, 25.0, 0.2) == 0.0


# --- the correlations, in their ranges -----------------------------------------

def test_the_regimes_at_the_worked_temperatures():
    """Faces turbulent (Ra about 10^10); the top between the two branches'
    crossing (4.7 x 10^6) and 10^11, where the larger-of-two rule is on the
    Ra^(1/3) branch. Convection coefficients in the textbook's 2 to 25
    W/(m²·K) for free air; radiation the larger share at emissivity 0.9."""
    for mean in (37.0, 45.0):
        ra_face = room.rayleigh(mean, ROOM_C, FACE.length_m)
        ra_top = room.rayleigh(mean, ROOM_C, TOP.length_m)
        assert 1e9 < ra_face < 1e12
        assert 4.7e6 < ra_top < 1e11
        hc_face = room.h_vertical(mean, ROOM_C, FACE.length_m)
        hc_top = room.h_up(mean, ROOM_C, TOP.length_m)
        hr = room.h_radiation(mean, ROOM_C, 0.9)
        assert 3.0 < hc_face < 3.8 and 4.0 < hc_top < 4.9 and 5.7 < hr < 6.0
        assert 0.55 < hr / (hr + hc_top) < hr / (hr + hc_face) < 0.66
    assert TOP.length_m == pytest.approx(0.2)                  # area over perimeter


def test_the_upward_plate_is_the_textbook_pair_outside_one_window():
    """max(0.54 Ra^1/4, 0.15 Ra^1/3) is the laminar branch below Ra =
    4.7 x 10^6 and the turbulent branch above; the textbook switches at 10^7,
    so the two disagree only in between, by at most 6.4 %."""
    cross = (0.54 / 0.15) ** 12
    assert cross == pytest.approx(4.74e6, rel=1e-2)
    for ra in (1e4, 1e6, cross * 0.999):
        assert 0.54 * ra ** 0.25 > 0.15 * ra ** (1 / 3)
    for ra in (cross * 1.001, 1e7, 1e9, 1e11):
        assert 0.15 * ra ** (1 / 3) > 0.54 * ra ** 0.25
    assert 0.15 * 1e7 ** (1 / 3) / (0.54 * 1e7 ** 0.25) == pytest.approx(1.064, abs=1e-3)


def test_radiation_is_the_fourth_power_law_exactly():
    ts, ta = 45.0 + air.KELVIN, ROOM_C + air.KELVIN
    assert room.h_radiation(45.0, ROOM_C, 0.9) * (ts - ta) == pytest.approx(
        0.9 * room.SIGMA * (ts ** 4 - ta ** 4), rel=1e-12)


def test_churchill_chu_against_a_hand_calculation():
    """At the 300 K row (Pr 0.707, ν 1.568e-5, k 0.02624), a 2.2 m face 20 K
    above 16.85 °C air: Ra = 9.80665 x 20 x 2.2³ x 0.707 / (300 x 1.568e-5²)
    = 2.002e10, the bracket is 1.1933, Nu = (0.825 + 0.387 x 52.11 / 1.1933)²
    = 314.2 and h = 314.2 x 0.02624 / 2.2 = 3.747 W/(m²·K)."""
    room_c = 300.0 - 10.0 - air.KELVIN
    skin_c = room_c + 20.0
    assert room.rayleigh(skin_c, room_c, 2.2) == pytest.approx(2.002e10, rel=5e-4)
    assert (1 + (0.492 / 0.707) ** (9 / 16)) ** (8 / 27) == pytest.approx(1.1933, abs=5e-5)
    assert room.h_vertical(skin_c, room_c, 2.2) == pytest.approx(3.747, abs=1e-3)


# --- the worked table ----------------------------------------------------------

#: W/m², as tools/xe8812_room_tables.py prints them: supply °C, surface, bound
#: and loose, with the loose skin temperature.
CELLS = {
    (32.0, "face"): (106.9, 36.7, 29.65),
    (32.0, "top"): (117.6, 37.9, 29.43),
    (40.0, "face"): (193.3, 62.6, 32.49),
    (40.0, "top"): (215.0, 64.4, 32.12),
}
#: Whole watts for the areas in ``rack_surfaces``: face 1.32 m², top 0.72 m².
CELL_WATTS = {
    (32.0, "face"): (141, 49), (32.0, "top"): (85, 27),
    (40.0, "face"): (255, 83), (40.0, "top"): (155, 46),
}
#: Surface totals, W: (supply, position) -> (bound, loose).
SURFACE_TOTALS = {
    (32.0, "in-row"): (366.8, 124.3),
    (32.0, "end-of-row"): (648.9, 221.3),
    (40.0, "in-row"): (665.0, 211.5),
    (40.0, "end-of-row"): (1175.2, 376.6),
}


@pytest.mark.parametrize("key", sorted(CELLS))
def test_the_worked_table_cells(key):
    supply, name = key
    surface = FACE if name == "face" else TOP
    mean = supply + RISE / 2
    _, bound = room.solve_skin(surface, mean, ROOM_C, None)
    skin, loose = room.solve_skin(surface, mean, ROOM_C, room.LOOSE_COUPLING_W_PER_M2K)
    want_bound, want_loose, want_skin = CELLS[key]
    assert bound == pytest.approx(want_bound, abs=0.05)
    assert loose == pytest.approx(want_loose, abs=0.05)
    assert skin == pytest.approx(want_skin, abs=0.005)
    watts_bound, watts_loose = CELL_WATTS[key]
    assert bound * surface.area_m2 == pytest.approx(watts_bound, abs=1.0)
    assert loose * surface.area_m2 == pytest.approx(watts_loose, abs=1.0)


@pytest.mark.parametrize("key", sorted(SURFACE_TOTALS))
def test_the_surface_totals(key):
    supply, position = key
    surfaces = room.rack_surfaces(position)
    bound = room.surface_watts(surfaces, _case(supply, position), RISE)
    loose = room.surface_watts(surfaces, _case(supply, position), RISE,
                               room.LOOSE_COUPLING_W_PER_M2K)
    assert (bound, loose) == pytest.approx(SURFACE_TOTALS[key], abs=0.05)


def test_the_surfaces():
    in_row = room.rack_surfaces("in-row")
    assert [(s.id, round(s.area_m2, 2)) for s in in_row] == [
        ("front", 1.32), ("rear", 1.32), ("top", 0.72)]
    end = room.rack_surfaces("end-of-row")
    assert [(s.id, round(s.area_m2, 2)) for s in end][3:] == [("side", 2.64)]
    for s in end:
        assert s.coupling_w_per_m2k is None and s.coolant == "mean"
        assert "estimate" in s.source
    with pytest.raises(ValueError):
        room.rack_surfaces("island")


def test_bare_metal_halves_the_loss():
    """Radiation is about 60 % of the loss at emissivity 0.9, so the
    emissivity matters more than the convection correlation."""
    bare = tuple(s._replace(emissivity=0.15) for s in room.rack_surfaces())
    painted = room.surface_watts(room.rack_surfaces(), _case(40.0), RISE)
    assert room.surface_watts(bare, _case(40.0), RISE) / painted == pytest.approx(0.50, abs=0.01)


# --- Lemma 3: the busbar -------------------------------------------------------

def test_the_busbar_factor_is_the_segment_sum():
    for n in (1, 2, 3, 36, 400):
        by_segments = sum(((n - j + 1) / n) ** 2 / n for j in range(1, n + 1))
        assert room.busbar_factor(n) == pytest.approx(by_segments, rel=1e-12)
    assert room.busbar_factor(1) == 1.0
    assert room.busbar_factor(36) == pytest.approx(37 * 73 / 7776, rel=1e-12)
    assert room.busbar_factor(36) == pytest.approx(0.34735, abs=5e-6)
    assert room.busbar_factor(36, "middle") == pytest.approx(703 / 1944 / 4, rel=1e-12)
    # It falls to a third from above.
    factors = [room.busbar_factor(n) for n in (1, 2, 4, 36, 1000, 10 ** 6)]
    assert all(a > b for a, b in zip(factors, factors[1:]))
    assert factors[-1] == pytest.approx(1 / 3, abs=1e-6) and factors[-1] > 1 / 3
    with pytest.raises(ValueError):
        room.busbar_factor(35, "middle")


def test_lemma_three_numbers():
    """249.9 W end-fed and 65.0 W middle-fed at 50 V; 0.98 W at 800 V."""
    bar = room.DEFAULT_BUSBAR
    assert (bar.volts, bar.resistance_uohm, bar.taps, bar.feed) == (50.0, 20.0, 36, "end")
    assert IT_FULL / bar.volts == pytest.approx(5997.6)
    assert room.busbar_loss(bar, IT_FULL) == pytest.approx(249.89, abs=0.005)
    assert room.busbar_loss(bar._replace(feed="middle"), IT_FULL) == pytest.approx(65.04, abs=0.005)
    high = room.busbar_loss(bar._replace(volts=800.0), IT_FULL)
    assert high == pytest.approx(0.976, abs=0.0005)
    # The loss goes as 1 / V².
    assert room.busbar_loss(bar, IT_FULL) / high == pytest.approx((800 / 50) ** 2, rel=1e-12)


# --- Lemma 1: the shelves ------------------------------------------------------

def test_flat_shelf_losses():
    for eta, want in ((0.98, 6120.0), (0.975, 7689.2), (0.96, 12495.0)):
        assert room.shelf_loss(room.flat_shelf(eta), IT_FULL) == pytest.approx(want, abs=0.05)


def test_the_loss_curve_passes_through_its_points_and_only_rises():
    shelf = room.DEFAULT_SHELF
    assert shelf.cooling == "unknown" and "estimate" in shelf.source
    a, b, c = room.loss_coefficients(shelf)
    assert a > 0 and b > 0 and c > 0, "fixed, proportional and resistive parts"
    for x, eta in shelf.efficiency_curve:
        assert room.shelf_efficiency(shelf, x * shelf.rated_w) == pytest.approx(eta, rel=1e-12)
    outputs = [shelf.rated_w * i / 1000 for i in range(1, 1101)]
    losses = [room.shelf_loss(shelf, p) for p in outputs]
    assert all(x < y for x, y in zip(losses, losses[1:]))
    assert room.shelf_loss(shelf, 0.0) == 0.0
    # Lightly loaded shelves are poor converters, as real ones are.
    assert room.shelf_efficiency(shelf, 0.01 * shelf.rated_w) < 0.70
    assert max(room.shelf_efficiency(shelf, p) for p in outputs) < 0.977


# --- the two ledgers -----------------------------------------------------------

def _full(position="in-row", **kw):
    return room.room_ledger(IT_FULL, DESIGN_FLOW_LPM, RISE, _case(40.0, position), **kw)


#: The four cases of the spec's table: shelf, position, which end, and the
#: watts to the room, the facility's watts and the share, as the tool prints.
FOUR_CASES = [
    ("liquid, bound", room.flat_shelf(0.975, "liquid"), "in-row", "high", 914.9, 307_825.5, 0.30),
    ("liquid, loose", room.flat_shelf(0.975, "liquid"), "in-row", "low", 461.4, 307_825.5, 0.15),
    ("air 97.5 %", room.flat_shelf(0.975, "air"), "in-row", "high", 8_610.5, 307_825.5, 2.80),
    ("air 96 %, end of row", room.flat_shelf(0.96, "air"), "end-of-row", "high",
     13_930.5, 312_635.3, 4.46),
]


@pytest.mark.parametrize("case", FOUR_CASES, ids=[c[0] for c in FOUR_CASES])
def test_the_four_case_totals(case):
    _, shelf, position, end, want_room, want_facility, want_share = case
    ledger = _full(position, shelf=shelf)
    got = ledger.room_watts_high if end == "high" else ledger.room_watts_low
    assert got == pytest.approx(want_room, abs=0.05)
    assert ledger.facility_watts == pytest.approx(want_facility, abs=0.05)
    assert got / ledger.facility_watts * 100 == pytest.approx(want_share, abs=0.005)


def test_the_shelves_feed_the_busbar_loss_too():
    """The catalog item took the shelf loss on the tray load alone (7,689 W at
    97.5 %). The shelves deliver the busbar's loss as well, so the figure is
    6.4 W more, and the ledger counts it."""
    ledger = _full(shelf=room.flat_shelf(0.975, "air"))
    on_trays = IT_FULL * (1 / 0.975 - 1)
    assert ledger.shelf_loss_watts - on_trays == pytest.approx(
        ledger.busbar_loss_watts * (1 / 0.975 - 1), rel=1e-9)
    assert ledger.shelf_loss_watts == pytest.approx(7695.6, abs=0.05)


@pytest.mark.parametrize("cooling", room.SHELF_COOLING)
@pytest.mark.parametrize("position", ["in-row", "end-of-row"])
def test_the_rack_ledger_closes_on_every_step(cooling, position):
    """facility = it + shelf + busbar, and facility = liquid out + room at
    both ends of the range, to floating-point tolerance."""
    shelf = room.DEFAULT_SHELF._replace(cooling=cooling)
    for s in simulate() + board_leak():
        ledger = room.room_ledger(s.it_watts, s.flow_lpm, s.coolant_rise_c,
                                  _case(40.0, position), shelf=shelf)
        assert ledger.facility_watts == pytest.approx(
            s.it_watts + ledger.shelf_loss_watts + ledger.busbar_loss_watts, abs=1e-9)
        assert ledger.liquid_out_watts_high + ledger.room_watts_low == pytest.approx(
            ledger.facility_watts, abs=1e-9)
        assert ledger.liquid_out_watts_low + ledger.room_watts_high == pytest.approx(
            ledger.facility_watts, abs=1e-9)
        assert ledger.shelf_loss_air_low <= ledger.shelf_loss_air_high <= ledger.shelf_loss_watts
        assert 0 <= ledger.room_watts_low <= ledger.room_watts_high


def test_the_unknown_is_the_whole_width_of_the_range():
    """Liquid-cooled shelves leave 0.5 to 0.9 kW; air-cooled ones 8.2 to 8.6.
    Not knowing which is the range from the lowest to the highest."""
    liquid = _full(shelf=room.DEFAULT_SHELF._replace(cooling="liquid"))
    aired = _full(shelf=room.DEFAULT_SHELF._replace(cooling="air"))
    unknown = _full()
    assert (unknown.room_watts_low, unknown.room_watts_high) == (
        liquid.room_watts_low, aired.room_watts_high)
    assert liquid.room_watts_high < aired.room_watts_low
    assert (round(liquid.room_watts_low), round(liquid.room_watts_high)) == (461, 915)
    assert (round(aired.room_watts_low), round(aired.room_watts_high)) == (8158, 8611)
    with pytest.raises(ValueError):
        _full(shelf=room.DEFAULT_SHELF._replace(cooling="immersion"))


def test_a_dry_rack_loses_nothing_and_a_filled_idle_one_a_little():
    dry = room.room_ledger(0, 0, 0.0)
    assert dry.room_watts_high == 0.0 and dry.facility_watts == 0.0
    idle = room.room_ledger(0, 120, 0.0)
    assert idle.facility_watts == 0.0
    assert (round(idle.room_watts_low), round(idle.room_watts_high)) == (157, 475)
    # That heat comes back out of the coolant: the CDU supplies it.
    assert idle.liquid_out_watts_low == -idle.room_watts_high


# --- the trace -----------------------------------------------------------------

#: (room low, room high, facility) on each step of the bring-up, whole watts.
TRACE = [
    ("off", 0, 0, 0),
    ("fill", 157, 475, 0),
    ("verify", 157, 475, 0),
    ("power", 157, 2096, 4500),
    ("boot", 167, 2479, 37262),
    ("gpuinit", 240, 4334, 147049),
    ("fuse", 247, 4489, 154400),
    ("fabric", 258, 4730, 165434),
    ("load", 461, 8611, 307826),
    ("steady", 461, 8611, 307826),
]


def test_the_trace_carries_the_range():
    got = [(s.phase, s.room_watts_low, s.room_watts_high, s.facility_watts) for s in simulate()]
    assert got == TRACE


def test_the_tray_ledger_is_untouched():
    """The twin's one idea, on every step of both traces and for every
    answer to the shelf question: no tray watt in air, liquid equal to the
    load exactly, no fans in the trays, and the rise what Q = m cp dT gives
    for the tray load alone (Lemma 4)."""
    traces = [simulate(), board_leak()] + [simulate(c) for c in room.SHELF_COOLING]
    for trace in traces:
        for s in trace:
            assert s.air_watts == 0 and s.fans_installed == 0
            assert s.liquid_watts == s.it_watts
            assert s.coolant_rise_c == coolant_rise_c(s.it_watts, s.flow_lpm)
            assert s.facility_watts >= s.it_watts
            assert s.room_watts_low <= s.room_watts_high


def test_lemma_four_the_rise_barely_moves():
    """Take the surface loss out of the coolant before the CDU sees it and
    the rise falls by under 0.04 °C on every step, 0.4 % at most. On the
    bring-up no step's printed decimal moves (10.048 to 10.026 °C at full
    load in a row). The engine does not take it out: ``coolant_rise_c`` is
    the tray load's rise.

    The catalog item said the shift is always below the rounding. It is not:
    with one board out the rise is 9.769 °C, and the bound's 665 W would take
    it to 9.747 °C, across 9.75. The low estimate (212 W) leaves it at 9.8."""
    per_kelvin = DESIGN_FLOW_LPM / 60 * COOLANT_DENSITY_KG_PER_L * COOLANT_CP_J_PER_KG_K
    moved = []
    for position in ("in-row", "end-of-row"):
        for s in simulate() + board_leak():
            if not s.it_watts:
                continue
            ledger = room.room_ledger(s.it_watts, s.flow_lpm, s.coolant_rise_c,
                                      _case(40.0, position))
            before = s.it_watts / per_kelvin
            after = (s.it_watts - ledger.surface_watts_high) / per_kelvin
            assert 0 < before - after < 0.04
            assert round(before, 1) == s.coolant_rise_c
            if round(after, 1) != s.coolant_rise_c:
                moved.append((position, s.phase, s.it_watts))
            low = (s.it_watts - ledger.surface_watts_low) / per_kelvin
            if s.it_watts > 100_000:
                assert round(low, 1) == s.coolant_rise_c, (position, s.phase)
    assert {(p, w) for _, p, w in moved} <= {
        ("boardoff", 291_550), ("service", 291_550), ("reverify", 291_550)}
    assert not [m for m in moved if m[1] in {s.phase for s in simulate()}]
    assert (IT_FULL - 665.0) / per_kelvin == pytest.approx(10.026, abs=5e-4)
    assert (IT_FULL - 1175.2) / per_kelvin == pytest.approx(10.009, abs=5e-4)
    assert (291_550 - 665.0) / per_kelvin == pytest.approx(9.747, abs=5e-4)


def test_shelf_cooling_only_moves_the_room_figures():
    base = simulate()
    for cooling in ("air", "liquid"):
        other = simulate(cooling)
        strip = {"room_watts_low", "room_watts_high"}
        assert [s.model_dump(exclude=strip) for s in other] == [
            s.model_dump(exclude=strip) for s in base]
    full = {c: simulate(c)[-1] for c in room.SHELF_COOLING}
    assert (full["liquid"].room_watts_low, full["liquid"].room_watts_high) == (461, 915)
    assert (full["air"].room_watts_low, full["air"].room_watts_high) == (8158, 8611)
    assert (full["unknown"].room_watts_low, full["unknown"].room_watts_high) == (461, 8611)
    assert room_fields(0, 0, 0.0) == {
        "room_watts_low": 0, "room_watts_high": 0, "facility_watts": 0}
    with pytest.raises(ValueError):
        simulate("immersion")


def test_every_poweron_answer_is_the_old_one_plus_three_fields():
    """Strip roomWattsLow, roomWattsHigh and facilityWatts from every
    /api/poweron answer (five levels, both scenarios) and what is left has
    the digest accepted before this ledger existed. ``golden_before_room.json``
    holds those digests. If the bring-up itself is changed on purpose, this
    file is re-pinned from the new answers with the three fields stripped."""
    pinned = json.loads((BACKEND / "tests" / "golden_before_room.json").read_text())["routes"]
    app = _load_app(BACKEND)
    seen = 0
    for route, payload in answers(app, static_config(BACKEND.parent / "frontend")):
        if "/api/poweron" not in route:
            continue
        for step in payload["trace"]:
            for field in ("roomWattsLow", "roomWattsHigh", "facilityWatts"):
                assert field in step, (route, step["step"])
        stripped = {**payload, "trace": [
            {k: v for k, v in step.items()
             if k not in ("roomWattsLow", "roomWattsHigh", "facilityWatts")}
            for step in payload["trace"]]}
        assert digest(stripped) == pinned[route], route
        seen += 1
    assert seen == len(pinned) == 18


# --- the second implementation -------------------------------------------------

@pytest.fixture(scope="module")
def tool():
    if not TOOL.exists():
        pytest.skip("tools/xe8812_room_tables.py is not in this checkout")
    done = subprocess.run([sys.executable, str(TOOL), "--json"],
                          capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def test_the_tool_shares_no_code_with_the_backend():
    if not TOOL.exists():
        pytest.skip("tools/xe8812_room_tables.py is not in this checkout")
    source = TOOL.read_text()
    assert "twinkit" not in source.split('"""', 2)[2]
    assert "from app" not in source and "import app" not in source


def test_both_implementations_agree(tool):
    """Bisection here, regula falsi there; this module's air table through
    twinkit, the tool's typed in again. Every figure to a milliwatt."""
    tol = 1e-3
    assert tool["it_full_w"] == IT_FULL
    assert round(tool["rise_c"], 1) == RISE

    for supply in (32.0, 40.0):
        mean = supply + RISE / 2
        for name, surface in (("face", FACE), ("top", TOP)):
            for label, g in (("bound", None), ("loose", room.LOOSE_COUPLING_W_PER_M2K)):
                skin, flux = room.solve_skin(surface, mean, ROOM_C, g)
                cell = tool["cells"][f"{supply:g}/{name}/{label}"]
                assert flux == pytest.approx(cell["flux"], abs=tol)
                assert skin == pytest.approx(cell["skin_c"], abs=1e-6)
        for position in ("in-row", "end-of-row"):
            surfaces = room.rack_surfaces(position)
            for label, g in (("bound", None), ("loose", room.LOOSE_COUPLING_W_PER_M2K)):
                assert room.surface_watts(surfaces, _case(supply, position), RISE, g) == \
                    pytest.approx(tool["surface_totals"][f"{supply:g}/{position}/{label}"], abs=tol)

    bar = room.DEFAULT_BUSBAR
    assert room.busbar_loss(bar, IT_FULL) == pytest.approx(tool["busbar"]["end_50"], abs=tol)
    assert room.busbar_loss(bar._replace(feed="middle"), IT_FULL) == pytest.approx(
        tool["busbar"]["middle_50"], abs=tol)
    assert room.busbar_loss(bar._replace(volts=800.0), IT_FULL) == pytest.approx(
        tool["busbar"]["end_800"], abs=tol)

    for eta, want in tool["shelf_loss"].items():
        assert room.shelf_loss(room.flat_shelf(float(eta)), IT_FULL) == pytest.approx(want, abs=tol)
    for x, want in tool["curve_loss"].items():
        assert room.shelf_loss(room.DEFAULT_SHELF, float(x) * room.DEFAULT_SHELF.rated_w) == \
            pytest.approx(want, abs=tol)

    for (_, shelf, position, end, *_), theirs in zip(FOUR_CASES, tool["cases"]):
        ledger = _full(position, shelf=shelf)
        ours = ledger.room_watts_high if end == "high" else ledger.room_watts_low
        assert ours == pytest.approx(theirs["room"], abs=tol)
        assert ledger.facility_watts == pytest.approx(theirs["facility"], abs=tol)
        assert ledger.busbar_loss_watts == pytest.approx(theirs["busbar"], abs=tol)
        assert ledger.shelf_loss_watts == pytest.approx(theirs["shelf"], abs=tol)
        assert abs(theirs["closure"]) < 1e-9

    trace = simulate()
    assert len(trace) == len(tool["steps"])
    for s, theirs in zip(trace, tool["steps"]):
        ledger = room.room_ledger(s.it_watts, s.flow_lpm, s.coolant_rise_c)
        assert ledger.facility_watts == pytest.approx(theirs["facility"], abs=tol), s.phase
        assert ledger.room_watts_low == pytest.approx(theirs["room_low"], abs=tol), s.phase
        assert ledger.room_watts_high == pytest.approx(theirs["room_high"], abs=tol), s.phase
        assert (s.room_watts_low, s.room_watts_high, s.facility_watts) == (
            round(theirs["room_low"]), round(theirs["room_high"]), round(theirs["facility"]))

    out = next(s for s in board_leak() if s.phase == "boardoff")
    theirs = tool["steps_35_boards"]
    assert (out.room_watts_low, out.room_watts_high, out.facility_watts) == (
        round(theirs["room_low"]), round(theirs["room_high"]), round(theirs["facility"]))
