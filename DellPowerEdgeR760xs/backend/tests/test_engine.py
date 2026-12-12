"""Trace invariants, and the spec's six builds pinned to Dell's numbers."""

from __future__ import annotations

import itertools

import pytest

from app import engine
from app.anatomy import ANATOMY
from app.engine import BUILDS, evaluate, limit_of, simulate
from app.rules import CONFIGS, CPUS, DIMMS, Build, parts_of
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

PHASES = ["big-disks", "cage-swapped", "gpu-sets-it", "nothing-binds", "boot-card", "gpu-refused"]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)
STORY = dict(BUILDS)

EXPECTED = [
    ("big-disks", 30, {"Xeon 6548Y+ (5th gen)", "96 GB RDIMM 5200"}),
    ("cage-swapped", 35, {"Xeon 6548Y+ (5th gen)"}),
    ("gpu-sets-it", 30, {"NVIDIA A2 GPU"}),
    ("nothing-binds", 45, {"Xeon 4514Y (5th gen)", "32 GB RDIMM 5200"}),
    ("boot-card", 35, {"BOSS-N1 boot card"}),
    ("gpu-refused", None, set()),
]


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)


def test_deterministic():
    assert_deterministic(simulate)


def test_engine_is_pure():
    assert_engine_is_pure(engine)


def test_two_steps_per_build_in_order():
    assert [s.phase for s in simulate()] == [p for p in PHASES for _ in (0, 1)]


@pytest.mark.parametrize("phase,limit,limiting", EXPECTED)
def test_the_six_builds(phase, limit, limiting):
    v = evaluate(STORY[phase])
    assert v.limit_c == limit
    assert set(v.limiting) == limiting


def test_nothing_in_particular_sets_build_four():
    v = evaluate(STORY["nothing-binds"])
    assert v.every_part_ties and v.ashrae_class == "A4"


def test_build_six_names_the_a2_row():
    v = evaluate(STORY["gpu-refused"])
    assert v.refused_by == "NVIDIA A2 GPU" and v.ashrae_class == ""


def test_acceptance_changes():
    assert limit_of(STORY["boot-card"]._replace(boss=False)) == 45
    assert limit_of(STORY["big-disks"]._replace(config="16x25", dimm="64-5200")) == 35


def test_a_tied_part_alone_does_not_move_the_limit():
    b = STORY["big-disks"]
    assert limit_of(b._replace(dimm="64-5200")) == 30
    assert limit_of(b._replace(boss=False)) == 30


def test_one_psu_keeps_a_45_degree_build_at_35():
    v = evaluate(Build(psus=1))
    assert v.limit_c == 35 and v.class_binds and v.limiting == ["a single PSU (two are required, redundant)"]


def test_best_change_raises_the_limit_and_is_the_highest():
    for _, b in BUILDS:
        v = evaluate(b)
        tried = [c.limit_c for c in v.changes if c.limit_c is not None]
        if v.best_change:
            assert v.best_change_c == max(tried)
            assert v.limit_c is None or v.best_change_c > v.limit_c
        else:
            assert all(c <= v.limit_c for c in tried)


def test_limit_is_the_minimum_cell_capped_by_the_class():
    """Exhaustive: the Matrix answer equals min(cells) capped at the class's maximum."""
    for cpu, dimm, cfg, boss, gpus, psus in itertools.product(
        [r.id for r in CPUS], [r.id for r in DIMMS], [c.id for c in CONFIGS], (False, True), (0, 1, 2), (1, 2)
    ):
        b = Build(cpu, dimm, cfg, boss, gpus, psus)
        col = [c.id for c in CONFIGS].index(cfg)
        cells = [row.cells[col] for _, row in parts_of(b)]
        v = evaluate(b)
        if None in cells:
            assert v.limit_c is None
            continue
        cap = 35 if v.exclusions else 45
        assert v.limit_c == min(min(cells), cap), b
        assert v.limit_c <= 35 or not v.exclusions
