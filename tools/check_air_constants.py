#!/usr/bin/env python3
"""No new backend types its own air density (DCI-320).

    python3 tools/check_air_constants.py            # every air density a backend holds
    python3 tools/check_air_constants.py --check    # exit 1 on one outside the allow-list

The air-cooled twins turn watts into airflow or exhaust rise with
``dT = P / (rho cp V)`` and each typed ``rho`` in as a constant, usually 1.2
kg/m3: dry air at sea level near 20 °C. ``twinkit/air.py`` now holds the
density at the site's standard pressure and the inlet's own temperature
(``air.density(altitude_m, inlet_c)``), and this tool stops a new copy of the
constant from appearing.

It parses every ``<Component>/backend/app/*.py`` and ``twinkit``'s own
modules, and reports three kinds of finding:

* **density**: a name that says it is air's density (``RHO_AIR``,
  ``air_density_sl``, ``AIR_DENSITY_KG_M3``) bound to a written number,
  directly or as ``"name": Constant(1.2, ...)``.
* **lapse**: a name that says density falls with altitude
  (``altitude_density_per_km``) bound to a written number: the "9 % per
  1,000 m" rule, which understates the loss at a held inlet temperature.
* **product**: air's density folded into a volumetric heat capacity where no
  name says so: a written ``1.2 * 1005`` (any factor from 1.0 to 1.3 beside
  1005 or 1006), or a name with ``air`` in it bound to 1206.

Every site that existed when the helper was written is in ``ALLOWED`` with
its reason: those twins are in what the catalog item calls "constant" mode,
and moving one changes numbers it serves, so each move is the owner's, with a
re-accepted golden. A finding outside ``ALLOWED`` is an error.

What it cannot see: a density used inline without a name
(``watts / (1.2 * cp * rise)`` with ``cp`` a variable), and a figure typed
into prose ("rho cp = 0.569 W/CFM.K").

``twinkit/tests/test_air.py`` runs ``audit()`` so the root ``pytest`` and CI
fail on a new literal.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path
from typing import Iterator, NamedTuple

REPO = Path(__file__).resolve().parent.parent

DENSITY_WORDS = {"rho", "density"}
#: Volumetric heat capacity of 1.2 kg/m3 air at 1005 J/(kg·K), J/(m3·K).
RHO_CP_LITERALS = {1206, 1206.0}
CP_LITERALS = {1005, 1005.0, 1006, 1006.0}

_CONSTANT_MODE = (
    "constant mode: the twin's served numbers were built on this figure; "
    "moving to air.density() changes them and waits for the owner"
)

#: Sites that predate ``twinkit.air.density``, with the reason each stays.
#: (component, file, name)
ALLOWED: dict[tuple[str, str, str], str] = {
    ("DellPowerEdgeR760Thermal", "constants.py", "air_density_sl"):
        "1.2 kg/m3 at every inlet. " + _CONSTANT_MODE,
    ("DellPowerEdgeR760Thermal", "constants.py", "altitude_density_per_km"):
        "the 9 % per km rule (22.5 % at the altitude preset's 2,500 m, where "
        "pressure is down 26.3 %). " + _CONSTANT_MODE,
    ("PhysicsXR", "constants.py", "air_density_sl"):
        "1.2 kg/m3 from -25 to 55 °C, where dry air runs 1.422 to 1.076; the "
        "catalog item names this twin as the first to switch. " + _CONSTANT_MODE,
    ("PhysicsXR", "constants.py", "altitude_density_per_km"):
        "the 9 % per km rule. " + _CONSTANT_MODE,
    ("PhysicsMX7000", "constants.py", "air_density"):
        "1.2 kg/m3, no altitude input. " + _CONSTANT_MODE,
    ("DellIDRAC", "prognostics.py", "air_density"):
        "copied from R760Thermal's air_density_sl and moves with it. " + _CONSTANT_MODE,
    ("DellPowerEdgeR6725", "engine.py", "RHO_AIR"):
        "1.2 kg/m3 for the airflow a build needs, at inlets up to 35 °C. " + _CONSTANT_MODE,
    ("DellAlienwareArea51", "engine.py", "AIR_W_PER_CFM_K"):
        "1.2 * 1005 * 0.000471947, the 0.569 W/(CFM·K) the trace and the "
        "anatomy text quote. " + _CONSTANT_MODE,
    # Found by this tool, not listed in the catalog item:
    ("DellPowerEdgeHS5610", "engine.py", "RHO_AIR"):
        "1.2 kg/m3; the trace and tour quote 1206 J/(m3·K) from it. " + _CONSTANT_MODE,
    ("DellPowerEdgeR760xd2", "engine.py", "RHO_AIR"):
        "1.2 kg/m3 for the watts a CFM carries per kelvin. " + _CONSTANT_MODE,
    ("DellPowerEdgeXE8640", "engine.py", "AIR_DENSITY_KG_M3"):
        "1.15 kg/m3 at sea level (dry air at about 34 °C), already scaled by "
        "standard pressure with altitude; its exponent is 5.2559 where "
        "twinkit.air's is 5.25588, so moving it is not byte-identical. "
        + _CONSTANT_MODE,
    ("DellPowerEdgeT560", "thermal.py", "AIR_DENSITY_KG_M3"):
        "1.205 kg/m3 at 20 °C, read from a page the module names, for the "
        "heat a closed room's air stores; a room at one temperature, not an "
        "inlet that varies",
    ("DellPowerEdgeR360", "room.py", "AIR_J_PER_M3_K"):
        "1206 J/(m3·K) for the air in a closet (1.2041 kg/m3 at 20 °C by its "
        "own comment). " + _CONSTANT_MODE,
    ("DellPowerEdgeXR9700", "engine.py", "AIR_J_PER_M3_K"):
        "1.2 * 1005 for the sealed enclosure's internal air. " + _CONSTANT_MODE,
    ("twinkit", "nvme_thermal.py", "RHO_AIR_KG_M3"):
        "1.16 kg/m3, 'air at about 30 degrees and sea level' (air.density(0, "
        "30) is 1.164); the drive-cooling tables in spec_nvme_thermal.md are "
        "pinned to it",
}


class Finding(NamedTuple):
    component: str
    file: str
    line: int
    name: str
    value: str
    kind: str          # "density", "lapse" or "product"
    allowed: str       # the reason, or ""


def _words(name: str) -> set[str]:
    out: set[str] = set()
    for part in re.split(r"[^A-Za-z0-9]+", name):
        for word in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", part):
            if not word.isdigit():
                out.add(word.lower())
    return out


def classify(name: str) -> str | None:
    """"density", "lapse", or None if the name is not air's density."""
    words = _words(name)
    if not words & DENSITY_WORDS:
        return None
    if "altitude" in words:
        return "lapse"
    if "air" in words:
        return "density"
    return None


def _number(node: ast.AST) -> str | None:
    """The source of ``node`` if it is arithmetic on written numbers only."""
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant):
            if isinstance(sub.value, bool) or not isinstance(sub.value, (int, float)):
                return None
        elif not isinstance(sub, (ast.BinOp, ast.UnaryOp, ast.operator, ast.unaryop,
                                  ast.expr_context)):
            return None
    return ast.unparse(node)


def _value_of(node: ast.AST) -> str | None:
    """A written number, directly or as a call's ``value=`` / first argument."""
    direct = _number(node)
    if direct is not None:
        return direct
    if isinstance(node, ast.Call):
        for kw in node.keywords:
            if kw.arg == "value":
                return _number(kw.value)
        if node.args:
            return _number(node.args[0])
    return None


def _literals(node: ast.AST) -> list[float]:
    return [sub.value for sub in ast.walk(node)
            if isinstance(sub, ast.Constant)
            and isinstance(sub.value, (int, float)) and not isinstance(sub.value, bool)]


def _is_rho_cp(name: str, node: ast.AST) -> bool:
    """A density folded into ``rho * cp`` without a name that says so."""
    written = _number(node)
    if written is None:
        return False
    nums = _literals(node)
    if any(n in CP_LITERALS for n in nums) and any(1.0 <= n <= 1.3 for n in nums):
        return True
    return "air" in _words(name) and len(nums) == 1 and nums[0] in RHO_CP_LITERALS


def _bindings(tree: ast.AST) -> Iterator[tuple[str, ast.AST, int]]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    yield target.id, node.value, node.lineno
                elif isinstance(target, (ast.Tuple, ast.List)) and isinstance(
                        node.value, (ast.Tuple, ast.List)):
                    for t, v in zip(target.elts, node.value.elts):
                        if isinstance(t, ast.Name):
                            yield t.id, v, node.lineno
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            if isinstance(node.target, ast.Name):
                yield node.target.id, node.value, node.lineno
        elif isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and isinstance(key.value, str):
                    yield key.value, value, key.lineno
        elif isinstance(node, ast.Call):
            for kw in node.keywords:
                if kw.arg:
                    yield kw.arg, kw.value, kw.value.lineno


def scan_source(source: str, component: str = "", file: str = "") -> list[Finding]:
    """Every air density written as a number in ``source``."""
    found: dict[tuple[int, str], Finding] = {}
    for name, node, line in _bindings(ast.parse(source)):
        kind = classify(name)
        value = _value_of(node) if kind else None
        if value is None:
            if not _is_rho_cp(name, node):
                continue
            kind, value = "product", ast.unparse(node)
        reason = ALLOWED.get((component, file, name), "")
        found[(line, name)] = Finding(component, file, line, name, value, kind, reason)
    return [found[key] for key in sorted(found)]


def app_files(repo: Path = REPO) -> Iterator[tuple[str, Path]]:
    for path in sorted(repo.glob("*/backend/app/*.py")):
        yield path.parts[-4], path
    for path in sorted(list((repo / "twinkit").glob("*.py"))
                       + list((repo / "twinkit" / "thermal").glob("*.py"))):
        if path.name != "air.py":
            yield "twinkit", path


def audit(repo: Path = REPO) -> list[Finding]:
    out: list[Finding] = []
    for component, path in app_files(repo):
        try:
            source = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if not re.search(r"rho|density|100[56]|1206", source, re.IGNORECASE):
            continue
        out.extend(scan_source(source, component, path.name))
    return out


_READS = re.compile(r"\bair\.(density|density_ratio|p_atm_kpa|pressure_ratio)\b"
                    r"|from twinkit\.air import[^\n]*\b(density|p_atm_kpa|pressure_ratio)\b")


def readers(repo: Path = REPO) -> list[tuple[str, str]]:
    """(component, file) for each backend module that reads the helper."""
    out = []
    for component, path in app_files(repo):
        try:
            source = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if "twinkit" in source and "air" in source and _READS.search(source):
            out.append((component, path.name))
    return out


def errors(found: list[Finding]) -> list[Finding]:
    return [f for f in found if not f.allowed]


def stale(found: list[Finding]) -> list[tuple[str, str, str]]:
    """Allow-list rows whose literal is gone: the twin moved, so the row goes."""
    seen = {(f.component, f.file, f.name) for f in found}
    return sorted(key for key in ALLOWED if key not in seen)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true",
                        help="exit 1 on a literal outside the allow-list")
    args = parser.parse_args(argv)

    found = audit()
    bad = errors(found)
    gone = stale(found)
    if not args.check:
        print(f"{len(found)} air densities written into backends "
              f"({len(found) - len(bad)} allowed, {len(bad)} not):\n")
        for f in found:
            mark = "allowed" if f.allowed else "ERROR"
            print(f"  {f.component}/{f.file}:{f.line}  {f.name} = {f.value}  [{f.kind}, {mark}]")
            if f.allowed:
                print(f"      {f.allowed}")
        reads = readers()
        print(f"\n{len(reads)} backend modules read twinkit.air's density:")
        for component, file in reads:
            print(f"  {component}/{file}")
    for f in bad:
        print(f"ERROR {f.component}/backend/app/{f.file}:{f.line}: {f.name} = {f.value} "
              f"is an air density typed into a backend; call twinkit.air.density("
              f"altitude_m, inlet_c), or add the site to ALLOWED in "
              f"tools/check_air_constants.py with the reason", file=sys.stderr)
    for key in gone:
        print(f"note: allow-list row {key} matches no literal any more; the "
              f"twin moved, so remove the row from ALLOWED")
    if args.check:
        if not bad:
            print(f"air constants: {len(found)} written, all in the allow-list")
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
