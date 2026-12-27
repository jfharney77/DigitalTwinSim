"""The fan-wall network (DCI-298), held to its closed forms, to the catalog
item's tables and to the independent implementation in
``tools/fan_network_tables.py``."""

import importlib.util
import itertools
from pathlib import Path

import pytest

from twinkit import fannetwork as fn
from twinkit.testing import assert_engine_is_pure

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "fan_network_tables", ROOT / "tools" / "fan_network_tables.py")
tables = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tables)

SLED = fn.design_wall([[0, 1], [2, 3]])
XR7620 = fn.design_wall([[0, 1, 2], [3, 4, 5]])
ENGINE_SLED = fn.design_wall([[0, 1], [2, 3]], [0.65, 0.35])


def one_dead(wall, state, index=0):
    states = [fn.LIVE] * wall.fan_count
    states[index] = state
    return states


def test_the_module_is_pure():
    assert_engine_is_pure(fn)


# --- Closed forms -----------------------------------------------------------

@pytest.mark.parametrize("wall", [SLED, XR7620, ENGINE_SLED])
@pytest.mark.parametrize("speed", [0.15, 0.4, 0.73, 1.0])
def test_a_healthy_wall_moves_its_design_flow_at_every_speed(wall, speed):
    """By construction: Q_z = share x n x q_design x s."""
    flows = fn.healthy_flows(wall, speed)
    total = wall.fan_count * speed
    shares = [0.65, 0.35] if wall is ENGINE_SLED else [0.5, 0.5]
    for q, share in zip(flows, shares):
        assert q == pytest.approx(share * total, rel=1e-9)
    assert fn.solve(wall, [fn.LIVE] * wall.fan_count, speed).backflow == 0


def test_the_design_point_sits_on_the_fan_curve():
    # alpha 1.7: shut-off pressure 1 / (1 - 1/1.7^2), free delivery 1.7.
    assert SLED.p0 == pytest.approx(1.0 / (1.0 - 1.0 / 1.7 ** 2))
    assert fn.fan_flow(SLED, 1.0, 1.0) == pytest.approx(1.0)
    assert fn.fan_flow(SLED, 0.0, 1.0) == pytest.approx(1.7)
    assert fn.fan_flow(SLED, SLED.p0, 1.0) == 0.0
    # Fan laws: flow with speed, pressure with its square.
    assert fn.fan_flow(SLED, 0.25, 0.5) == pytest.approx(0.5)


def test_flows_scale_with_a_common_speed():
    states = one_dead(SLED, fn.STOPPED)
    full = fn.solve(SLED, states, 1.0)
    half = fn.solve(SLED, states, 0.5)
    for a, b in zip(full.zone_flows, half.zone_flows):
        assert b == pytest.approx(a / 2, rel=1e-9)
    assert half.backflow == pytest.approx(full.backflow / 2, rel=1e-9)


def test_one_fan_one_duct_by_hand():
    """A single fan against inlet and duct in series, solved on paper:
    P0 (1 - q^2 / a^2) = (k_in + k_z) q^2."""
    wall = fn.design_wall([[0]], alpha=1.5, inlet_split=0.3)
    assert fn.solve(wall, [fn.LIVE]).zone_flows[0] == pytest.approx(1.0, rel=1e-9)
    # Double the inlet resistance: q^2 = P0 / (P0 / a^2 + 2 k_in + k_z).
    q = (wall.p0 / (wall.p0 / wall.q_free ** 2 + 2 * wall.inlet_k
                    + wall.zones[0].duct_k)) ** 0.5
    assert fn.solve(wall, [fn.LIVE], 1.0, 2.0).zone_flows[0] == pytest.approx(q, rel=1e-9)


# --- Mass balance and the two solvers ---------------------------------------

ALL_STATES = [fn.LIVE, fn.FLAP, fn.STOPPED, fn.EMPTY, fn.BLANK]


@pytest.mark.parametrize("wall", [SLED, ENGINE_SLED])
def test_mass_balance_closes_on_every_combination_of_states(wall):
    for states in itertools.product(ALL_STATES, repeat=wall.fan_count):
        s = fn.solve(wall, states)
        assert s.residual < 1e-9, states
        # What the inlet lets in is what the ducts carry.
        assert s.p_plenum == pytest.approx(-wall.inlet_k * s.total * abs(s.total), abs=1e-12)
        # Per duct: live fans in, duct flow and dead-fan return out.
        for zone, q, back in zip(wall.zones, s.zone_flows, s.backflows):
            live = sum(s.fan_flows[i] for i in zone.fans if states[i] == fn.LIVE)
            assert live == pytest.approx(q + back, abs=1e-9)


def test_newton_and_bisection_agree():
    for wall in (SLED, XR7620, ENGINE_SLED):
        for state in (fn.FLAP, fn.STOPPED, fn.EMPTY, fn.BLANK):
            for speeds in (1.0, 0.4, [1.0, 1.0] + [0.5] * (wall.fan_count - 2)):
                states = one_dead(wall, state)
                a = fn.solve(wall, states, speeds)
                b = fn.solve_bisection(wall, states, speeds)
                assert a.method == "newton"
                for x, y in zip(a.zone_flows, b.zone_flows):
                    assert x == pytest.approx(y, abs=1e-9)


def test_the_fallback_takes_over_when_newton_is_refused(monkeypatch):
    monkeypatch.setattr(fn, "_newton", lambda *a, **k: None)
    s = fn.solve(SLED, one_dead(SLED, fn.STOPPED))
    assert s.method == "bisection" and s.residual < 1e-9
    assert s.zone_flows[0] / 2 == pytest.approx(0.427, abs=1e-3)


def test_a_zone_with_no_live_fan_carries_air_backwards():
    s = fn.solve(SLED, [fn.STOPPED, fn.STOPPED, fn.LIVE, fn.LIVE])
    assert s.zone_flows[0] < 0 < s.zone_flows[1]
    assert s.residual < 1e-9 and s.total > 0


def test_no_fan_turning_moves_no_air():
    for states, speed in (([fn.STOPPED] * 4, 1.0), ([fn.LIVE] * 4, 0.0)):
        s = fn.solve(SLED, states, speed)
        assert s.total == 0 and s.method == "closed"


# --- The catalog item's tables ----------------------------------------------

#: DCI-298's summary table: (near %, far %, total %), every live fan at full
#: speed, as a share of the same zone's airflow with every fan healthy.
SPEC_TABLE = {
    ("sled", fn.FLAP): (61, 107, 84),
    ("sled", fn.STOPPED): (43, 110, 76),
    ("sled", fn.EMPTY): (28, 112, 70),
    ("xr7620", fn.FLAP): (77, 104, 91),
    ("xr7620", fn.STOPPED): (64, 106, 85),
    ("xr7620", fn.EMPTY): (53, 108, 81),
}
#: Its recovery limits, zone's own fans to full speed: sled then XR7620.
SPEC_LIMITS = {
    ("sled", fn.STOPPED): 52, ("sled", fn.FLAP): 66, ("sled", fn.EMPTY): 42,
    ("xr7620", fn.STOPPED): 70, ("xr7620", fn.FLAP): 81, ("xr7620", fn.EMPTY): 61,
}
WALLS = {"sled": SLED, "xr7620": XR7620}


@pytest.mark.parametrize("key", sorted(SPEC_TABLE))
def test_the_six_row_share_table_reproduces_within_a_point(key):
    wall = WALLS[key[0]]
    states = one_dead(wall, key[1])
    near, far = fn.zone_shares(wall, states)
    total = fn.solve(wall, states).total / wall.fan_count
    for got, want in zip((near, far, total), SPEC_TABLE[key]):
        assert 100 * got == pytest.approx(want, abs=1.0)


@pytest.mark.parametrize("key", sorted(SPEC_LIMITS))
def test_the_recovery_limits_reproduce_within_a_point(key):
    wall = WALLS[key[0]]
    limit = fn.recovery_limit(wall, one_dead(wall, key[1]), 0)
    assert 100 * limit == pytest.approx(SPEC_LIMITS[key], abs=1.0)


def test_raising_every_fan_recovers_less_than_raising_the_zones_own():
    """With all fans raised together the limit is the share itself."""
    for wall in (SLED, XR7620):
        for state in (fn.FLAP, fn.STOPPED, fn.EMPTY):
            states = one_dead(wall, state)
            both = fn.recovery_limit(wall, states, 0, zone_only=False)
            assert both == pytest.approx(fn.zone_shares(wall, states)[0], abs=1e-6)
            assert both < fn.recovery_limit(wall, states, 0)


def test_the_total_hides_what_the_near_zone_loses():
    near, far = fn.zone_shares(SLED, one_dead(SLED, fn.STOPPED))
    total = fn.solve(SLED, one_dead(SLED, fn.STOPPED)).total / 4
    assert total > 0.75 > 0.5 > near and far > 1.0


def test_an_empty_slot_is_always_worse_than_a_stopped_rotor():
    for wall in (SLED, XR7620, ENGINE_SLED):
        for index in range(wall.fan_count):
            zone = next(i for i, z in enumerate(wall.zones) if index in z.fans)
            share = {st: fn.zone_shares(wall, one_dead(wall, st, index))[zone]
                     for st in (fn.EMPTY, fn.STOPPED, fn.FLAP, fn.BLANK)}
            assert share[fn.EMPTY] < share[fn.STOPPED] < share[fn.FLAP] < share[fn.BLANK] < 1


def test_the_near_zone_gains_as_the_reverse_loss_grows():
    # At the leaky end the duct behind the dead fan runs backwards.
    last = -1.0
    for k in (0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 1e3, 1e6):
        wall = fn.design_wall([[0, 1], [2, 3]], dead_k={fn.STOPPED: k})
        near = fn.zone_shares(wall, one_dead(wall, fn.STOPPED))[0]
        assert near > last
        last = near
    # In the limit the dead fan is a blank.
    assert last == pytest.approx(fn.zone_shares(SLED, one_dead(SLED, fn.BLANK))[0], abs=1e-3)


def test_a_blank_is_the_healthy_wall_with_one_fan_fewer():
    """Three fans on the same ducts: the blanked zone's one fan against the
    other zone's two, no reverse path anywhere."""
    s = fn.solve(SLED, one_dead(SLED, fn.BLANK))
    assert s.backflow == 0 and s.fan_flows[0] == 0
    assert s.zone_flows[0] == pytest.approx(s.fan_flows[1])


# --- Fouling ----------------------------------------------------------------

@pytest.mark.parametrize("fraction", [0.99, 0.9, 0.7, 0.5])
def test_the_inlet_scale_gives_the_asked_share_of_the_clean_air(fraction):
    for wall in (SLED, ENGINE_SLED, XR7620):
        scale = fn.inlet_scale_for_total(wall, fraction)
        assert scale > 1
        got = sum(fn.healthy_flows(wall, 1.0, scale)) / wall.fan_count
        assert got == pytest.approx(fraction, rel=1e-8)
    # Symmetric zones have a closed form: m = 2 P0 (1/f^2 - 1/alpha^2) - 1.
    closed = 2 * SLED.p0 * (1 / fraction ** 2 - 1 / 1.7 ** 2) - 1
    assert fn.inlet_scale_for_total(SLED, fraction) == pytest.approx(closed, rel=1e-8)


# --- Refusals ---------------------------------------------------------------

def test_bad_walls_and_states_are_refused():
    with pytest.raises(ValueError):
        fn.design_wall([[0, 1], [3]])              # a fan index missing
    with pytest.raises(ValueError):
        fn.design_wall([[0, 1], [2, 3]], alpha=1.0)
    with pytest.raises(ValueError):
        fn.design_wall([[0, 1, 2], [3]], [0.65, 0.35])  # no pressure left for the duct
    with pytest.raises(ValueError):
        fn.solve(SLED, [fn.LIVE] * 3)
    with pytest.raises(ValueError):
        fn.solve(SLED, [fn.LIVE] * 3 + ["windmilling"])


# --- The independent implementation -----------------------------------------

CASES = [
    (name, n, zones, shares, state, index, speed)
    for name, n, zones, shares in (*tables.SPEC_CHASSIS, tables.ENGINE_SLED)
    for state in ("flap", "stopped", "empty", "blank")
    for index in (0, n - 1)
    for speed in (1.0, 0.55)
]


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c[0]}-{c[4]}-{c[5]}-{c[6]}")
def test_the_two_implementations_agree(case):
    _, n, zones, shares, state, index, speed = case
    wall = fn.design_wall([list(range(a, b)) for a, b in zones], shares)
    states = [fn.LIVE] * n
    states[index] = state
    mine = fn.solve(wall, states, speed)
    theirs = tables.Chassis(n, zones, shares).solve(list(states), speed)
    for a, b in zip(mine.zone_flows, theirs[0]):
        assert a == pytest.approx(b, abs=1e-8)
    for a, b in zip(mine.backflows, theirs[1]):
        assert a == pytest.approx(b, abs=1e-8)
    assert mine.p_plenum == pytest.approx(theirs[2], abs=1e-8)


def test_the_two_implementations_agree_on_zone_only_speed_ups_and_limits():
    for name, n, zones, shares in tables.SPEC_CHASSIS:
        wall = fn.design_wall([list(range(a, b)) for a, b in zones], shares)
        c = tables.Chassis(n, zones, shares)
        for state in ("flap", "stopped", "empty"):
            states = [state] + [fn.LIVE] * (n - 1)
            speeds = [1.0 if i < zones[0][1] else 0.6 for i in range(n)]
            a = fn.solve(wall, states, speeds).zone_flows
            b = c.solve(list(states), speeds)[0]
            assert a == pytest.approx(b, abs=1e-8)
            assert fn.recovery_limit(wall, states, 0) == pytest.approx(
                c.recovery_limit(list(states), 0), abs=1e-6)


def test_the_two_implementations_agree_across_the_sweep():
    """alpha from 1.4 to 2.0 and the reverse loss over a decade."""
    for alpha in (1.4, 1.7, 2.0):
        for mult in (10 ** -0.5, 10 ** 0.5):
            k = {m: v * mult for m, v in tables.K_DEAD.items()}
            wall = fn.design_wall([[0, 1], [2, 3]], alpha=alpha, dead_k=k)
            c = tables.Chassis(4, ((0, 2), (2, 4)), (0.5, 0.5), alpha=alpha, k_dead=k)
            for state in ("flap", "stopped", "empty"):
                states = [state, fn.LIVE, fn.LIVE, fn.LIVE]
                assert fn.zone_shares(wall, states) == pytest.approx(
                    c.shares(list(states)), abs=1e-8)


def test_the_lesson_survives_the_sweep_and_the_percentages_do_not():
    nears = []
    for alpha in (1.4, 1.55, 1.7, 1.85, 2.0):
        for mult in (10 ** -0.5, 1.0, 10 ** 0.5):
            wall = fn.design_wall([[0, 1], [2, 3]], alpha=alpha,
                                  dead_k={fn.STOPPED: mult})
            states = one_dead(wall, fn.STOPPED)
            near, far = fn.zone_shares(wall, states)
            total = fn.solve(wall, states).total / 4
            assert near < total < far
            nears.append(near)
    assert min(nears) < 0.25 and max(nears) > 0.55
