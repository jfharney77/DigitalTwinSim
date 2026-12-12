"""The twin's resolver against OpenUSD's own, on the same files.

Needs the OpenUSD Python package (``pip install usd-core``), which is not a
requirement of this backend: the test is skipped where it is absent. Run once
on 12 December 2026 against usd-core 26.11, where it passed.
"""

from __future__ import annotations

import pytest

pytest.importorskip("pxr")

from pxr import Sdf, Usd  # noqa: E402

from app.engine import LAYOUT, ROOT, SIM, resolve, serialize, stage_prims, variant_selections  # noqa: E402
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