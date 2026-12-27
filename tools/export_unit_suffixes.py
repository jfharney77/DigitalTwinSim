#!/usr/bin/env python3
"""Write the frontend's copy of the unit tables the dimensional check enforces.

DCI-075 (download the run as CSV): a CSV header says ``fan_power_w [W]``, and
the ``W`` has to be the unit the engine was checked against, not a second
table kept by hand. This script reads

* ``twinkit.units.OUTPUT_SUFFIXES`` and the count words behind ``a_per_b``
  names, and
* each physics app's own declarations in ``<App>/backend/tests/test_units.py``
  (``SPEC = TwinUnits(suffixes=..., field_units=..., unitless_fields=...)``:
  the twin's extra suffixes, its named fields and its pure numbers), read from the
  source with ``ast`` so no app has to be imported,

and writes them to ``packages/twin-ui/src/unitSuffixes.json`` plus
``unitSuffixes.ts``, the same data as a module (a JSON import needs a
compiler option and an import attribute that not every frontend and not
Node's test runner agree on). Nothing here edits ``twinkit``.

    python3 tools/export_unit_suffixes.py           # rewrite both files
    python3 tools/export_unit_suffixes.py --check   # exit 1 if either is stale
    python3 tools/export_unit_suffixes.py --fixture # rewrite the test fixture (needs the apps' .venv)

``--fixture`` writes ``packages/twin-ui/test/fixtures/physics-runs.json``: for
each app, the default request body and, for every field of a trace row, the
unit ``twinkit.units.unit_for_name`` gives it under the app's real ``SPEC``
object. The TypeScript tests check the CSV header against that, so the
browser's port of the lookup is compared with Python's, not with itself.

``packages/twin-ui/test/test_unit_suffixes.py`` runs ``--check`` under pytest.
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT_JSON = REPO / "packages" / "twin-ui" / "src" / "unitSuffixes.json"
OUT_TS = REPO / "packages" / "twin-ui" / "src" / "unitSuffixes.ts"

#: Output models whose fields are a trace row. ``Model.field`` keys for any
#: other model are not CSV columns and are left out.
ROW_MODELS = ("SimState",)


def _twin_dirs() -> list[Path]:
    return sorted(p.parents[2] for p in REPO.glob("*/backend/tests/test_units.py"))


def _spec_keywords(path: Path) -> dict[str, ast.expr]:
    """The keyword arguments of the module's ``SPEC = TwinUnits(...)``."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        value = None
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "SPEC" for t in node.targets):
            value = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) \
                and node.target.id == "SPEC":
            value = node.value
        if isinstance(value, ast.Call) and getattr(value.func, "id", None) == "TwinUnits":
            return {kw.arg: kw.value for kw in value.keywords if kw.arg}
    raise SystemExit(f"{path}: no `SPEC = TwinUnits(...)` at module level")


def _module_literals(path: Path) -> dict[str, object]:
    """Module-level ``NAME = <literal>`` assignments, for ``**NAME`` spreads."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    out: dict[str, object] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    return out


def _literal(path: Path, name: str, node: ast.expr | None, empty):
    """The value of a literal, or of a dict display that spreads module-level
    literal dicts (``{"a": "W", **_MORE}``)."""
    if node is None:
        return empty
    try:
        if isinstance(node, ast.Dict) and any(k is None for k in node.keys):
            env = _module_literals(path)
            out: dict = {}
            for key, value in zip(node.keys, node.values):
                if key is None:
                    spread = env[value.id] if isinstance(value, ast.Name) else None
                    if not isinstance(spread, dict):
                        raise ValueError("a ** spread that is not a module-level literal dict")
                    out.update(spread)
                else:
                    out[ast.literal_eval(key)] = ast.literal_eval(value)
            return out
        return ast.literal_eval(node)
    except (ValueError, KeyError) as exc:
        raise SystemExit(
            f"{path}: SPEC's {name} is not a plain literal ({exc}); "
            "tools/export_unit_suffixes.py reads it without importing the app") from exc


def _extra_suffixes(path: Path, node: ast.expr | None) -> dict[str, str]:
    """A twin's own suffixes: ``{**OUTPUT_SUFFIXES, "_tbh": "TB/h"}`` gives
    ``{"_tbh": "TB/h"}``. Any other shape stops the export."""
    if node is None:
        return {}
    if not isinstance(node, ast.Dict):
        raise SystemExit(f"{path}: SPEC's suffixes is not a dict display")
    out: dict[str, str] = {}
    for key, value in zip(node.keys, node.values):
        if key is None:
            if getattr(value, "id", None) != "OUTPUT_SUFFIXES":
                raise SystemExit(f"{path}: SPEC's suffixes spreads something other than OUTPUT_SUFFIXES")
            continue
        out[ast.literal_eval(key)] = ast.literal_eval(value)
    if not any(k is None for k in node.keys):
        raise SystemExit(f"{path}: SPEC's suffixes replaces OUTPUT_SUFFIXES instead of extending it")
    return dict(sorted(out.items()))


def _row_field(key: str) -> str | None:
    """``field`` for a bare key or a ``SimState.field`` key, else ``None``."""
    if "." not in key:
        return key
    model, field = key.split(".", 1)
    return field if model in ROW_MODELS else None


def build() -> dict:
    sys.path.insert(0, str(REPO))
    from twinkit import units  # read only

    twins: dict[str, dict] = {}
    for twin in _twin_dirs():
        path = twin / "backend" / "tests" / "test_units.py"
        kw = _spec_keywords(path)
        extra = _extra_suffixes(path, kw.get("suffixes"))
        field_units = _literal(path, "field_units", kw.get("field_units"), {})
        unitless = _literal(path, "unitless_fields", kw.get("unitless_fields"), set())
        fields = {}
        for key, unit in field_units.items():
            field = _row_field(key)
            if field is not None and isinstance(unit, str):
                fields[field] = unit
        plain = sorted(f for f in (_row_field(k) for k in unitless) if f is not None)
        twins[twin.name] = {
            "suffixes": extra,
            "fieldUnits": dict(sorted(fields.items())),
            "unitless": plain,
        }
    return {
        "source": "twinkit/units.py OUTPUT_SUFFIXES and each app's backend/tests/test_units.py SPEC; "
                  "written by tools/export_unit_suffixes.py, do not edit",
        "suffixes": dict(units.OUTPUT_SUFFIXES),
        "countWords": sorted(units._COUNT_WORDS),
        "twins": twins,
    }


def render_json(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def render_ts(data: dict) -> str:
    body = json.dumps(data, ensure_ascii=False, indent=2)
    return (
        "// Generated by tools/export_unit_suffixes.py from twinkit/units.py and each\n"
        "// physics app's backend/tests/test_units.py. Do not edit: run the script.\n"
        "// The same data is in unitSuffixes.json; a pytest keeps both fresh.\n"
        "export interface TwinUnitOverrides { suffixes: Record<string, string>; fieldUnits: Record<string, string>; unitless: string[] }\n"
        "export interface UnitTable {\n"
        "  source: string;\n"
        "  suffixes: Record<string, string>;\n"
        "  countWords: string[];\n"
        "  twins: Record<string, TwinUnitOverrides>;\n"
        "}\n"
        f"export const UNIT_TABLE: UnitTable = {body};\n"
    )


FIXTURE = REPO / "packages" / "twin-ui" / "test" / "fixtures" / "physics-runs.json"

# Runs in one app's own interpreter (cwd = its backend): the app's default
# request, and each trace-row field with the unit its real SPEC gives it.
_PROBE = r"""
import json, sys
sys.path[:0] = [".", sys.argv[1]]
from app.models import Scenario, SimState
from tests.test_units import SPEC
from twinkit.units import unit_for_name
from twinkit.static_dispatch import dispatch_json
from app.main import app
body = json.loads(Scenario().model_dump_json(by_alias=True))
answer = json.loads(dispatch_json(app, "POST", "/api/simulate", "{}", json.dumps(body)))
assert answer["status"] == 200, answer
first = answer["body"]["trace"][0]
columns = []
for name, info in SimState.model_fields.items():
    key = info.alias or name
    if key not in first:
        continue
    value = first[key]
    kind = "array" if isinstance(value, list) else "object" if isinstance(value, dict) else "scalar"
    if name in SPEC.unitless_fields or ("SimState." + name) in SPEC.unitless_fields:
        unit = None
    else:
        unit = SPEC.field_units.get("SimState." + name, SPEC.field_units.get(name))
        if unit is None:
            unit = unit_for_name(name, SPEC.suffixes)
    columns.append({"key": key, "snake": name, "kind": kind, "unit": unit})
print(json.dumps({"body": body, "ticks": len(answer["body"]["trace"]), "columns": columns}))
"""


def build_fixture() -> dict:
    import subprocess

    out: dict[str, dict] = {}
    for twin in _twin_dirs():
        backend = twin / "backend"
        python = backend / ".venv" / "bin" / "python"
        done = subprocess.run([str(python), "-W", "ignore", "-c", _PROBE, str(REPO)],
                              cwd=backend, capture_output=True, text=True)
        if done.returncode != 0:
            raise SystemExit(f"{twin.name}: {done.stderr.strip()[-600:]}")
        out[twin.name] = json.loads(done.stdout.strip().splitlines()[-1])
    return out


def main(argv: list[str]) -> int:
    if "--fixture" in argv:
        FIXTURE.write_text(json.dumps(build_fixture(), ensure_ascii=False, indent=1) + "\n",
                           encoding="utf-8")
        print(f"wrote {FIXTURE.relative_to(REPO)} ({FIXTURE.stat().st_size} bytes)")
        return 0
    data = build()
    wanted = {OUT_JSON: render_json(data), OUT_TS: render_ts(data)}
    if "--check" in argv:
        stale = [p for p, text in wanted.items()
                 if not p.exists() or p.read_text(encoding="utf-8") != text]
        for p in stale:
            print(f"stale: {p.relative_to(REPO)} (run python3 tools/export_unit_suffixes.py)")
        return 1 if stale else 0
    for p, text in wanted.items():
        p.write_text(text, encoding="utf-8")
        print(f"wrote {p.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
