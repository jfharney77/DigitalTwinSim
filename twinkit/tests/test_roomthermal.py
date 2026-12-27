"""``twinkit.roomthermal``: a room that has lost its cooling (DCI-283).

The spec's table (DellPowerEdgeR760Thermal/spec_room_ride_through.md §5) is
pinned here by two routes inside the module, the exact modal solution and
the explicit-Euler step; ``tools/room_ridethrough_tables.py`` is the third,
sharing no code with either.
"""

from __future__ import annotations

import math

import pytest

import twinkit.roomthermal as rt
from twinkit.roomthermal import (
    NO_ENVELOPE,
    Envelope,
    Plant,
    Room,
    chiller_hold_w,
    final_rise_k,
    linear_response,
    march,
    slab_stable,
    stored_j,
    steady,
    step,
    surface_fraction_convective,
    surface_rise_constant_flux,
    time_to,
)
from twinkit.testing import assert_engine_is_pure

# The spec's room, every figure an estimate: 6 × 4 × 3 m, twenty 700 W
# servers, 28 kg of metal each at 600 J/(kg·K) and 120 kg of rack steel at
# 500, 75 W/K a server, 108 m² at 4 W/(m²·K), supply 22 °C.
P = 14_000.0
CA = 1.2 * 1005.0 * 72.0
CS = 20 * 28 * 600.0 + 120 * 500.0
GS = 20 * 75.0
FIXED = Envelope("fixed", 108.0, 4.0)
CONCRETE = Envelope("slab", 108.0, 4.0, 1.4, 2300.0, 880.0, 0.15, 30)
WATER = 4186.0 * 1000.0          # J/(m³·K)
COIL = 0.05 * WATER
STOPPED = Plant(False, False, 0.0)
FANS = Plant(True, False, 0.0)
FANS_PUMPS = Plant(True, True, 0.0)
RISES = (5.0, 10.0, 13.0)        # to 27, 32 and 35 °C from 22


def room(metal: bool = True, coil: float = 0.0, loop_m3: float = 0.0,
         env: Envelope = FIXED, gw: float = P / 12.0, gp: float = P / 5.0) -> Room:
    return Room(CA, CS if metal else 0.0, GS if metal else 0.0, coil,
                loop_m3 * WATER, gw, gp, env)


def test_the_capacities_are_the_specs() -> None:
    assert CA == pytest.approx(86_832.0)
    assert CS == pytest.approx(396_000.0)
    assert FIXED.film_w_m2k * FIXED.area_m2 == pytest.approx(432.0)
    # Air alone, nothing else: 0.16 K/s, 13 K in 81 s.
    assert P / CA == pytest.approx(0.161, abs=0.001)
    assert time_to(13.0, room(False, env=NO_ENVELOPE), STOPPED, P) == pytest.approx(80.6, abs=0.1)


#: Spec table rows that are a node model: seconds to +5, +10 and +13 K.
SPEC_NODE_ROWS = {
    "air": ((False, 0.0, 0.0, STOPPED), (34.0, 75.0, 103.0)),
    "air-and-metal": ((True, 0.0, 0.0, STOPPED), (50.0, 4.0 * 60, 7.2 * 60)),
}


@pytest.mark.parametrize("name", SPEC_NODE_ROWS)
def test_the_specs_fans_off_rows_are_reproduced_within_2_percent(name: str) -> None:
    (metal, coil, loop, plant), want = SPEC_NODE_ROWS[name]
    r = room(metal, coil, loop)
    for rise, seconds in zip(RISES, want):
        assert time_to(rise, r, plant, P) == pytest.approx(seconds, rel=0.02)


#: The spec's water rows treat air, metal and water as one lump, which is
#: the limit of an infinitely good coil and pump. (water m³, minutes).
SPEC_LUMPED_ROWS = [
    (0.05, (4.5, 9.9, 13.7)),
    (0.25, (9.9, 21.8, 30.3)),
    (0.5, (16.7, 36.7, 51.0)),
    (1.0, (30.2, 66.5, 92.4)),
]


@pytest.mark.parametrize("m3,minutes", SPEC_LUMPED_ROWS)
def test_the_specs_water_rows_are_the_one_lump_limit(m3: float, minutes) -> None:
    tau = (CA + CS + m3 * WATER) / 432.0
    final = P / 432.0
    for rise, want in zip(RISES, minutes):
        lump = -tau * math.log(1.0 - rise / final)
        assert lump / 60.0 == pytest.approx(want, abs=0.06)
        # The node model gets there as every coupling goes to infinity.
        big = Room(CA, CS, 1e9, m3 * WATER, 0.0, 1e9, 0.0, FIXED)
        assert time_to(rise, big, FANS, P) == pytest.approx(lump, rel=1e-3)


#: What the node model gives with a real coil (12 K air to water) and a
#: real pump (5 K coil to loop): seconds to +5, +10, +13 K. The water rows
#: are longer than the spec's one lump because the coil's approach shrinks
#: as the envelope and the metal take a share of the heat.
NODE_ROWS = {
    "fans-50l": ((True, COIL, 0.0, FANS), (286.7, 635.1, 892.3)),
    "pumps-0.25": ((True, COIL, 0.25, FANS_PUMPS), (1169.9, 2239.4, 2983.8)),
    "pumps-0.5": ((True, COIL, 0.5, FANS_PUMPS), (1852.2, 3637.4, 4901.2)),
    "pumps-1.0": ((True, COIL, 1.0, FANS_PUMPS), (3125.8, 6379.1, 8699.0)),
}


@pytest.mark.parametrize("name", NODE_ROWS)
def test_the_node_models_water_rows(name: str) -> None:
    (metal, coil, loop, plant), want = NODE_ROWS[name]
    r = room(metal, coil, loop)
    for rise, seconds in zip(RISES, want):
        assert time_to(rise, r, plant, P) == pytest.approx(seconds, abs=0.2)


ALL_ROWS = {**SPEC_NODE_ROWS, **NODE_ROWS}


@pytest.mark.parametrize("name", ALL_ROWS)
def test_the_integrator_matches_the_exact_solution_within_1_percent(name: str) -> None:
    (metal, coil, loop, plant), _ = ALL_ROWS[name]
    r = room(metal, coil, loop)
    for rise in RISES:
        exact = time_to(rise, r, plant, P)
        euler = march(r, steady(r, 22.0, P), P, plant, 1.0, 22.0 + rise, 6 * 3600.0)
        assert euler == pytest.approx(exact, rel=0.01)
    # And along the whole curve, not just at the crossings.
    rise_at = linear_response(r, plant, P)
    s = steady(r, 22.0, P)
    for t in range(1, 1801):
        s = step(s, P, plant, r, 1.0)
        if t % 300 == 0:
            assert s.air_c - 22.0 == pytest.approx(rise_at(float(t)), rel=0.01)


def test_the_buffers_fill_in_order() -> None:
    order = ["air", "air-and-metal", "fans-50l", "pumps-0.25", "pumps-0.5", "pumps-1.0"]
    for rise in RISES:
        times = []
        for name in order:
            (metal, coil, loop, plant), _ = ALL_ROWS[name]
            times.append(time_to(rise, room(metal, coil, loop), plant, P))
        assert times == sorted(times)
        assert len(set(times)) == len(times)


def test_time_constants_and_final_rise() -> None:
    lam, _, _, _ = rt._modes(room(), STOPPED, P)
    fast, slow = sorted(1.0 / x for x in lam)
    assert fast == pytest.approx(40.0, abs=1.0)            # air and fins
    assert slow / 60.0 == pytest.approx(22.4, abs=0.1)     # room draining to the envelope
    assert final_rise_k(room(), STOPPED, P) == pytest.approx(P / 432.0)
    # 55 °C is 33 K up: never at 700 W a server, 30.9 min at 900 W, and
    # 15.4 min at 700 W with no envelope at all.
    assert time_to(33.0, room(), STOPPED, P) is None
    assert time_to(33.0, room(), STOPPED, 18_000.0) / 60.0 == pytest.approx(30.9, abs=0.05)
    assert time_to(33.0, room(env=NO_ENVELOPE), STOPPED, P) / 60.0 == pytest.approx(15.4, abs=0.05)
    assert final_rise_k(room(env=NO_ENVELOPE), STOPPED, P) is None


def test_the_specs_sensitivity_of_the_35_degree_time() -> None:
    def minutes(ca=CA, cs=CS, gs=GS, env=FIXED) -> float:
        return time_to(13.0, Room(ca, cs, gs, 0.0, 0.0, 0.0, 0.0, env), STOPPED, P) / 60.0

    assert minutes() == pytest.approx(7.2, abs=0.05)
    assert minutes(ca=2 * CA) == pytest.approx(9.3, abs=0.05)
    assert minutes(cs=CS / 2) == pytest.approx(4.6, abs=0.05)     # spec prints 4.7
    assert minutes(cs=2 * CS) == pytest.approx(12.4, abs=0.05)
    assert minutes(gs=GS / 2) == pytest.approx(4.2, abs=0.05)
    assert minutes(env=Envelope("fixed", 108.0, 8.0)) == pytest.approx(16.5, abs=0.05)
    assert minutes(env=NO_ENVELOPE) == pytest.approx(3.9, abs=0.05)


def test_steady_is_a_fixed_point_while_the_chiller_removes_the_load() -> None:
    for env in (FIXED, CONCRETE, NO_ENVELOPE):
        r = room(True, COIL, 0.5, env)
        s0 = steady(r, 22.0, P)
        assert s0.coil_c == pytest.approx(22.0 - 12.0)
        assert s0.loop_c == pytest.approx(22.0 - 17.0)
        s = s0
        for _ in range(600):
            hold = chiller_hold_w(s, r, True, s0.loop_c, 1.25 * P, 1.0)
            assert hold == pytest.approx(P)
            s = step(s, P, Plant(True, True, hold), r, 1.0)
        assert s.air_c == pytest.approx(22.0, abs=1e-9)
        assert s.loop_c == pytest.approx(s0.loop_c, abs=1e-9)


@pytest.mark.parametrize("env", [CONCRETE, NO_ENVELOPE])
@pytest.mark.parametrize("plant", [STOPPED, FANS, FANS_PUMPS])
def test_energy_is_conserved_when_nothing_leaves_the_room(env: Envelope, plant: Plant) -> None:
    r = room(True, COIL, 0.5, env)
    s0 = steady(r, 22.0, P)
    s = s0
    put_in = 0.0
    for t in range(1800):
        # Before the event the coil carried P out of the air and the pumps
        # carried it on; a node that is cut off keeps its temperature.
        s = step(s, P, plant, r, 1.0)
        put_in += P
    assert stored_j(r, s, s0) == pytest.approx(put_in, rel=1e-9)


def test_the_slab_follows_the_semi_infinite_solid_until_the_heat_reaches_the_back() -> None:
    # Air held 10 K above a concrete wall: the film flux must fall the way
    # Carslaw and Jaeger's convective solution says.
    r = Room(1e15, envelope=CONCRETE)
    s = steady(r, 22.0, 0.0)._replace(air_c=32.0)
    assert slab_stable(CONCRETE, 1.0)
    for t in range(1, 3601):
        s = step(s, 0.0, STOPPED, r, 1.0)
        if t in (60, 300, 900, 1800, 3600):
            frac = surface_fraction_convective(float(t), 4.0, 1.4, 2300.0, 880.0)
            want = 4.0 * 108.0 * 10.0 * (1.0 - frac)
            assert rt.envelope_flux_w(r, s) == pytest.approx(want, rel=0.01)
    # After an hour a concrete surface has followed a seventh of the step:
    # behind a 4 W/(m²·K) film, 150 mm of concrete is close to a fixed sink.
    assert 0.13 < frac < 0.16


def test_the_two_semi_infinite_solutions_agree_with_each_other() -> None:
    # Early on the convective case is a constant flux h·ΔT, so its surface
    # rise is the constant-flux formula's.
    k, rho, c, h = 1.4, 2300.0, 880.0, 4.0
    t = 1.0
    frac = surface_fraction_convective(t, h, k, rho, c)
    rise = surface_rise_constant_flux(h * 1.0, t, k, rho, c)
    assert frac == pytest.approx(rise, rel=0.01)
    assert surface_fraction_convective(1e12, h, k, rho, c) == pytest.approx(1.0, abs=1e-3)
    assert surface_fraction_convective(0.0, h, k, rho, c) == 0.0


def test_a_slab_too_fine_for_the_step_is_reported() -> None:
    fine = CONCRETE._replace(cells=3000)
    assert not slab_stable(fine, 1.0)
    assert slab_stable(fine, 0.001)


def test_bad_rooms_are_refused() -> None:
    with pytest.raises(ValueError):
        steady(Room(0.0), 22.0, P)
    with pytest.raises(ValueError):
        steady(Room(CA, envelope=Envelope("brick")), 22.0, P)
    with pytest.raises(ValueError):
        steady(Room(CA, envelope=Envelope("slab", 108.0, 4.0)), 22.0, P)
    with pytest.raises(ValueError):
        linear_response(room(env=CONCRETE), STOPPED, P)


def test_the_module_is_pure() -> None:
    assert_engine_is_pure(rt)
