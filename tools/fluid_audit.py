#!/usr/bin/env python3
"""No backend writes its own coolant density or specific heat (DCI-125).

    python3 tools/fluid_audit.py            # what every backend holds and reads
    python3 tools/fluid_audit.py --check    # exit 1 on a literal outside twinkit

The liquid-cooled twins once carried four different pairs of figures for the
same coolant. They now read ``twinkit/fluids.py``, and this tool keeps it that
way. It parses every ``<Component>/backend/app/*.py`` and looks at each
assignment, each keyword argument and each ``"name": Constant(...)`` entry
whose name says it is a liquid's density or specific heat (``COOLANT_CP_...``,
``rho_pg25``, ``cp_water`` and so on). The finding is a name of that kind
bound to a number written in the file.

Two classes:

* **glycol or unnamed coolant** (``coolant``, ``pg``, ``glycol``, ``fluid``,
  ``liquid`` in the name): a literal is an error. Read
  ``fluids.DOWFROST_30V`` instead.
* **water**: a literal is an error unless it is in ``ALLOWED`` below with a
  reason. ``fluids.WATER`` is there for new code.

A twin that could not move to a table would read a labelled estimate from
the same module (``fluids.ESTIMATES``, empty since PhysicsCDU moved in
December 2026); the report lists who does.

What it cannot see: a figure typed into prose ("about 66 W per L/min per
kelvin"). Those are generated from the table where they were found
(``DellIR7000/backend/app/pagecopy.py``), and the twins' own tests pin them.

``twinkit/tests/test_fluids.py`` runs ``audit()`` so the root ``pytest`` and
CI fail on a new literal.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path
from typing import Iterator, NamedTuple

REPO = Path(__file__).resolve().parent.parent

LIQUID_WORDS = {"coolant", "glycol", "fluid", "liquid", "pg", "water", "dowfrost"}
PROPERTY_WORDS = {"rho", "density", "cp"}
#: Words that make a "density" something else: power density, rack density.
NOT_A_FLUID = {"power", "rack", "port", "pixel", "energy", "air", "steel", "w", "kw"}

#: Water literals that predate the table and were left alone, with the reason.
#: (component, file, name)
ALLOWED: dict[tuple[str, str, str], str] = {
    ("PhysicsCDU", "constants.py", "cp_water"):
        "facility water, 4.186 kJ/(kg·K); DCI-125 moved the rack coolant "
        "(to Dow's table, read every tick) and left the facility water, "
        "whose ride-through tables (DCI-108) are derived from this",
    ("PhysicsCDU", "constants.py", "rho_water"):
        "facility water, 0.998 kg/L; as cp_water",
    ("PhysicsCompute", "constants.py", "water_cp"):
        "the XE9712 loop treated as plain water, 4,186 J/(kg·K), with mass "
        "flow as the input; not one of DCI-125's six twins",
}


class Finding(NamedTuple):
    component: str
    file: str
    line: int
    name: str
    value: str
    kind: str          # "glycol" or "water"
    allowed: str       # the reason, or ""


def _words(name: str) -> list[str]:
    parts = re.split(r"[^A-Za-z0-9]+", name)
    out: list[str] = []
    for part in parts:
        # camelCase -> words; "pg25" -> "pg"
        for word in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", part):
            if not word.isdigit():
                out.append(word.lower())
    return out


def classify(name: str) -> str | None:
    """"glycol", "water", or None if the name is not a liquid's property."""
    words = _words(name)
    wordset = set(words)
    prop = bool(wordset & PROPERTY_WORDS) or {"specific", "heat"} <= wordset
    if not prop or wordset & NOT_A_FLUID:
        return None
    liquids = wordset & LIQUID_WORDS
    if not liquids:
        return None
    return "water" if liquids == {"water"} else "glycol"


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
    """A written number, directly or as a call's ``value=`` / first argument
    (``Constant(value=3.8, ...)``, ``Constant(1005, ...)``)."""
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
        elif isinstance(node, ast.keyword) and node.arg:
            yield node.arg, node.value, node.value.lineno


def scan_source(source: str, component: str = "", file: str = "") -> list[Finding]:
    found: list[Finding] = []
    for name, value, line in _bindings(ast.parse(source)):
        kind = classify(name)
        if kind is None:
            continue
        written = _value_of(value)
        if written is None:
            continue
        allowed = ALLOWED.get((component, file, name), "") if kind == "water" else ""
        found.append(Finding(component, file, line, name, written, kind, allowed))
    return sorted(set(found), key=lambda f: (f.component, f.file, f.line, f.name))


def app_files(repo: Path = REPO) -> Iterator[tuple[str, Path]]:
    for path in sorted(repo.glob("*/backend/app/*.py")):
        yield path.parts[-4], path


def audit(repo: Path = REPO) -> list[Finding]:
    """Every liquid density or specific heat written as a number in a
    backend."""
    found: list[Finding] = []
    for component, path in app_files(repo):
        found += scan_source(path.read_text(encoding="utf-8"), component, path.name)
    return found


#: What a backend can read from the shared module: tables, and labelled
#: estimates (a figure a twin is still calibrated on, with no table).
TABLE_NAMES = ("DOWFROST_30V", "WATER")
ESTIMATE_PREFIX = "PG25_ESTIMATE_"


def readers(repo: Path = REPO) -> list[tuple[str, str, list[str]]]:
    """(component, file, names read) for every backend module that imports
    the table. A name starting ``PG25_ESTIMATE_`` is an estimate."""
    out = []
    for component, path in app_files(repo):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imports = False
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 0 and (
                    node.module == "twinkit.fluids"
                    or (node.module == "twinkit"
                        and any(a.name == "fluids" for a in node.names))):
                imports = True
            if isinstance(node, ast.Import) and any(
                    a.name == "twinkit.fluids" for a in node.names):
                imports = True
        if not imports:
            continue
        names = sorted({
            n.attr if isinstance(n, ast.Attribute) else n.id
            for n in ast.walk(tree)
            if isinstance(n, (ast.Attribute, ast.Name))
            and ((n.attr if isinstance(n, ast.Attribute) else n.id) in TABLE_NAMES
                 or (n.attr if isinstance(n, ast.Attribute) else n.id)
                 .startswith(ESTIMATE_PREFIX))
        })
        out.append((component, path.name, names))
    return out


def errors(found: list[Finding]) -> list[Finding]:
    return [f for f in found if not f.allowed]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if a backend writes a coolant property")
    args = parser.parse_args(argv)

    found = audit()
    bad = errors(found)
    if found:
        print("Liquid density and specific heat written as numbers in a backend:")
        for f in found:
            mark = f"allowed: {f.allowed}" if f.allowed else "NOT ALLOWED"
            print(f"  {f.component}/backend/app/{f.file}:{f.line}  "
                  f"{f.name} = {f.value}  [{f.kind}]  {mark}")
    else:
        print("No backend writes a liquid density or specific heat.")
    print()
    print("Backends that read twinkit/fluids.py:")
    for component, file, names in readers():
        kinds = ", ".join(
            f"{n} (an estimate, no table)" if n.startswith(ESTIMATE_PREFIX) else n
            for n in names) or "nothing by name"
        print(f"  {component}/backend/app/{file}: {kinds}")
    if args.check and bad:
        print(f"\n{len(bad)} coolant figure(s) outside twinkit/fluids.py. Read "
              "fluids.DOWFROST_30V (or fluids.WATER) at a named temperature "
              "instead.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
