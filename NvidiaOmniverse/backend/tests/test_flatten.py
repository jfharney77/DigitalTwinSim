"""Flattening and the ``flattened-handoff`` scenario (app/flatten.py, TI-075).

A flat copy agrees with the layered stage on the day it is made and cannot
follow it afterwards. ``tests/test_usd_parity.py`` compares ``flatten`` with
OpenUSD's own where that package is installed.
"""

from __future__ import annotations

import random

from fastapi.testclient import TestClient

import app.flatten as module
from app.anatomy import ANATOMY
from app.engine import (
    ASSET,
    LAYOUT,
    LAYOUT_TOOL,
    MASS_ATTR,
    ROOT,
    SIM,
    WATCHED_ATTR,
    WATCHED_PRIM,
    digests,
    resolve,
    simulate,
    stage_prims,
)
from app.flatten import (
    FLAT,
    FLATTEN_ID,
    FLATTENED,
    PHASE_ORDER,
    flatten,
    opinions_discarded,
    simulate_flattened,
    states_on_disk,
)
from app.leveling import resolve as leveled
from app.main import app
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

from .random_stacks import ATTRS, random_disk

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)


def _layered(disk):
    return {lid: layer for lid, layer in disk.items() if lid != FLAT}


def _assert_flat_agrees(disk, muted, unloaded, names, label):
    flat = {FLAT: flatten(disk, ROOT, muted, unloaded)}
    paths = stage_prims(disk, ROOT, muted, unloaded)
    assert stage_prims(flat, FLAT, frozenset()) == paths, label
    for path in paths:
        for name in names:
            assert resolve(flat, FLAT, path, name) == resolve(
                disk, ROOT, path, name, muted, unloaded
            ), (label, path, name)


def test_trace_invariants():
    assert_trace_invariants(simulate_flattened(), PROFILE)


def test_deterministic_and_pure():
    assert_deterministic(simulate_flattened)
    assert_engine_is_pure(module)


def test_the_first_step_is_the_main_trace_at_resolve():
    first = simulate_flattened()[0].model_dump()
    happy = next(s for s in simulate() if s.phase == "resolve").model_dump()
    for key, value in happy.items():
        if key not in ("step", "label", "description"):
            assert first[key] == value, key


def test_before_any_edit_the_flat_stage_agrees_on_every_attribute():
    _, disk, _, _, muted = states_on_disk()[1]
    disk = _layered(disk)
    names = {n for layer in disk.values() for s in layer.prims for n, _ in s.attrs}
    _assert_flat_agrees(disk, muted, frozenset(), names, "handoff")
    flat = flatten(disk, ROOT, muted)
    assert not flat.sublayers
    assert all(not (s.references or s.payloads or s.variant_sets) for s in flat.prims)


def test_flatten_agrees_with_the_stage_on_random_stacks():
    rng = random.Random(75)
    for seed in range(400):
        muted = frozenset(x for x in (SIM, LAYOUT) if rng.random() < 0.2)
        unloaded = frozenset({"/Cell/Robot"}) if rng.random() < 0.3 else frozenset()
        _assert_flat_agrees(random_disk(seed), muted, unloaded, ATTRS, seed)


def test_after_the_mute_the_speed_differs_and_after_the_update_the_mass():
    trace = simulate_flattened()
    assert [s.composed_max_speed for s in trace] == [0.5, 0.5, 1.5, 1.5]
    assert [s.flat_max_speed for s in trace] == [None, 0.5, 0.5, 0.5]
    assert [s.composed_mass_kg for s in trace] == [250.0, 250.0, 250.0, 262.0]
    assert [s.flat_mass_kg for s in trace] == [None, 250.0, 250.0, 250.0]


def test_opinions_discarded_is_recounted_here():
    """Every file on disk at the handoff is on the stage, and every prim in
    them is composed, so the authored count is a plain count of the files."""
    _, disk, _, _, muted = states_on_disk()[1]
    disk = _layered(disk)
    authored = sum(len(s.attrs) for layer in disk.values() for s in layer.prims)
    kept = sum(
        resolve(disk, ROOT, path, name, muted) is not None
        for path in stage_prims(disk, ROOT, muted)
        for name in {n for layer in disk.values() for s in layer.prims for n, _ in s.attrs}
    )
    trace = simulate_flattened()
    assert [s.opinions_discarded for s in trace] == [0] + [authored - kept] * 3
    assert authored - kept == opinions_discarded(disk, ROOT, muted) == 4
    assert [s.flat_values_kept for s in trace] == [0, kept, kept, kept]


def test_a_muted_layers_opinions_are_discarded_too():
    _, disk, _, _, _ = states_on_disk()[1]
    disk = _layered(disk)
    muted = frozenset({SIM})
    # sim.usda's own physics scene leaves the stage, so its value is neither
    # kept nor about a prim on the stage; its two other opinions are lost.
    assert opinions_discarded(disk, ROOT, muted) == 4
    assert resolve({FLAT: flatten(disk, ROOT, muted)}, FLAT, WATCHED_PRIM, WATCHED_ATTR) == 0.5


def test_no_source_layer_changes_by_the_act_of_flattening():
    (_, before, *_), (_, after, ledger, changed, _) = states_on_disk()[:2]
    assert changed == {FLAT}
    assert {k: v for k, v in digests(after).items() if k != FLAT} == digests(before)
    assert after[FLAT].owner == LAYOUT_TOOL
    assert ledger.modified_by_others == 0
    trace = simulate_flattened()
    sums = [{f.layer: f.digest for f in s.files} for s in trace]
    assert sums[1][FLAT] == sums[2][FLAT] == sums[3][FLAT]
    assert all(sums[i][ASSET] == sums[0][ASSET] for i in (1, 2))
    assert [s.source_layers_modified_by_others for s in trace] == [0, 0, 0, 0]
    assert resolve(states_on_disk()[3][1], FLAT, WATCHED_PRIM, MASS_ATTR) == 250.0


def test_the_prose_is_leveled_and_the_last_step_says_when_to_flatten():
    for s in simulate_flattened():
        novice, standard, expert = (leveled(s.description, n) for n in (1, 3, 5))
        assert len({novice, standard, expert}) == 3, s.phase
        assert len(novice) > len(expert), s.phase
    for level in (1, 3, 5):
        assert "frozen" in leveled(simulate_flattened()[-1].description, level)


def test_the_endpoint_serves_the_scenario_and_lists_it():
    client = TestClient(app)
    assert FLATTEN_ID in [s["id"] for s in client.get("/api/scenarios").json()]
    body = client.get(f"/api/compose?scenario={FLATTEN_ID}").json()
    assert body["scenario"]["id"] == FLATTEN_ID and FLATTENED.sources
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    assert body["trace"][3]["flatMassKg"] == 250.0
    assert body["trace"][3]["composedMassKg"] == 262.0
    assert "flatFile" not in client.get("/api/compose").json()["trace"][0]
