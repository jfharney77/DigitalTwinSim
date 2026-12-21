#!/usr/bin/env python3
"""OpenUSD's own reading of NvidiaOmniverse's inherits-and-specializes trace (DCI-399).

Writes the files of each step of ``NvidiaOmniverse/backend/app/classes.py``
to a temporary folder as real ``.usda``, opens ``cell.usda`` with OpenUSD,
and prints every opinion OpenUSD lists for the two watched attributes on
both robots, strongest first (``UsdProperty::GetPropertyStack``). The output
is the ``OPENUSD_READS`` table pinned in
``NvidiaOmniverse/backend/tests/test_classes.py``; ``--check`` compares it
with the twin's resolver and exits non-zero on a difference.

OpenUSD is not a dependency of the twin. Run this from an interpreter that
has it, with the twin's own packages on the path:

    python3 -m venv /tmp/usd && /tmp/usd/bin/pip install usd-core
    PYTHONPATH=NvidiaOmniverse/backend/.venv/lib/python3.12/site-packages:. \\
        /tmp/usd/bin/python tools/omniverse_class_rule_oracle.py --check

Last run on 17 December 2026 against usd-core 26.11: no difference.
"""

from __future__ import annotations

import argparse
import pprint
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "NvidiaOmniverse" / "backend"))
sys.path.insert(0, str(REPO))

WATCHED = (
    ("/Cell/Robot", "factory:maxSpeed"),
    ("/Cell/Robot2", "factory:maxSpeed"),
    ("/Cell/Robot/Gripper", "factory:gripForce"),
    ("/Cell/Robot2/Gripper", "factory:gripForce"),
)


def openusd_reads() -> dict:
    from pxr import Sdf, Usd

    from app.classes import states_on_disk
    from app.engine import FILE_NAMES, ROOT, serialize

    table: dict = {}
    for step, disk, _, _, muted in states_on_disk():
        with tempfile.TemporaryDirectory() as folder:
            paths = {}
            for lid, layer in disk.items():
                paths[lid] = str(Path(folder) / FILE_NAMES[lid])
                text = Sdf.Layer.CreateAnonymous(".usda")
                assert text.ImportFromString(serialize(layer)), serialize(layer)
                assert text.Export(paths[lid])
            stage = Usd.Stage.Open(paths[ROOT])
            for lid in muted:
                stage.MuteLayer(Sdf.Layer.Find(paths[lid]).identifier)
            reads = {"prims": sorted(str(p.GetPath()) for p in stage.TraverseAll())}
            for prim_path, name in WATCHED:
                prim = stage.GetPrimAtPath(prim_path)
                attr = prim.GetAttribute(name) if prim else None
                reads[f"{prim_path}.{name}"] = [
                    (Path(spec.layer.identifier).name, str(spec.path.GetPrimPath()), spec.default)
                    for spec in (attr.GetPropertyStack() if attr else [])
                ]
            table[step["phase"]] = reads
            del stage
    return table


def twin_reads() -> dict:
    from app.classes import states_on_disk
    from app.engine import FILE_NAMES, ROOT, opinions_on, stage_prims

    table: dict = {}
    for step, disk, _, _, muted in states_on_disk():
        reads = {"prims": sorted(stage_prims(disk, ROOT, muted))}
        for prim_path, name in WATCHED:
            reads[f"{prim_path}.{name}"] = [
                (FILE_NAMES[lid], path, value)
                for lid, path, _, value in opinions_on(disk, ROOT, prim_path, name, muted)
            ]
        table[step["phase"]] = reads
    return table


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare with the twin's resolver")
    args = parser.parse_args()
    try:
        theirs = openusd_reads()
    except ImportError as err:
        print(f"OpenUSD is not installed in this interpreter ({err}); see the docstring.")
        return 2
    if not args.check:
        from pxr import Usd

        print(f"# usd-core {'.'.join(str(n) for n in Usd.GetVersion()[1:])}")
        print("OPENUSD_READS = " + pprint.pformat(theirs, width=100, sort_dicts=False))
        return 0
    ours = twin_reads()
    bad = [
        (phase, key)
        for phase in theirs
        for key in theirs[phase]
        if theirs[phase][key] != ours[phase][key]
    ]
    for phase, key in bad:
        print(f"{phase} {key}\n  OpenUSD: {theirs[phase][key]}\n  twin:    {ours[phase][key]}")
    print(f"{len(theirs)} steps, {len(bad)} difference(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
