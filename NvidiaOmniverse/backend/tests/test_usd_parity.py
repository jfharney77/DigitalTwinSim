"""The twin's resolver against OpenUSD's own, on the same files.

Needs the OpenUSD Python package (``pip install usd-core``), which is not a
requirement of this backend: the test is skipped where it is absent. Run once
on 12 December 2026 against usd-core 26.11, where it passed.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

pytest.importorskip("pxr")

from pxr import Sdf, Usd  # noqa: E402

from app.engine import LAYOUT, ROOT, SIM, resolve, serialize, stage_prims, variant_selections  # noqa: E402
from app.flatten import FLAT, flatten  # noqa: E402
from app.flatten import states_on_disk as flatten_states  # noqa: E402
from app.variants import states_on_disk  # noqa: E402

from .random_stacks import ATTRS, random_disk  # noqa: E402

ROBOT = "/Cell/Robot"


def _open(disk, folder):
    """Write every layer under its real name and open the root layer."""
    from app.engine import FILE_NAMES

    paths = {}
    for lid, layer in disk.items():
        paths[lid] = str(folder / FILE_NAMES[lid])
        # Parse as text, then export in the format the file name asks for
        # (robot.usd and robot_geom.usdc are binary crate files).
        text = Sdf.Layer.CreateAnonymous(".usda")
        assert text.ImportFromString(serialize(layer)), serialize(layer)
        assert text.Export(paths[lid])
    return Usd.Stage.Open(paths[ROOT]), paths


def _compare(disk, muted, unloaded, attrs, folder, label):
    stage, paths = _open(disk, folder)
    for lid in muted:
        stage.MuteLayer(Sdf.Layer.Find(paths[lid]).identifier)
    for path in unloaded:
        stage.Unload(path)
    theirs = {str(p.GetPath()) for p in stage.TraverseAll()}
    assert theirs == set(stage_prims(disk, ROOT, muted, unloaded)), label
    for path in sorted(theirs):
        prim = stage.GetPrimAtPath(path)
        for name in attrs:
            attr = prim.GetAttribute(name)
            value = attr.Get() if attr else None
            assert value == resolve(disk, ROOT, path, name, muted, unloaded), (label, path, name)
    robot = stage.GetPrimAtPath(ROBOT)
    if robot:
        picked = variant_selections(disk, ROOT, ROBOT, muted, unloaded).get((0, "mode"))
        sets = robot.GetVariantSets()
        if "mode" in sets.GetNames():
            assert sets.GetVariantSelection("mode") == (picked[0] if picked else ""), label


def test_every_step_of_the_scenario_reads_the_same_in_openusd(tmp_path):
    names = ("factory:maxSpeed", "physics:mass", "factory:triangleCount", "factory:beltSpeed")
    for n, (step, disk, _, _, muted, unloaded) in enumerate(states_on_disk()):
        folder = tmp_path / str(n)
        folder.mkdir()
        _compare(disk, muted, unloaded, names, folder, step["phase"])


def test_random_stacks_read_the_same_in_openusd(tmp_path):
    import random

    rng = random.Random(1740)
    for seed in range(400):
        folder = tmp_path / str(seed)
        folder.mkdir()
        muted = frozenset(x for x in (SIM, LAYOUT) if rng.random() < 0.2)
        unloaded = frozenset({ROBOT}) if rng.random() < 0.3 else frozenset()
        _compare(random_disk(seed), muted, unloaded, ATTRS, folder, seed)

def _compare_flat(disk, muted, unloaded, folder, label):
    """OpenUSD's ``Stage.Flatten()`` of the same files, against ``flatten``."""
    stage, paths = _open(disk, folder)
    for lid in muted:
        stage.MuteLayer(Sdf.Layer.Find(paths[lid]).identifier)
    for path in unloaded:
        stage.Unload(path)
    flat = stage.Flatten()
    theirs = Usd.Stage.Open(flat)
    ours = flatten(disk, ROOT, muted, unloaded)
    assert {str(p.GetPath()) for p in theirs.TraverseAll()} == {s.path for s in ours.prims}, label
    assert not flat.subLayerPaths, label
    for spec in ours.prims:
        prim = theirs.GetPrimAtPath(spec.path)
        assert not prim.HasAuthoredReferences() and not prim.HasAuthoredPayloads(), label
        assert not prim.GetVariantSets().GetNames(), label
        got = {a.GetName(): a.Get() for a in prim.GetAuthoredAttributes()}
        assert set(got) == {name for name, _ in spec.attrs}, (label, spec.path)
        for name, value in spec.attrs:
            assert got[name] == value, (label, spec.path, name)


def test_flatten_matches_openusd_on_the_handoff(tmp_path):
    step, disk, _, _, muted = flatten_states()[1]
    # The main trace's files are kept in the flat reading form; OpenUSD needs
    # them written as nested .usda.
    layered = {
        lid: replace(layer, usda_text=True) for lid, layer in disk.items() if lid != FLAT
    }
    _compare_flat(layered, muted, frozenset(), tmp_path, step["phase"])


def test_flatten_matches_openusd_on_random_stacks(tmp_path):
    import random

    rng = random.Random(75)
    for seed in range(200):
        folder = tmp_path / str(seed)
        folder.mkdir()
        muted = frozenset(x for x in (SIM, LAYOUT) if rng.random() < 0.2)
        unloaded = frozenset({ROBOT}) if rng.random() < 0.3 else frozenset()
        _compare_flat(random_disk(seed), muted, unloaded, folder, seed)


def _compare_order(disk, muted, attrs, folder, label):
    """Not only the winner: every opinion OpenUSD lists for an attribute, in
    OpenUSD's order (``UsdProperty::GetPropertyStack``), against
    ``opinions_on``."""
    from pathlib import Path

    from app.engine import FILE_NAMES, opinions_on

    stage, paths = _open(disk, folder)
    for lid in muted:
        stage.MuteLayer(Sdf.Layer.Find(paths[lid]).identifier)
    theirs = {str(p.GetPath()) for p in stage.TraverseAll()}
    assert theirs == set(stage_prims(disk, ROOT, muted)), label
    for path in sorted(theirs):
        prim = stage.GetPrimAtPath(path)
        for name in attrs:
            attr = prim.GetAttribute(name)
            stack = [
                (Path(spec.layer.identifier).name, str(spec.path.GetPrimPath()), spec.default)
                for spec in (attr.GetPropertyStack() if attr else [])
            ]
            ours = [
                (FILE_NAMES[lid], p, value)
                for lid, p, _, value in opinions_on(disk, ROOT, path, name, muted)
            ]
            assert stack == ours, (label, path, name)


def test_inherits_and_specializes_read_the_same_in_openusd_in_the_same_order(tmp_path):
    from app.classes import states_on_disk as class_states

    names = ("factory:maxSpeed", "factory:gripForce", "physics:mass", "factory:beltSpeed")
    for n, (step, disk, _, _, muted) in enumerate(class_states()):
        folder = tmp_path / str(n)
        folder.mkdir()
        _compare(disk, muted, frozenset(), names, folder, step["phase"])
        _compare_order(disk, muted, names, folder, step["phase"])


def test_random_class_stacks_read_the_same_in_openusd_in_the_same_order(tmp_path):
    import random

    from .random_stacks import random_class_disk

    rng = random.Random(399)
    for seed in range(400):
        folder = tmp_path / str(seed)
        folder.mkdir()
        muted = frozenset(x for x in (SIM, LAYOUT) if rng.random() < 0.2)
        _compare_order(random_class_disk(seed), muted, ATTRS, folder, seed)
