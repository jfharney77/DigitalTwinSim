"""Variant sets and payloads (DCI-174): the four behaviours, each read from the
resolver, the closing ledger, and the rules they rest on.

The rules, quoted from the OpenUSD glossary (openusd.org/release/glossary.html)
and the AOUSD USD Core Specification 1.1.0 (core/1.1.0/core_spec.md in
github.com/aousd/specifications-public), both read on 12 December 2026.
"""

from __future__ import annotations

import random
from dataclasses import replace

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import (
    ASSET,
    GEOM,
    LAYOUT,
    REVIEW,
    ROOT,
    SIM,
    PrimSpec,
    VariantSet,
    compose,
    digests,
    opinions_on,
    resolve,
    serialize,
    stage_prims,
    variant_selections,
)
from app.leveling import resolve as at_level
from app.main import app
from app.variants import (
    PHASE_ORDER,
    VARIANTS_ID,
    simulate_variants,
    states_on_disk,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

from .random_stacks import ATTRS, random_disk

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
ROBOT, SPEED = "/Cell/Robot", "factory:maxSpeed"


def _at(phase: str):
    return next(s for s in simulate_variants() if s.phase == phase)


def _files(phase: str):
    for step, disk, _, _, muted, unloaded in states_on_disk():
        if step["phase"] == phase:
            return disk, muted, unloaded
    raise KeyError(phase)


def _speed(phase: str):
    disk, muted, unloaded = _files(phase)
    return resolve(disk, ROOT, ROBOT, SPEED, muted, unloaded)


def test_trace_invariants():
    assert_trace_invariants(simulate_variants(), PROFILE)
    assert_deterministic(simulate_variants)
    import app.variants as module

    assert_engine_is_pure(module, also_ban=("random",))


def test_a_variant_loses_to_a_direct_opinion_in_its_own_layer_stack():
    """Core spec, Strength Ordering: '"local" opinions from a layer stack are
    stronger than all "remote" opinions that are introduced via composition
    arcs authored in that layer stack.'"""
    for phase, speed, arc in (("unmask", 2.0, "reference"), ("variant", 0.25, "variant")):
        disk, muted, unloaded = _files(phase)
        assert variant_selections(disk, ROOT, ROBOT, muted)[(0, "mode")][0] == "collaborative"
        assert resolve(disk, ROOT, ROBOT, SPEED, muted, unloaded) == speed
        assert _at(phase).opinions[0].arc == arc


def test_the_selection_is_an_opinion_resolved_by_strength():
    """Core spec, Computing Variant Selection: 'finding the strongest opinion
    for the variantSelection field', and 'If a variant selection was previously
    decided for a variant set in a layer stack, that selection must be used
    when composing the same variant set in other layer stacks.'"""
    disk, muted, unloaded = _files("unload")
    assert variant_selections(disk, ROOT, ROBOT, muted, unloaded)[(0, "mode")] == (
        "collaborative",
        LAYOUT,
    )
    without = muted | {LAYOUT}
    assert variant_selections(disk, ROOT, ROBOT, without)[(0, "mode")] == ("standard", ASSET)
    assert _speed("deselect") == 2.0
    before, after = _at("unload"), _at("deselect")
    assert [f.digest for f in before.files] == [f.digest for f in after.files]
    assert not any(f.changed for f in after.files)
    # The robot survives: the root layer holds the reference.
    assert ROBOT in stage_prims(disk, ROOT, without)


def test_every_local_opinion_beats_a_variant_that_arrives_by_reference():
    disk, muted, _ = _files("select")
    found = opinions_on(disk, ROOT, ROBOT, SPEED, muted)
    assert [(lid, arc, v) for lid, _, arc, v in found] == [
        (REVIEW, "local", 0.5),
        (SIM, "local", 1.5),
        (ASSET, "reference", 2.0),
        (ASSET, "variant", 0.25),
    ]
    assert found[-1][1] == "/Robot{mode=collaborative}"
    assert resolve(disk, ROOT, ROBOT, SPEED, frozenset({REVIEW, SIM})) == 2.0
    # With the speed only inside variants, 0.25 waits beneath both of them.
    later, _, _ = _files("variant")
    assert resolve(later, ROOT, ROBOT, SPEED) == 0.5
    assert resolve(later, ROOT, ROBOT, SPEED, frozenset({REVIEW, SIM})) == 0.25


def test_a_payload_unloads_prims_and_leaves_the_speed():
    """Glossary, Load / Unload: the client may 'Unload the Payloads and all
    their scene description'. Glossary, Payload: 'Payloads are weaker than
    references'. Core spec, Payloads: when they are not loaded 'all payload
    composition arcs encountered during composition are ignored'."""
    before, after = _at("variant"), _at("unload")
    assert after.composed_max_speed == before.composed_max_speed == 0.25
    assert before.payload_loaded and not after.payload_loaded
    assert before.prims_on_stage - after.prims_on_stage == len(after.payload_prims) == 2
    assert (after.opinions_unloaded, before.opinions_unloaded) == (3, 0)
    # What only the payload said goes with it.
    assert (before.composed_mass_kg, after.composed_mass_kg) == (250.0, None)
    assert [f.digest for f in before.files] == [f.digest for f in after.files]


def test_a_reference_is_stronger_than_a_payload():
    disk, _, _ = _files("stock")
    spec = disk[ASSET].prims[0]
    disk = {**disk, ASSET: replace(disk[ASSET], prims=(
        replace(spec, attrs=spec.attrs + (("physics:mass", 1.0),)), *disk[ASSET].prims[1:]
    ))}
    assert resolve(disk, ROOT, ROBOT, "physics:mass") == 1.0


def test_the_ledger_closes_on_every_step():
    for s in simulate_variants():
        assert s.opinions_authored == (
            s.values_resolved
            + s.opinions_shadowed
            + s.opinions_ignored
            + s.opinions_unselected
            + s.opinions_unloaded
        ), s.phase
        assert s.source_layers_modified_by_others == 0
        assert s.file_conversions == 0


def _closes(c) -> bool:
    return c.opinions_authored == (
        c.values_resolved + c.opinions_shadowed + c.opinions_ignored
        + c.opinions_unselected + c.opinions_unloaded
    )


def test_an_unselected_variant_or_an_unloaded_payload_never_moves_another_value():
    rng = random.Random(174)
    for seed in range(300):
        disk = random_disk(seed)
        muted = frozenset(x for x in (SIM, LAYOUT) if rng.random() < 0.2)
        assert _closes(compose(disk, ROOT, muted)), seed
        assert _closes(compose(disk, ROOT, muted, frozenset({ROBOT}))), seed

        # Add a variant nothing selects to the asset's set.
        spec = disk[ASSET].prims[0]
        if spec.variant_sets:
            vs = spec.variant_sets[0]
            extra = ("never", (PrimSpec(path="/Robot", attrs=tuple((a, 0.0) for a in ATTRS)),))
            grown = replace(spec, variant_sets=(VariantSet(vs.name, vs.variants + (extra,)),))
            after = {**disk, ASSET: replace(disk[ASSET], prims=(grown, *disk[ASSET].prims[1:]))}
            for attr in ATTRS:
                assert resolve(after, ROOT, ROBOT, attr, muted) == resolve(
                    disk, ROOT, ROBOT, attr, muted
                ), seed
            assert _closes(compose(after, ROOT, muted))

        # Unload a payload that says nothing about the watched attribute.
        quiet = {**disk, GEOM: replace(disk[GEOM], prims=tuple(
            replace(p, attrs=tuple(a for a in p.attrs if a[0] != ATTRS[0]))
            for p in disk[GEOM].prims
        ))}
        for path in (ROBOT, ROBOT + "/Child"):
            assert resolve(quiet, ROOT, path, ATTRS[0], muted) == resolve(
                quiet, ROOT, path, ATTRS[0], muted, frozenset({ROBOT})
            ), seed


def test_the_new_files_are_written_as_usda_and_a_selection_changes_the_digest():
    disk, _, _ = _files("stock")
    text = serialize(disk[ASSET])
    assert 'variantSet "mode" = {' in text
    assert "prepend variantSets = [\"mode\"]" in text
    assert "payload = @./robot_geom.usdc@</Geom>" in text
    assert 'string mode = "standard"' in text
    selected, _, _ = _files("select")
    assert digests(disk)[LAYOUT] != digests(selected)[LAYOUT]
    assert 'string mode = "collaborative"' in serialize(selected[LAYOUT])


def test_the_prose_is_leveled_and_the_levels_differ():
    for s in simulate_variants():
        novice, standard, expert = (at_level(s.description, n) for n in (1, 3, 5))
        assert len({novice, standard, expert}) == 3, s.phase
        assert len(novice) > len(expert), s.phase


def test_the_endpoint_serves_the_scenario():
    client = TestClient(app)
    assert VARIANTS_ID in [s["id"] for s in client.get("/api/scenarios").json()]
    body = client.get(f"/api/compose?scenario={VARIANTS_ID}").json()
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    assert body["trace"][0]["variantSets"][0]["selection"] == "standard"
    assert body["trace"][4]["payloadLoaded"] is False
