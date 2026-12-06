#!/usr/bin/env python3
"""Same product, same number: find product facts two twins state differently.

    python3 scripts/scan_facts.py                 # write the scan report to docs/FACT_SCAN.md
    python3 scripts/scan_facts.py --out PATH      # write it somewhere else ('-' for stdout)
    python3 scripts/scan_facts.py --check         # check the registered facts; exit 1 on a problem
    python3 scripts/scan_facts.py --product R760  # print every mention of one product
    python3 scripts/scan_facts.py --cross         # only clusters that span two or more components

duet_claw_improvements/DCI-015. Two parts, one data file (``scripts/facts.json``).

**Registered facts (gating).** ``facts.json`` lists product facts that more
than one twin states. Each registration names the product and a quantity from
the file's vocabulary, the value and unit, the file that states it, the exact
text in that file that states it, and the source that settles it.
``check_registry`` fails when the text is no longer in the file, when the
number in the text is not the registered value, and when two registrations of
one (product, quantity) disagree beyond the quantity's tolerance. A
disagreement is allowed in two cases only: one registration ``supersedes`` the
other (by ``id``), or every registration in the group carries a
``vendorConflict`` note, which records that the vendor's own documents give
two values. ``twinkit/tests/test_facts.py`` runs the check in the root suite.

Registrations live in the data file rather than in a ``fact()`` wrapper
around each number, so no backend changes shape to take part.

**Heuristic scan (report only).** Every string literal in a component's
``backend/app/*.py`` and every line of its ``README.md`` is read. A number
with a unit is attributed to the nearest product name from the vocabulary
within 80 characters in the same sentence, and the mention is grouped by
(product, unit dimension, nearest keyword such as "idle", "max", "TDP").
A group with two or more distinct normalized values is a *cluster*, listed
with file and line and sorted by spread. Strings inside a ``Constant(...)``
call that says ``estimated=True`` are kept apart as estimates, so an estimate
is never silently read as a vendor figure. Nothing fails on the scan: it is
a reading list. The output is deterministic: the same tree gives the same
report, byte for byte.
"""

from __future__ import annotations

import argparse
import ast
import json
import pathlib
import re
import sys
from dataclasses import dataclass
from typing import Iterable, Iterator

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "scripts" / "facts.json"
REPORT = ROOT / "docs" / "FACT_SCAN.md"
WINDOW = 80

# --- units -------------------------------------------------------------------

# (pattern, dimension, factor to the dimension's base unit). Longest first, so
# "kW" is not read as "W" and "GB/s" is not read as "GB".
_UNITS: list[tuple[str, str, float]] = [
    ("TB/s", "B/s", 1e12), ("GB/s", "B/s", 1e9), ("MB/s", "B/s", 1e6),
    ("Tb/s", "b/s", 1e12), ("Gb/s", "b/s", 1e9), ("Mb/s", "b/s", 1e6),
    ("Tbps", "b/s", 1e12), ("Gbps", "b/s", 1e9), ("GbE", "b/s", 1e9),
    ("MT/s", "MT/s", 1.0),
    ("TiB", "B", 2.0**40), ("GiB", "B", 2.0**30),
    ("PB", "B", 1e15), ("TB", "B", 1e12), ("GB", "B", 1e9),
    ("MW", "W", 1e6), ("kW", "W", 1e3), ("W", "W", 1.0),
    ("GHz", "Hz", 1e9), ("MHz", "Hz", 1e6),
    ("°C", "degC", 1.0),
    ("kVA", "VA", 1e3),
    ("PFLOPS", "FLOPS", 1e15), ("TFLOPS", "FLOPS", 1e12),
    ("U", "U", 1.0),
    ("A", "A", 1.0), ("V", "V", 1.0),
]
# Countable nouns: a count of these is its own dimension.
_NOUNS = {
    "GPUs": "GPU", "GPU": "GPU", "DIMMs": "DIMM", "DIMM slots": "DIMM",
    "cores": "core", "ports": "port", "drives": "drive", "drive bays": "drive",
    "bays": "drive", "fans": "fan", "lanes": "lane", "nodes": "node",
    "sockets": "socket", "slots": "slot", "PSUs": "PSU", "power supplies": "PSU",
    "sleds": "sled", "switches": "switch", "trays": "tray", "channels": "channel",
}
_NUM = r"(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)"
_UNIT_RE = re.compile(
    _NUM + r"(?:[   -]?)("
    + "|".join(re.escape(u) for u, _, _ in _UNITS)
    + r")(?![\w/])"
)
_NOUN_RE = re.compile(
    _NUM + r" (?:[a-z-]+ ){0,2}?("
    + "|".join(re.escape(n) for n in sorted(_NOUNS, key=len, reverse=True))
    + r")\b"
)
_UNIT_INFO = {u: (d, f) for u, d, f in _UNITS}

KEYWORDS = [
    "idle", "TDP", "peak", "maximum", "max", "up to", "rated", "typical",
    "per GPU", "per node", "per rack", "per socket", "per port", "per tray",
    "boost", "base", "total", "budget", "raw", "usable", "HBM", "memory",
    "PSU", "power supply", "uplink", "downlink",
]
_KEYWORD_RE = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in sorted(KEYWORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)


def parse_number(text: str) -> float:
    return float(text.replace(",", ""))


def normalize(value: float, unit: str) -> tuple[str, float]:
    """``(dimension, value in the base unit)`` for a unit the scan knows."""
    if unit in _UNIT_INFO:
        dim, factor = _UNIT_INFO[unit]
        return dim, value * factor
    if unit in _NOUNS:
        return "count:" + _NOUNS[unit], value
    return unit, value


def fmt(dim: str, base: float) -> str:
    """Print a normalized value back in a readable unit."""
    steps = {
        "W": [(1e6, "MW"), (1e3, "kW"), (1, "W")],
        "B": [(1e15, "PB"), (1e12, "TB"), (1e9, "GB"), (1, "B")],
        "B/s": [(1e12, "TB/s"), (1e9, "GB/s"), (1, "B/s")],
        "b/s": [(1e12, "Tb/s"), (1e9, "Gb/s"), (1, "b/s")],
        "Hz": [(1e9, "GHz"), (1e6, "MHz"), (1, "Hz")],
        "FLOPS": [(1e15, "PFLOPS"), (1e12, "TFLOPS"), (1, "FLOPS")],
    }.get(dim)
    if steps:
        for factor, name in steps:
            if abs(base) >= factor:
                return f"{base / factor:g} {name}"
    if dim.startswith("count:"):
        return f"{base:g} {dim[6:]}"
    return f"{base:g} {dim}"


# --- vocabulary --------------------------------------------------------------


def load_data(path: pathlib.Path = DATA) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def product_matcher(products: dict[str, list[str]]) -> tuple[re.Pattern, dict[str, str]]:
    alias_to_product: dict[str, str] = {}
    for name, aliases in products.items():
        for alias in [name, *aliases]:
            alias_to_product[alias] = name
    # Longest alias first so "XE9680L" wins over "XE9680" and "GB200 NVL72" over "GB200".
    alternation = "|".join(re.escape(a) for a in sorted(alias_to_product, key=len, reverse=True))
    return re.compile(r"(?<![\w-])(" + alternation + r")(?![\w])"), alias_to_product


# --- reading the tree ----------------------------------------------------------


@dataclass(frozen=True)
class Passage:
    file: str          # repo-relative
    line: int
    text: str
    estimated: bool    # inside a Constant(..., estimated=True)


def _string_value(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts = []
        for v in node.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                parts.append(v.value)
            else:
                parts.append("{}")
        return "".join(parts)
    return None


def _python_passages(path: pathlib.Path, rel: str) -> Iterator[Passage]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return
    estimated_nodes: set[int] = set()
    constant_texts: list[Passage] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "Constant":
            kw = {k.arg: k.value for k in node.keywords if k.arg}
            est = kw.get("estimated")
            is_est = isinstance(est, ast.Constant) and est.value is True
            for sub in ast.walk(node):
                estimated_nodes.add(id(sub)) if is_est else None
            # A constant's own value and unit read as one mention, with its blurb.
            val, unit = kw.get("value"), kw.get("unit")
            if (isinstance(val, ast.Constant) and isinstance(val.value, (int, float))
                    and not isinstance(val.value, bool)
                    and isinstance(unit, ast.Constant) and isinstance(unit.value, str)):
                blurb = _string_value(kw["blurb"]) if "blurb" in kw else ""
                constant_texts.append(Passage(
                    rel, node.lineno, f"{blurb or ''} {val.value:g} {unit.value}".strip(), is_est))
    seen_joined: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            for v in node.values:
                seen_joined.add(id(v))
        if id(node) in seen_joined:
            continue
        text = _string_value(node)
        if text and len(text) >= 8:
            yield Passage(rel, getattr(node, "lineno", 0), text, id(node) in estimated_nodes)
    yield from constant_texts


def _readme_passages(path: pathlib.Path, rel: str) -> Iterator[Passage]:
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            yield Passage(rel, i, line, False)


def component_dirs(root: pathlib.Path = ROOT) -> list[pathlib.Path]:
    names = [c["directory"] for c in json.loads((root / "components.json").read_text())["components"]]
    return sorted({root / n for n in names if (root / n).is_dir()})


def passages(root: pathlib.Path = ROOT) -> Iterator[Passage]:
    for comp in component_dirs(root):
        app = comp / "backend" / "app"
        if app.is_dir():
            for py in sorted(app.glob("*.py")):
                if py.name == "leveling.py":
                    continue
                yield from _python_passages(py, py.relative_to(root).as_posix())
        readme = comp / "README.md"
        if readme.is_file():
            yield from _readme_passages(readme, readme.relative_to(root).as_posix())


# --- mentions ----------------------------------------------------------------


@dataclass(frozen=True)
class Mention:
    product: str
    dim: str
    keyword: str
    value: float
    raw: str
    file: str
    line: int
    estimated: bool
    context: str


_SENTENCE_RE = re.compile(r"(?<=[.;!?])\s+(?=[A-Z(])|\n+")


def _nearest(spans: list[tuple[int, int, str]], start: int, end: int, limit: int) -> str | None:
    best: tuple[int, str] | None = None
    for s, e, name in spans:
        dist = start - e if e <= start else (s - end if s >= end else 0)
        if dist <= limit and (best is None or dist < best[0]):
            best = (dist, name)
    return best[1] if best else None


def mentions(data: dict, root: pathlib.Path = ROOT) -> list[Mention]:
    prod_re, alias_to_product = product_matcher(data["products"])
    out: list[Mention] = []
    for p in passages(root):
        for sentence in _SENTENCE_RE.split(p.text):
            products = [(m.start(), m.end(), alias_to_product[m.group(1)])
                        for m in prod_re.finditer(sentence)]
            if not products:
                continue
            keywords = [(m.start(), m.end(), m.group(1).lower()) for m in _KEYWORD_RE.finditer(sentence)]
            found = [(m, m.group(2)) for m in _UNIT_RE.finditer(sentence)]
            found += [(m, m.group(2)) for m in _NOUN_RE.finditer(sentence)]
            for m, unit in found:
                product = _nearest(products, m.start(), m.end(), WINDOW)
                if product is None:
                    continue
                # A number that is part of a product name ("R760", "H100") is not a quantity.
                if any(s <= m.start() < e for s, e, _ in products):
                    continue
                dim, base = normalize(parse_number(m.group(1)), unit)
                keyword = _nearest(keywords, m.start(), m.end(), 40) or "-"
                keyword = {"maximum": "max", "up to": "max"}.get(keyword, keyword)
                ctx = sentence[max(0, m.start() - 60): m.end() + 40].replace("\n", " ").strip()
                out.append(Mention(product, dim, keyword, base, m.group(0), p.file, p.line,
                                   p.estimated, ctx))
    out.sort(key=lambda x: (x.product, x.dim, x.keyword, x.value, x.file, x.line, x.raw))
    return out


@dataclass
class Cluster:
    product: str
    dim: str
    keyword: str
    items: list[Mention]

    @property
    def sourced_values(self) -> list[float]:
        return sorted({m.value for m in self.items if not m.estimated})

    @property
    def estimated_values(self) -> list[float]:
        return sorted({m.value for m in self.items if m.estimated})

    @property
    def values(self) -> list[float]:
        return sorted({m.value for m in self.items})

    @property
    def components(self) -> list[str]:
        return sorted({m.file.split("/")[0] for m in self.items})

    @property
    def spread(self) -> float:
        vals = [v for v in self.values if v > 0]
        return max(vals) / min(vals) if len(vals) >= 2 else 1.0


def clusters(ms: Iterable[Mention], *, cross_component_only: bool = False) -> list[Cluster]:
    groups: dict[tuple[str, str, str], list[Mention]] = {}
    for m in ms:
        groups.setdefault((m.product, m.dim, m.keyword), []).append(m)
    out = []
    for (product, dim, keyword), items in groups.items():
        c = Cluster(product, dim, keyword, items)
        if len(c.values) < 2:
            continue
        if cross_component_only and len(c.components) < 2:
            continue
        out.append(c)
    # Clusters that span two or more components first: those are the cross-twin
    # questions. Then by spread, widest first.
    out.sort(key=lambda c: (len(c.components) < 2, -c.spread, c.product, c.dim, c.keyword))
    return out


def render_report(cs: list[Cluster], total_mentions: int, registered: int) -> str:
    lines = [
        "# Fact scan",
        "",
        "Generated by `python3 scripts/scan_facts.py` (duet_claw_improvements/DCI-015). "
        "Do not edit by hand.",
        "",
        "Each cluster is one product, one unit dimension and the nearest keyword, with two or "
        "more distinct values. Most clusters are different quantities that the heuristic "
        "grouped together (a power supply rating beside a GPU's power, a scenario's "
        "setting beside a specification). A true disagreement is confirmed against a primary "
        "source and then registered in `scripts/facts.json`, where "
        "`twinkit/tests/test_facts.py` keeps it settled. Values from `Constant(..., "
        "estimated=True)` are listed apart from sourced values.",
        "",
        f"{total_mentions} mentions, {len(cs)} clusters "
        f"({sum(1 for c in cs if len(c.components) >= 2)} across two or more components, listed "
        f"first), {registered} registered facts.",
        "",
    ]
    for c in cs:
        lines.append(f"## {c.product} · {c.dim} · {c.keyword}")
        lines.append("")
        sv = ", ".join(fmt(c.dim, v) for v in c.sourced_values) or "none"
        lines.append(f"Sourced values: {sv}.")
        if c.estimated_values:
            ev = ", ".join(fmt(c.dim, v) for v in c.estimated_values)
            lines.append(f"Estimated values: {ev}.")
        lines.append(f"Components: {', '.join(c.components)}. Spread {c.spread:.3g}x.")
        lines.append("")
        for m in sorted(c.items, key=lambda m: (m.value, m.file, m.line, m.raw)):
            tag = " (estimate)" if m.estimated else ""
            ctx = m.context.replace("|", "/").replace("`", "'")
            lines.append(f"- {fmt(c.dim, m.value)}{tag}: `{m.file}:{m.line}` {ctx}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# --- registered facts --------------------------------------------------------


def _number_in(text: str) -> list[float]:
    return [parse_number(m.group(1)) for m in re.finditer(_NUM, text)]


def check_registry(data: dict, root: pathlib.Path = ROOT) -> list[str]:
    """Problems with the registered facts, as human-readable lines. Empty is good."""
    problems: list[str] = []
    quantities = data.get("quantities", {})
    products = data.get("products", {})
    ids: dict[str, dict] = {}
    for i, f in enumerate(data.get("facts", [])):
        where = f"{f.get('file')} ({f.get('id', f'facts[{i}]')})"
        for key in ("id", "product", "quantity", "value", "unit", "file", "text", "source"):
            if key not in f:
                problems.append(f"{where}: missing '{key}'")
        if "id" in f:
            if f["id"] in ids:
                problems.append(f"{where}: duplicate id '{f['id']}'")
            ids[f["id"]] = f
        if f.get("product") not in products:
            problems.append(f"{where}: product '{f.get('product')}' is not in the vocabulary")
        q = quantities.get(f.get("quantity"))
        if q is None:
            problems.append(f"{where}: quantity '{f.get('quantity')}' is not in the vocabulary")
        if q is not None and "unit" in f and "value" in f:
            dim, _ = normalize(float(f["value"]), f["unit"])
            if dim != q["unit"]:
                problems.append(f"{where}: unit {f['unit']} is not a {q['unit']} quantity")
        path = root / str(f.get("file", ""))
        text = f.get("text", "")
        if not path.is_file():
            problems.append(f"{where}: file does not exist")
        elif text not in path.read_text(encoding="utf-8"):
            problems.append(f"{where}: the registered text is no longer in the file: {text!r}")
        stated = f.get("stated", f.get("value"))
        if text and stated is not None and not any(abs(n - stated) < 1e-9 for n in _number_in(text)):
            problems.append(f"{where}: the registered text does not state {stated}: {text!r}")
    for f in data.get("facts", []):
        sup = f.get("supersedes")
        if sup is not None and sup not in ids:
            problems.append(f"{f.get('file')} ({f.get('id')}): supersedes unknown id '{sup}'")
    groups: dict[tuple[str, str], list[dict]] = {}
    for f in data.get("facts", []):
        groups.setdefault((f.get("product"), f.get("quantity")), []).append(f)
    for (product, quantity), regs in sorted(groups.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]))):
        tol = quantities.get(quantity, {}).get("tolerance", 0)
        superseded = {f.get("supersedes") for f in regs if f.get("supersedes")}
        live = [f for f in regs if f.get("id") not in superseded]
        for a_i, a in enumerate(live):
            for b in live[a_i + 1:]:
                ua, va = normalize(float(a["value"]), a["unit"])
                ub, vb = normalize(float(b["value"]), b["unit"])
                if ua != ub:
                    problems.append(
                        f"{product} / {quantity}: units {a['unit']} and {b['unit']} cannot be "
                        f"compared: {a['file']} and {b['file']}")
                    continue
                if abs(va - vb) <= tol * max(abs(va), abs(vb)):
                    continue
                if a.get("vendorConflict") and b.get("vendorConflict"):
                    continue
                problems.append(
                    f"{product} / {quantity} disagrees: {a['value']} {a['unit']} at "
                    f"{a['file']} ({a['id']}) and {b['value']} {b['unit']} at {b['file']} "
                    f"({b['id']})")
    return problems


# --- command line ------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=str(REPORT), help="report path, '-' for stdout")
    ap.add_argument("--check", action="store_true", help="check the registered facts only")
    ap.add_argument("--product", help="print every mention of one product (alias or name)")
    ap.add_argument("--cross", action="store_true",
                    help="only clusters whose mentions span two or more components")
    args = ap.parse_args(argv)
    data = load_data()
    if args.check:
        problems = check_registry(data)
        for p in problems:
            print(p)
        print(f"{len(data.get('facts', []))} registered facts, {len(problems)} problems")
        return 1 if problems else 0
    ms = mentions(data)
    if args.product:
        _, alias_to_product = product_matcher(data["products"])
        want = alias_to_product.get(args.product, args.product)
        for m in ms:
            if m.product == want:
                tag = " (estimate)" if m.estimated else ""
                print(f"{m.dim:10} {m.keyword:10} {fmt(m.dim, m.value):>12}{tag}  "
                      f"{m.file}:{m.line}  {m.context}")
        return 0
    cs = clusters(ms, cross_component_only=args.cross)
    report = render_report(cs, len(ms), len(data.get("facts", [])))
    if args.out == "-":
        sys.stdout.write(report)
    else:
        out = pathlib.Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report, encoding="utf-8")
        print(f"wrote {out} ({len(cs)} clusters from {len(ms)} mentions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
