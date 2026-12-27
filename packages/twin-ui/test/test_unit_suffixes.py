"""The frontend's unit table is the engines' unit table (DCI-075).

``packages/twin-ui/src/unitSuffixes.json`` and ``unitSuffixes.ts`` are written
by ``tools/export_unit_suffixes.py`` from ``twinkit.units.OUTPUT_SUFFIXES`` and
each physics app's ``SPEC`` in ``backend/tests/test_units.py``. This fails when
either file is stale, so a CSV header cannot name a unit the dimensional check
does not enforce. Fix: ``python3 tools/export_unit_suffixes.py``.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


def _repo_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "components.json").exists() and (parent / "twinkit").is_dir():
            return parent
    raise RuntimeError("repo root not found above " + __file__)


REPO = _repo_root()


def _tool():
    spec = importlib.util.spec_from_file_location(
        "export_unit_suffixes", REPO / "tools" / "export_unit_suffixes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_exported_tables_are_fresh() -> None:
    tool = _tool()
    data = tool.build()
    assert tool.OUT_JSON.read_text(encoding="utf-8") == tool.render_json(data), \
        "stale: run python3 tools/export_unit_suffixes.py"
    assert tool.OUT_TS.read_text(encoding="utf-8") == tool.render_ts(data), \
        "stale: run python3 tools/export_unit_suffixes.py"


def test_the_export_is_the_table_the_check_enforces() -> None:
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    from twinkit.units import OUTPUT_SUFFIXES

    data = json.loads((REPO / "packages" / "twin-ui" / "src" / "unitSuffixes.json")
                      .read_text(encoding="utf-8"))
    assert data["suffixes"] == dict(OUTPUT_SUFFIXES)
    physics = sorted(p.name for p in REPO.glob("Physics*") if (p / "backend").is_dir())
    assert sorted(data["twins"]) == sorted(physics + ["DellPowerEdgeR760Thermal"])
    # The declarations this was written to carry are still being read.
    assert data["twins"]["PhysicsStorage"]["suffixes"]["_k"] == "kIOPS"
    assert data["twins"]["PhysicsXR"]["fieldUnits"]["t"] == "s"
    assert "psu_efficiency" in data["twins"]["PhysicsXR"]["unitless"]
