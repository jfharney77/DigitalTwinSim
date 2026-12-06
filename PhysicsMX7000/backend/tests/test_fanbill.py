"""The fan bill (DCI-054): who pays for the shared fan watts.

The spec's worked table, the airport game's closed form against the Shapley
definition computed the long way, and the books balancing on every tick of
every preset.
"""

from __future__ import annotations

import ast
import itertools
import math
import pathlib
import random

import pytest

from app import fanbill
from app.constants import value as C
from app.engine import DT, SLED_COUNT, compute_sled_power, simulate
from app.fanbill import (
    airport_shapley,
    fan_power,
    scale_to,
    split_by_power,
    standalone_need,
)
from app.models import Scenario, SimEvent, SledConfig, SledLoad
from app.presets import (
    CONFIG_PRESETS,
    EIGHT_COMPUTE,
    FULL,
    GUIDED_SCENARIOS,
    STEADY,
    WORKLOAD_PRESETS,
)


def F(rpm: float) -> float:
    """The fan wall's cost at a speed, all nine fans alive."""
    return fan_power(rpm, int(C("fan_count")), C("fan_pmax_w"))


M_SLOT_FULL = (
    C("fan_cfm") * C("fan_count") * C("cfm_to_m3s") * C("air_density") / SLED_COUNT
)

# The spec's worked case: 250 W sockets, 16 DIMMs at 50 % memory, the
# default two local drives at 20 % storage, inlet 25 °C. (The spec's table
# does not state the storage dial; 20 % with two drives is the setting that
# reproduces all of its numbers.)
SLED = SledConfig(kind="compute", cpu_tdp_w=250, dimms=16, drives=2)
INLET = 25.0


def load(cpu: int) -> SledLoad:
    return SledLoad(cpu_pct=cpu, mem_pct=50, storage_pct=20)


def need_and_power(cpu: int) -> tuple[float, float]:
    w = compute_sled_power(SLED, load(cpu), 1.0)
    idle = C("cpu_idle_fraction") * SLED.cpu_tdp_w
    per_socket = idle + (SLED.cpu_tdp_w - idle) * (cpu / 100.0) ** C("cpu_util_exponent")
    d = standalone_need(
        "compute", w, per_socket * C("sled_r_th"), INLET,
        target_c=C("sled_target_c"), air_cp=C("air_cp"),
        slot_mass_flow_full=M_SLOT_FULL, floor_pct=C("fan_floor_pct"),
    )
    return d, w


# (cpu dials, need of the busiest, fan W, Shapley busy, Shapley quiet,
#  by-power busy, by-power quiet), from DCI-054's table.
TABLE = [
    ([100] + [30] * 7, 92.0, 315.7, 312.9, 0.4, 80.6, 33.6),
    ([100, 100] + [30] * 6, 92.0, 315.7, 156.6, 0.4, 70.1, 29.3),
    ([70] + [30] * 7, 36.6, 19.8, 17.0, 0.4, 3.9, 2.3),
]


@pytest.mark.parametrize("row", TABLE, ids=["one-busy", "two-busy", "one-at-70"])
def test_the_specs_worked_table_reproduces(row):
    dials, need, fan_w, busy, quiet, p_busy, p_quiet = row
    pairs = [need_and_power(c) for c in dials]
    needs = [d for d, _ in pairs]
    powers = [w for _, w in pairs]
    total = F(max(needs))
    shares = airport_shapley(needs, F)
    by_power = split_by_power(total, powers)

    assert needs[0] == pytest.approx(need, abs=0.1)
    assert needs[-1] == C("fan_floor_pct")          # a 30 % sled sits on the floor
    assert total == pytest.approx(fan_w, abs=0.1)
    assert shares[0] == pytest.approx(busy, abs=0.1)
    assert shares[-1] == pytest.approx(quiet, abs=0.1)
    assert by_power[0] == pytest.approx(p_busy, abs=0.1)
    assert by_power[-1] == pytest.approx(p_quiet, abs=0.1)
    assert sum(shares) == pytest.approx(total, abs=1e-9)
    assert sum(by_power) == pytest.approx(total, abs=1e-9)


def test_a_second_busy_sled_adds_no_fan_watts_and_halves_the_bill():
    one = [need_and_power(c)[0] for c in [100] + [30] * 7]
    two = [need_and_power(c)[0] for c in [100, 100] + [30] * 6]
    assert F(max(one)) == F(max(two))
    s1, s2 = airport_shapley(one, F), airport_shapley(two, F)
    assert s2[0] == s2[1] < s1[0]
    # The quiet sleds' share does not move: the floor cost split eight ways.
    assert s1[-1] == pytest.approx(s2[-1], abs=1e-12)
    assert s1[-1] == pytest.approx(F(C("fan_floor_pct")) / 8, abs=1e-12)


def test_the_need_is_the_speed_at_which_the_engine_settles():
    """The inversion checked against the forward model: run the spec's first
    row to steady state and the controller parks at the busy sled's need,
    drawing the fan watts the airport game priced."""
    dials = [100] + [30] * 7
    trace, _, _ = simulate(Scenario(
        config={"sleds": [SLED.model_dump()] * 8},
        workload={"loads": [load(c).model_dump() for c in dials]},
        environment={"inlet_c": INLET},
        duration_s=1800,
    ))
    last = trace[-1]
    need = need_and_power(100)[0]
    assert last.fan_rpm_pct == pytest.approx(need, abs=0.2)
    assert last.fan_power_w == pytest.approx(F(need), abs=2.0)
    assert last.sled_fan_need_pct[0] == pytest.approx(need, abs=0.1)
    assert last.sled_temp_c[0] == pytest.approx(C("sled_target_c"), abs=0.1)


def test_need_by_hand():
    """An independent hand calculation, no engine helpers. A 500 W sled with
    100 W per socket at 25 °C inlet: budget = 78 - 25 - 100 x 0.15 = 38 K;
    m = 500 / (1005 x 38) = 0.013092 kg/s; one slot at full speed gets
    9 x 65 CFM x 0.000472 x 1.2 / 8 = 0.041418 kg/s; need = 31.6 %."""
    d = standalone_need(
        "compute", 500.0, 100 * 0.15, 25.0,
        target_c=78.0, air_cp=1005.0,
        slot_mass_flow_full=9 * 65 * 0.000472 * 1.2 / 8, floor_pct=20.0,
    )
    assert d == pytest.approx(31.61, abs=0.01)


def test_need_limits():
    kw = dict(target_c=78.0, air_cp=1005.0, slot_mass_flow_full=0.0414, floor_pct=20.0)
    assert standalone_need("empty", 0.0, 0.0, 25.0, **kw) is None
    # No power: the floor.
    assert standalone_need("compute", 0.0, 0.0, 25.0, **kw) == 20.0
    # No budget (junction rise alone passes the target): flat out.
    assert standalone_need("compute", 300.0, 60.0, 25.0, **kw) == 100.0
    assert standalone_need("compute", 300.0, 10.0, 78.0, **kw) == 100.0
    # More power than full airflow can carry: capped at 100.
    assert standalone_need("compute", 5000.0, 10.0, 25.0, **kw) == 100.0
    # Rising in power and in inlet temperature.
    a = standalone_need("compute", 600.0, 20.0, 25.0, **kw)
    b = standalone_need("compute", 700.0, 20.0, 25.0, **kw)
    c = standalone_need("compute", 600.0, 20.0, 35.0, **kw)
    assert a < b and a < c


# --- The closed form against the definition ---------------------------------

def shapley_by_orderings(needs: list[float]) -> list[float]:
    """The definition, literally: average each player's marginal cost over
    every order of arrival."""
    k = len(needs)
    out = [0.0] * k
    for order in itertools.permutations(range(k)):
        top = 0.0
        for i in order:
            new = max(top, needs[i])
            out[i] += F(new) - F(top)
            top = new
    return [x / math.factorial(k) for x in out]


def shapley_by_subsets(needs: list[float]) -> list[float]:
    """The same value by the subset formula: each coalition S not holding i
    weighs |S|! (k-|S|-1)! / k!, which is the fraction of orderings in which
    exactly S arrives before i."""
    k = len(needs)
    out = [0.0] * k
    for i in range(k):
        others = [j for j in range(k) if j != i]
        for size in range(k):
            weight = math.factorial(size) * math.factorial(k - size - 1) / math.factorial(k)
            for S in itertools.combinations(others, size):
                top = max((needs[j] for j in S), default=0.0)
                out[i] += weight * (F(max(top, needs[i])) - F(top))
    return out


def seeded_needs(rng: random.Random, k: int) -> list[float]:
    """Needs in the engine's range, with ties and floor-sitters on purpose."""
    pool = [20.0, 20.0, 100.0, round(rng.uniform(20, 100), 1)]
    return [rng.choice(pool) if rng.random() < 0.35 else rng.uniform(20, 100)
            for _ in range(k)]


def test_closed_form_equals_the_subset_formula_for_200_seeded_eight_sled_vectors():
    rng = random.Random(54)
    for _ in range(200):
        needs = seeded_needs(rng, 8)
        closed = airport_shapley(needs, F)
        brute = shapley_by_subsets(needs)
        for a, b in zip(closed, brute):
            assert a == pytest.approx(b, abs=1e-8), needs


def test_closed_form_equals_every_ordering_for_200_seeded_six_sled_vectors():
    """All k! orderings, the definition with nothing folded: 720 orders at
    six sleds. (Eight sleds is 40,320 orders a vector; the test below does
    that for a handful.)"""
    rng = random.Random(1973)
    for _ in range(200):
        needs = seeded_needs(rng, 6)
        closed = airport_shapley(needs, F)
        brute = shapley_by_orderings(needs)
        for a, b in zip(closed, brute):
            assert a == pytest.approx(b, abs=1e-8), needs


def test_closed_form_equals_all_40320_orderings_at_eight_sleds():
    rng = random.Random(8)
    for _ in range(4):
        needs = seeded_needs(rng, 8)
        closed = airport_shapley(needs, F)
        brute = shapley_by_orderings(needs)
        for a, b in zip(closed, brute):
            assert a == pytest.approx(b, abs=1e-8), needs


def test_the_two_brute_forces_agree_with_each_other():
    rng = random.Random(3)
    needs = seeded_needs(rng, 5)
    for a, b in zip(shapley_by_orderings(needs), shapley_by_subsets(needs)):
        assert a == pytest.approx(b, abs=1e-9)


def test_properties_of_the_split():
    rng = random.Random(7)
    floor = C("fan_floor_pct")
    for _ in range(200):
        k = rng.randint(1, 8)
        needs: list = seeded_needs(rng, k) + [None] * (8 - k)
        rng.shuffle(needs)
        shares = airport_shapley(needs, F)
        live = [d for d in needs if d is not None]
        # Budget balance.
        assert sum(shares) == pytest.approx(F(max(live)), abs=1e-9)
        for d, s in zip(needs, shares):
            if d is None:
                assert s == 0.0                       # empty bays never pay
            elif d == floor:
                # A sled at the floor never pays more than its equal part
                # of the floor cost.
                assert s <= F(floor) / k + 1e-12
        # Equal needs pay equally; a larger need never pays less.
        for i in range(8):
            for j in range(8):
                if needs[i] is None or needs[j] is None:
                    continue
                if needs[i] == needs[j]:
                    assert shares[i] == pytest.approx(shares[j], abs=1e-12)
                if needs[i] > needs[j]:
                    assert shares[i] >= shares[j]
        # Raising one sled's need never lowers its own share.
        i = next(n for n, d in enumerate(needs) if d is not None)
        raised = list(needs)
        raised[i] = min(100.0, needs[i] + rng.uniform(0, 30))
        assert airport_shapley(raised, F)[i] >= shares[i] - 1e-12


def test_one_sled_alone_pays_everything_and_scaling_keeps_the_books():
    assert airport_shapley([None, 60.0, None], F) == [0.0, F(60.0), 0.0]
    assert airport_shapley([], F) == []
    assert scale_to(10.0, [1.0, 3.0]) == [2.5, 7.5]
    assert scale_to(10.0, [0.0, 0.0]) == [0.0, 0.0]
    assert split_by_power(12.0, [100.0, 0.0, 200.0]) == [4.0, 0.0, 8.0]


# --- The trace ----------------------------------------------------------------

def every_preset_scenario() -> list[tuple[str, Scenario]]:
    out = [("default", Scenario(config=EIGHT_COMPUTE, workload=STEADY))]
    out += [(g.id, g.scenario) for g in GUIDED_SCENARIOS]
    for c in CONFIG_PRESETS:
        for w in WORKLOAD_PRESETS:
            out.append((f"{c.id}+{w.id}", Scenario(config=c.config, workload=w.workload)))
    return out


@pytest.mark.parametrize(
    "scenario", [s for _, s in every_preset_scenario()],
    ids=[n for n, _ in every_preset_scenario()],
)
def test_the_bill_sums_to_the_fan_watts_on_every_tick_of_every_preset(scenario):
    trace, _, summary = simulate(scenario)
    kinds = [s.kind for s in scenario.config.sleds]
    fan_wh = 0.0
    for s in trace:
        for bill in (s.sled_fan_bill_w, s.sled_fan_bill_by_power_w):
            assert sum(bill) == pytest.approx(s.fan_power_w, abs=0.1), s.t
            assert all(b >= 0 for b in bill)
            assert all(bill[i] == 0 for i, k in enumerate(kinds) if k == "empty")
        fan_wh += s.fan_power_w * DT / 3600.0
    # The run's energy bill closes too (fan_power_w is rounded to 0.1 W a
    # tick, so allow that much per tick).
    tol = 0.05 * len(trace) * DT / 3600.0 + 0.01
    assert sum(summary.fan_bill_wh) == pytest.approx(fan_wh, abs=tol)
    assert sum(summary.fan_bill_by_power_wh) == pytest.approx(fan_wh, abs=tol)


def test_the_noisy_neighbours_bill_preset_lands_on_the_table_row():
    g = next(x for x in GUIDED_SCENARIOS if x.id == "fan-bill")
    assert g.title == "The noisy neighbour's bill"
    trace, _, summary = simulate(g.scenario)
    # Before the second sled gets busy: the table's first row.
    row1 = next(s for s in trace if s.t == 599)
    assert row1.hottest_slot == 1
    assert row1.fan_power_w == pytest.approx(315.7, abs=0.5)
    assert row1.sled_fan_bill_w[0] == pytest.approx(312.9, abs=0.5)
    assert row1.sled_fan_bill_by_power_w[0] == pytest.approx(80.6, abs=0.2)
    for i in range(1, 8):
        assert row1.sled_fan_bill_w[i] == pytest.approx(0.4, abs=0.05)
        assert row1.sled_fan_bill_by_power_w[i] == pytest.approx(33.6, abs=0.1)
    # After: the second row. Same fan watts, the bill split two ways.
    row2 = trace[-1]
    assert row2.fan_power_w == pytest.approx(row1.fan_power_w, abs=0.5)
    assert row2.sled_fan_bill_w[0] == pytest.approx(156.6, abs=0.5)
    assert row2.sled_fan_bill_w[1] == pytest.approx(156.6, abs=0.5)
    assert row2.sled_fan_bill_by_power_w[0] == pytest.approx(70.1, abs=0.2)
    for i in range(2, 8):
        assert row2.sled_fan_bill_w[i] == pytest.approx(0.4, abs=0.05)
        assert row2.sled_fan_bill_by_power_w[i] == pytest.approx(29.3, abs=0.1)
    # Over the run the two busy sleds carry nearly all the fan energy
    # under the Shapley bill, and well under half of it by power.
    total = sum(summary.fan_bill_wh)
    assert summary.fan_bill_wh[0] + summary.fan_bill_wh[1] > 0.95 * total
    assert summary.fan_bill_wh[0] > summary.fan_bill_wh[1]
    by_power = summary.fan_bill_by_power_wh
    assert by_power[0] + by_power[1] < 0.5 * sum(by_power)


def test_a_dead_fan_changes_the_needs_not_the_rule():
    """With a fan dead, each sled needs a higher speed from the survivors,
    and the bill still sums to what the survivors draw."""
    base = Scenario(config=EIGHT_COMPUTE, workload=FULL, duration_s=600)
    dead = Scenario(
        config=EIGHT_COMPUTE, workload=FULL, duration_s=600,
        events=[SimEvent(at_s=0, action="kill-fan", index=0)],
    )
    a = simulate(base)[0][-1]
    b = simulate(dead)[0][-1]
    assert b.sled_fan_need_pct[0] > a.sled_fan_need_pct[0]
    assert sum(b.sled_fan_bill_w) == pytest.approx(b.fan_power_w, abs=0.1)


def test_fanbill_is_pure():
    """Same rule as the engine: no I/O, no clock, no randomness. The module
    imports nothing but typing."""
    tree = ast.parse(pathlib.Path(fanbill.__file__).read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module)
    assert imported <= {"__future__", "typing"}
