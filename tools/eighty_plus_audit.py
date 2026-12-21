#!/usr/bin/env python3
"""Every supply-efficiency curve a backend types agrees with one 80 PLUS table (DCI-275).

    python3 tools/eighty_plus_audit.py            # every curve, its label, and what it matches
    python3 tools/eighty_plus_audit.py --check    # exit 1 on an unregistered or mislabelled curve

Supply efficiency is typed into backends as (load fraction, efficiency)
points, and the points at 20, 50 and 100 % load are almost always an 80 PLUS
grade's minimums. ``twinkit/eightyplus.py`` holds the programme's table; this
tool finds each typed copy and checks it against the row its twin names.

It parses every ``<Component>/backend/app/*.py`` and ``twinkit/psu.py`` and
looks for two shapes, written as numbers:

* a sequence of (load, efficiency) pairs with points at 20, 50 and 100 % load
  (fractions or percent, either way round), bound to a name or a dict key;
* three efficiencies in percent as one tuple inside a call
  (``PsuSpec("300 W", "Bronze", ..., (82.0, 85.0, 82.0))``), read as the 20,
  50 and 100 % points.

Each curve found must be in ``SITES`` below with the grade and input its
twin's own comment or label claims. The check then fails when:

* a curve is not registered (a new hand-typed copy: read the table instead);
* a registered curve's certified points are not its row's, unless the site
  lists the load under ``above_minimum`` with what is known about why.

A twin that has moved builds its curve with ``eightyplus.points(...)`` and has
no literal left to find; the report lists those under "read the table".

What it cannot see: a single efficiency used as a scalar (PhysicsDisplay's
0.88 board), and figures typed into prose.

``twinkit/tests/test_eightyplus.py`` runs ``audit()`` so the root ``pytest``
and CI fail on a new copy.
"""

from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path
from typing import Iterator, NamedTuple

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from twinkit import eightyplus as ep  # noqa: E402

LOADS = (0.20, 0.50, 1.00)


class Site(NamedTuple):
    grade: str
    input: str
    #: Certified loads where the typed figure is above the minimum.
    above_minimum: tuple[float, ...]
    #: "agrees", or what is open about the label.
    note: str


#: Every typed curve, with the row its twin claims. (component, file, name)
SITES: dict[tuple[str, str, str], Site] = {
    ("PhysicsClient", "constants.py", "PSU_EFFICIENCY_CURVE"): Site(
        "gold", "230v-internal", (),
        "OPEN: labelled '80 Plus Gold-class approximation' with no input. "
        "90 / 92 / 89 % is Gold only at 230 V EU; at 115 V it is Platinum "
        "(Gold there is 87 / 90 / 87 %). The twin's other supplies are "
        "labelled 115 V. Owner to choose the label or the curve; its 0 and "
        "10 % points (80, 87 %) are estimates"),
    ("PhysicsClient", "constants.py", "bronze"): Site(
        "bronze", "115v-internal", (), "agrees (PSU_CLASS_CURVES, flat below 20 %)"),
    ("PhysicsClient", "constants.py", "platinum"): Site(
        "platinum", "115v-internal", (), "agrees (PSU_CLASS_CURVES, flat below 20 %)"),
    ("PhysicsCompute", "constants.py", "PSU_EFFICIENCY_CURVE"): Site(
        "titanium", "230v-redundant", (1.00,),
        "OPEN: labelled 'Titanium-class approximation'. 94 % at full load is "
        "above every Titanium minimum (91 % redundant and 230 V EU, 90 % at "
        "115 V) and the twin gives no reason. Dropping to 91 % moves wall "
        "power about 3 % at full load; owner to choose"),
    ("PhysicsXR", "constants.py", "PSU_EFFICIENCY_CURVE"): Site(
        "titanium", "230v-redundant", (1.00,),
        "OPEN: as PhysicsCompute: 94 % at full load against a 91 % minimum, "
        "no reason given"),
    ("DellPowerEdgeT160", "engine.py", "300 W"): Site(
        "bronze", "115v-internal", (),
        "agrees: Dell's Table 27 (115 V) for the 300 W Bronze unit, in percent"),
    ("DellPowerEdgeT160", "engine.py", "500 W"): Site(
        "platinum", "115v-internal", (),
        "agrees: Dell's Table 27 (115 V) for the 500 W Platinum unit, in percent"),
    ("DellProMaxSlim", "engine.py", "_CURVE"): Site(
        "platinum", "115v-internal", (),
        "agrees at 20 / 50 / 100 %; 0, 5 and 10 % (70, 78, 85 %) are estimates"),
    ("DellProMaxSlim", "engine.py", "_BRONZE_CURVE"): Site(
        "bronze", "115v-internal", (),
        "agrees at 20 / 50 / 100 %; 0, 5 and 10 % (62, 70, 77 %) are estimates"),
    ("DellPowerEdgeR860", "supplies.py", "_PLATINUM"): Site(
        "platinum", "230v-redundant", (0.20, 1.00),
        "agrees: Dell's own efficiency targets (R860 Technical Guide A05, "
        "Table 33), at or above the class minimum at every certified load"),
    ("DellPowerEdgeR860", "supplies.py", "_TITANIUM_1100"): Site(
        "titanium", "230v-redundant", (1.00,),
        "agrees: Dell's own efficiency targets (R860 Technical Guide A05, "
        "Table 33), at or above the class minimum at every certified load"),
    ("DellPowerEdgeR860", "supplies.py", "_TITANIUM"): Site(
        "titanium", "230v-redundant", (1.00,),
        "agrees: Dell's own efficiency targets (R860 Technical Guide A05, "
        "Table 33), at or above the class minimum at every certified load"),
    ("twinkit", "psu.py", "gold"): Site(
        "gold", "115v-internal", (), "agrees (EIGHTY_PLUS_115V, percent; DCI-333)"),
    ("twinkit", "psu.py", "platinum"): Site(
        "platinum", "115v-internal", (), "agrees (EIGHTY_PLUS_115V, percent; DCI-333)"),
    ("twinkit", "psu.py", "titanium"): Site(
        "titanium", "115v-internal", (), "agrees (EIGHTY_PLUS_115V, percent; DCI-333)"),
}


class Finding(NamedTuple):
    component: str
    file: str
    line: int
    name: str
    #: (load fraction, efficiency 0 to 1), as typed, lowest load first.
    points: tuple[tuple[float, float], ...]
    site: Site | None
    #: What is wrong, as sentences; empty when label and points agree.
    wrong: tuple[str, ...]


def _num(node: ast.AST) -> float | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
            and not isinstance(node.value, bool):
        return float(node.value)
    return None


def _fraction(value: float) -> float:
    """A figure typed in percent as a fraction; a fraction as itself."""
    return round(value / 100.0, 6) if value > 1.5 else value


def _pairs(node: ast.AST) -> tuple[tuple[float, float], ...] | None:
    """``node`` as (load, efficiency) points if it is a typed curve with
    points at 20, 50 and 100 % load."""
    if not isinstance(node, (ast.Tuple, ast.List)) or len(node.elts) < 3:
        return None
    out = []
    for elt in node.elts:
        if not isinstance(elt, (ast.Tuple, ast.List)) or len(elt.elts) != 2:
            return None
        x, y = _num(elt.elts[0]), _num(elt.elts[1])
        if x is None or y is None:
            return None
        out.append((x, y))
    xs = [x for x, _ in out]
    if max(xs) > 1.5:                               # loads in percent
        out = [(round(x / 100.0, 6), y) for x, y in out]
    out = [(x, _fraction(y)) for x, y in out]
    if not set(LOADS) <= {x for x, _ in out}:
        return None
    if not all(0.5 <= y <= 1.0 for _, y in out):
        return None
    return tuple(sorted(out))


def _triple(node: ast.AST) -> tuple[tuple[float, float], ...] | None:
    """Three efficiencies in percent, highest in the middle, as the 20, 50
    and 100 % points."""
    if not isinstance(node, ast.Tuple) or len(node.elts) != 3:
        return None
    ys = [_num(e) for e in node.elts]
    if any(y is None for y in ys) or not all(78.0 <= y <= 97.0 for y in ys):
        return None
    if not (ys[1] >= ys[0] and ys[1] >= ys[2]):
        return None
    return tuple(zip(LOADS, (_fraction(y) for y in ys)))


def _named(tree: ast.AST) -> Iterator[tuple[str, ast.AST, int]]:
    """(name, value, line) for assignments, dict entries and keyword arguments."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    yield target.id, node.value, node.lineno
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


def _judge(points: tuple[tuple[float, float], ...], site: Site | None) -> tuple[str, ...]:
    if site is None:
        rows = ep.matching_rows(points)
        like = ", ".join(f"{g} at {i}" for g, i in rows) or "no 80 PLUS row"
        return (f"a typed efficiency curve that is not registered (it matches {like}); "
                f"build it with twinkit.eightyplus.points(SupplyCurve(...)), or add it "
                f"to SITES in tools/eighty_plus_audit.py with the grade it claims",)
    return tuple(ep.check_points(points, site.grade, site.input, site.above_minimum))


def scan_source(source: str, component: str = "", file: str = "") -> list[Finding]:
    """Every typed efficiency curve in ``source``."""
    tree = ast.parse(source)
    found: dict[tuple[int, str], Finding] = {}

    def add(name: str, line: int, points: tuple[tuple[float, float], ...]) -> None:
        site = SITES.get((component, file, name))
        found[(line, name)] = Finding(component, file, line, name, points, site,
                                      _judge(points, site))

    for name, value, line in _named(tree):
        points = _pairs(value)
        if points is not None:
            add(name, line, points)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        for arg in node.args:
            points = _triple(arg)
            if points is None:
                continue
            first = node.args[0]
            label = first.value if isinstance(first, ast.Constant) and isinstance(
                first.value, str) else getattr(node.func, "id", "call")
            add(label, arg.lineno, points)
    return [found[key] for key in sorted(found)]


def app_files(repo: Path = REPO) -> Iterator[tuple[str, Path]]:
    for path in sorted(repo.glob("*/backend/app/*.py")):
        yield path.parts[-4], path
    psu = repo / "twinkit" / "psu.py"
    if psu.exists():
        yield "twinkit", psu


def audit(repo: Path = REPO) -> list[Finding]:
    out: list[Finding] = []
    for component, path in app_files(repo):
        try:
            source = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if "0.5" not in source and "50" not in source:
            continue
        out.extend(scan_source(source, component, path.name))
    return out


def readers(repo: Path = REPO) -> list[tuple[str, str]]:
    """(component, file) for each backend module that reads the shared table."""
    out = []
    for component, path in app_files(repo):
        try:
            source = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if "eightyplus" in source:
            out.append((component, path.name))
    return out


def errors(found: list[Finding]) -> list[Finding]:
    return [f for f in found if f.wrong]


def open_items(found: list[Finding]) -> list[Finding]:
    return [f for f in found if f.site and f.site.note.startswith("OPEN")]


def _show(points: tuple[tuple[float, float], ...]) -> str:
    return "  ".join(f"{x:.0%}:{y * 100:g}" for x, y in points)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true",
                        help="exit 1 on an unregistered or mislabelled curve")
    args = parser.parse_args(argv)

    found = audit()
    bad = errors(found)
    if not args.check:
        print(f"80 PLUS table: {ep.SOURCE.url} ({ep.SOURCE.read})\n")
        print(f"{len(found)} efficiency curves typed into backends, not yet reading the table:\n")
        for f in found:
            claim = f"{f.site.grade} at {f.site.input}" if f.site else "UNREGISTERED"
            rows = ", ".join(f"{g}@{i}" for g, i in ep.matching_rows(f.points)) or "no row"
            print(f"  {f.component}/{f.file}:{f.line}  {f.name}")
            print(f"      typed    {_show(f.points)}")
            print(f"      claims   {claim}; equals {rows}")
            if f.site:
                print(f"      {f.site.note}")
        reads = readers()
        print(f"\n{len(reads)} backend modules read the table:")
        for component, file in reads:
            print(f"  {component}/{file}")
        waiting = open_items(found)
        print(f"\n{len(waiting)} curves have a label the owner has to settle.")
    for f in bad:
        for sentence in f.wrong:
            print(f"ERROR {f.component}/{f.file}:{f.line} {f.name}: {sentence}", file=sys.stderr)
    if args.check and not bad:
        print(f"80 PLUS curves: {len(found)} typed, every one registered and equal to its row")
    return 1 if args.check and bad else 0


if __name__ == "__main__":
    sys.exit(main())
