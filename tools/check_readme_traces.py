#!/usr/bin/env python3
"""Check the READMEs' trace tables against the engines (DCI-325).

Many twins carry a ``## The trace`` section in their README with a table of
the figures the engine produces, step by step. Goldens pin an engine against
itself, so a change that moves a number updates the golden and leaves the
README quietly wrong. This tool reads each table, runs the twin's pure
``simulate()`` in-process, and reports every cell that disagrees, with the
twin, row, column, README value and engine value.

    python3 tools/check_readme_traces.py                 # every twin; exit 1 on a mismatch
    python3 tools/check_readme_traces.py DellPowerScaleH710 NvidiaMIG
    python3 tools/check_readme_traces.py --report-only   # print the same, always exit 0
    python3 tools/check_readme_traces.py --strict        # a table with no key also fails
    python3 tools/check_readme_traces.py --list          # one line per twin: its status

What it reads
-------------
``tools/readme_traces.json`` holds one key per twin (one registry in ``tools/``
rather than a file beside each README, so adding a check never touches a
component directory)::

    "DellPowerScaleH710": {
      "call": {"function": "simulate", "kwargs": {}},
      "row_key": {"column": "Phase", "by": "phase"},
      "complete": true,
      "columns": {
        "Day":          {"field": "elapsed_days"},
        "Pool":         {"field": "file_pool", "map": {"H710": "h710"}},
        "Read ceiling": {"field": "read_mbps"},
        "Bound by":     {"field": "read_limiter"}
      }
    }

``call``      only ``simulate`` may be named; ``kwargs`` are JSON scalars passed
              as keyword arguments. Nothing in the key is evaluated.
``row_key``   the column that names a row, and whether it holds a step number
              (``"by": "step"``; ``1 to 6`` expands to those steps) or a phase
              name (``"by": "phase"``; the row then speaks for every step of
              that phase, or with ``"pick": "first"`` / ``"last"`` for one).
``complete``  true: every step (or phase) of the trace must have a row, bar
              the ones listed in ``except``.
``columns``   every column of the table but the row key must be named. Each is
              one of:

              ``{"skip": "why"}``                      prose; not compared
              ``{"field": "a.b"}``                     one value
              ``{"field": "xs", "split": " / "}``      the cell's parts against a list
              ``{"fields": ["a", "b"], "split": " / "}``  the cell's parts against fields
              ``{"field": "loads.*.demand", "split": ", "}``  ``*`` gathers a list

              with the options ``map`` (README text to engine value),
              ``ignore`` (parts of a split cell that state nothing, such as a
              dash), ``same_as`` (a whole cell such as ``all`` meaning "equal
              to this other field"), ``prefix`` (a split cell may state only
              the first of its fields) and ``negative_suffix`` (``25 W over``
              with ``"over"`` is the engine's -25).
``allow``     ``[{"row", "column", "reason"}]``: a known disagreement, waiting
              for whoever owns the README. It is printed on every run, and an
              entry that no longer disagrees fails the run, so the list cannot
              rot.
``unchecked`` a reason, in place of everything else, for a table this tool
              does not read (rows that are scenarios, not steps).

How a cell is compared
----------------------
Backticks, bold marks and a trailing parenthesis (``(modelled)``,
``(estimate)``) are dropped; ``map`` is tried on what is left. A number is read
with its thousands separators and without its unit, and must equal the
engine's value rounded to the places the README shows (so a whole number in the
engine must be that number exactly, and 346.58 may be written 346.6 or 347). A blank cell states nothing and is skipped. In a row
that covers several steps, ``64 to 640 GB`` is the first and last step's value,
a comma list as long as the row is one value a step, and anything else must
hold on every step.

A README table without a key is reported as *unchecked*: a warning, not a
failure, unless ``--strict``. A README with the heading and no table has
nothing to check and is listed as such.

The engines are imported the way the root ``pytest`` does it: every backend's
package is called ``app``, so ``twinkit.testing.claim_backend`` lends the name
to one backend at a time and hands it back.
"""

from __future__ import annotations

import importlib
import json
import os
import re
import sys
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "tools" / "readme_traces.json"
HEADING = re.compile(r"^## The trace\b[^\n]*\n", re.M)
ALLOWED_CALLS = ("simulate",)
NUMBER = re.compile(r"^[-+−]?(?:\d[\d,]*)?\.?\d+")


class KeyError_(ValueError):
    """The key for a twin does not fit its README or its engine."""


# ---- the README side ---------------------------------------------------------

@dataclass
class Table:
    header: list[str]
    rows: list[list[str]]


def split_row(line: str) -> list[str]:
    cells = re.split(r"(?<!\\)\|", line.strip())
    return [c.strip().replace("\\|", "|") for c in cells[1:-1]]


def trace_table(readme: str) -> Table | None:
    """The first markdown table under ``## The trace``, or None.

    Returns None both when the heading is missing and when the section holds
    no table; :func:`has_trace_heading` tells the two apart."""
    m = HEADING.search(readme)
    if not m:
        return None
    rest = readme[m.end():]
    nxt = re.search(r"^## ", rest, re.M)
    lines, started = [], False
    for line in (rest[: nxt.start()] if nxt else rest).splitlines():
        if line.lstrip().startswith("|"):
            lines.append(line)
            started = True
        elif started:
            break
    if len(lines) < 3 or not re.fullmatch(r"[\s|:-]+", lines[1]):
        return None
    header = split_row(lines[0])
    rows = [split_row(line) for line in lines[2:]]
    for r in rows:
        if len(r) != len(header):
            raise KeyError_(f"a table row has {len(r)} cells, the header has {len(header)}: {r}")
    return Table(header, rows)


def has_trace_heading(readme: str) -> bool:
    return bool(HEADING.search(readme))


def clean(cell: str) -> str:
    """A cell without its markdown and without a trailing aside in brackets."""
    text = cell.replace("`", "").replace("**", "").strip()
    text = re.sub(r"\s*\([^()]*\)\s*$", "", text)
    return text.strip()


def read_number(text: str) -> tuple[float, int] | None:
    """(value, decimal places shown) for text that starts with a number."""
    m = NUMBER.match(text.strip())
    if not m:
        return None
    raw = m.group(0).replace(",", "").replace("−", "-")
    places = len(raw.split(".")[1]) if "." in raw else 0
    return float(raw), places


def expand_steps(key: str) -> list[int] | None:
    """``7`` is [7]; ``1 to 6`` is [1..6]; anything else is None."""
    text = clean(key)
    if re.fullmatch(r"\d+", text):
        return [int(text)]
    m = re.fullmatch(r"(\d+)\s*(?:to|–|-)\s*(\d+)", text)
    if m and int(m[1]) <= int(m[2]):
        return list(range(int(m[1]), int(m[2]) + 1))
    return None


def spread(text: str, count: int) -> list[str]:
    """One README value for each of ``count`` steps of a row.

    ``64 to 640 GB`` gives the ends and leaves the middle unstated (None);
    a comma list as long as the row gives one a step; otherwise every step
    carries the same value."""
    if count == 1:
        return [text]
    m = re.fullmatch(r"(.+?)\s+to\s+(.+)", text)
    if m and read_number(m[1]) and read_number(m[2]):
        return [m[1]] + [None] * (count - 2) + [m[2]]  # type: ignore[list-item]
    parts = [p.strip() for p in text.split(",")]
    if len(parts) == count and all(read_number(p) for p in parts):
        return parts
    return [text] * count


# ---- the engine side ---------------------------------------------------------

@contextmanager
def holding_app(twin: str):
    """Hold the name ``app`` for this twin's backend, then hand it back."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from twinkit import testing as tk

    previous = tk._OWNER[0]
    path = list(sys.path)
    tk.claim_backend(str(ROOT / twin / "backend" / "conftest.py"))
    try:
        yield
    finally:
        if previous is not None:
            tk.claim_backend(os.path.join(previous, "conftest.py"))
        sys.path[:] = path


def run_engine(twin: str, call: dict) -> list[dict]:
    """The twin's trace as plain dicts, one a step."""
    function = call.get("function", "simulate")
    kwargs = call.get("kwargs", {})
    if function not in ALLOWED_CALLS:
        raise KeyError_(f"call names {function!r}; only {', '.join(ALLOWED_CALLS)} may be called")
    if not isinstance(kwargs, dict) or not all(
            isinstance(v, (str, int, float, bool)) or v is None for v in kwargs.values()):
        raise KeyError_("call.kwargs must be a flat object of JSON scalars")
    with holding_app(twin):
        engine = importlib.import_module("app.engine")
        steps = getattr(engine, function)(**kwargs)
        return [s.model_dump() if hasattr(s, "model_dump") else dict(s) for s in steps]


def lookup(state: Any, path: str) -> Any:
    """``a.b`` walks dicts and list indices; ``*`` gathers one value per item."""
    parts = path.split(".")
    for i, part in enumerate(parts):
        if part == "*":
            rest = ".".join(parts[i + 1:])
            return [lookup(item, rest) if rest else item for item in state]
        if isinstance(state, list):
            state = state[int(part)]
        elif isinstance(state, dict) and part in state:
            state = state[part]
        else:
            raise KeyError_(f"the engine's step has no field {path!r}")
    return state


# ---- comparing -----------------------------------------------------------------

@dataclass
class Finding:
    twin: str
    row: str
    column: str
    readme: str
    engine: str
    step: int | None = None

    def line(self) -> str:
        at = f" (step {self.step})" if self.step is not None else ""
        return f"{self.twin} | row {self.row}{at} | {self.column} | README: {self.readme} | engine: {self.engine}"


@dataclass
class Result:
    twin: str
    status: str                       # checked, unchecked, declared, no-table, error
    note: str = ""
    cells: int = 0
    skipped: int = 0
    mismatches: list[Finding] = field(default_factory=list)
    allowed: list[tuple[Finding, str]] = field(default_factory=list)
    stale_allow: list[str] = field(default_factory=list)


def agrees(text: str, value: Any, spec: dict) -> bool:
    """Does one README value state what the engine holds?"""
    cleaned = clean(text)
    mapping = {str(k).casefold(): v for k, v in spec.get("map", {}).items()}
    if cleaned.casefold() in mapping:
        return mapping[cleaned.casefold()] == value
    if isinstance(value, bool):
        return cleaned.casefold() in ({"yes", "true"} if value else {"no", "false"})
    if isinstance(value, (int, float)):
        negative = spec.get("negative_suffix")
        if negative and cleaned.casefold().endswith(" " + negative.casefold()):
            cleaned, sign = cleaned[: -len(negative)].strip(), -1.0   # "25 W over" is 25 W short
        else:
            sign = 1.0
        number = read_number(cleaned)
        if number is None:
            return False
        shown, places = number[0] * sign, number[1]
        if places == 0 and float(value) == int(value):
            return shown == value
        return round(float(value), places) == round(shown, places)
    return cleaned.casefold() == str(value).casefold()


def compare_cell(text: str, state: dict, spec: dict, others: dict) -> tuple[bool, str] | None:
    """(agrees, what the engine holds) for one cell on one step; None if unstated."""
    cleaned = clean(text)
    same_as = {str(k).casefold(): v for k, v in spec.get("same_as", {}).items()}
    if "fields" in spec:
        values = [lookup(state, f) for f in spec["fields"]]
    else:
        values = lookup(state, spec["field"])
    if cleaned.casefold() in same_as:
        other = lookup(state, same_as[cleaned.casefold()])
        return other == values, json.dumps(values)
    if "split" in spec:
        parts = [p.strip() for p in cleaned.split(spec["split"])]
        if spec.get("prefix") and isinstance(values, list):
            values = values[: len(parts)]   # a cell may state only the first of its fields
        if not isinstance(values, list) or len(parts) != len(values):
            return False, json.dumps(values)
        ignore = set(spec.get("ignore", []))
        ok = all(p in ignore or agrees(p, v, spec) for p, v in zip(parts, values))
        return ok, json.dumps(values)
    return agrees(cleaned, values, spec), json.dumps(values)


def check_twin(twin: str, key: dict | None, readme: str) -> Result:
    if not has_trace_heading(readme):
        return Result(twin, "no-table", "no '## The trace' heading")
    table = trace_table(readme)
    if table is None:
        if key is not None:
            return Result(twin, "error", "the registry has a key, but the README has no table under '## The trace'")
        return Result(twin, "no-table", "the section has no table")
    if key is None:
        return Result(twin, "unchecked", f"a {len(table.rows)}-row table and no key in tools/readme_traces.json")
    if "unchecked" in key:
        return Result(twin, "declared", str(key["unchecked"]))

    row_key = key["row_key"]
    columns = key["columns"]
    unknown = sorted(set(columns) - set(table.header))
    unnamed = sorted(set(table.header) - set(columns) - {row_key["column"]})
    if row_key["column"] not in table.header:
        raise KeyError_(f"row_key column {row_key['column']!r} is not in the table: {table.header}")
    if unknown or unnamed:
        raise KeyError_(f"columns in the key but not the table: {unknown}; in the table but not the key: {unnamed}")

    trace = run_engine(twin, key.get("call", {}))
    result = Result(twin, "checked")
    allow = {(str(a["row"]), a["column"]): a["reason"] for a in key.get("allow", [])}
    used_allow: set[tuple[str, str]] = set()
    covered: set[int] = set()
    at = table.header.index(row_key["column"])

    def report(finding: Finding) -> None:
        tag = (finding.row, finding.column)
        if tag in allow:
            used_allow.add(tag)
            result.allowed.append((finding, allow[tag]))
        else:
            result.mismatches.append(finding)

    for row in table.rows:
        name = clean(row[at])
        if row_key["by"] == "step":
            steps = expand_steps(row[at])
            if steps is None or steps[-1] >= len(trace):
                report(Finding(twin, name, row_key["column"], row[at], f"a trace of {len(trace)} steps (0 to {len(trace) - 1})"))
                continue
        else:
            steps = [i for i, s in enumerate(trace) if str(s.get("phase")) == name]
            if not steps:
                phases = list(dict.fromkeys(str(s.get("phase")) for s in trace))
                report(Finding(twin, name, row_key["column"], row[at], "phases " + ", ".join(phases)))
                continue
            covered.update(steps)   # the row speaks for the phase, whichever step is compared
            pick = row_key.get("pick", "each")
            steps = steps[:1] if pick == "first" else steps[-1:] if pick == "last" else steps
        covered.update(steps)
        for column, cell in zip(table.header, row):
            if column == row_key["column"]:
                continue
            spec = columns[column]
            if "skip" in spec or not cell.strip():
                result.skipped += 1
                continue
            texts = spread(clean(cell), len(steps)) if row_key["by"] == "step" else [clean(cell)] * len(steps)
            for step, text in zip(steps, texts):
                if text is None:
                    continue
                result.cells += 1
                verdict = compare_cell(text, trace[step], spec, columns)
                if verdict and not verdict[0]:
                    report(Finding(twin, name, column, cell, verdict[1], step))
                    break   # one finding a cell is enough

    if key.get("complete"):
        skip = set(key.get("except", []))
        if row_key["by"] == "step":
            missing = [str(i) for i in range(len(trace)) if i not in covered and str(i) not in skip]
        else:
            missing = list(dict.fromkeys(
                str(s.get("phase")) for i, s in enumerate(trace)
                if i not in covered and str(s.get("phase")) not in skip))
        for m in missing:
            report(Finding(twin, m, row_key["column"], "no row", f"the trace has {row_key['by']} {m}"))

    result.stale_allow = [f"{twin}: allow entry for row {r!r}, column {c!r} no longer disagrees; remove it"
                          for (r, c) in allow if (r, c) not in used_allow]
    return result


# ---- the run ---------------------------------------------------------------------

def load_registry(path: Path = REGISTRY) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["twins"]


def twins_with_a_trace_section(root: Path = ROOT) -> list[str]:
    return sorted(p.parent.name for p in root.glob("*/README.md")
                  if has_trace_heading(p.read_text(encoding="utf-8")))


def check_all(names: list[str] | None = None, registry: dict | None = None, root: Path = ROOT) -> list[Result]:
    registry = load_registry() if registry is None else registry
    found = twins_with_a_trace_section(root)
    todo = names or sorted(set(found) | set(registry))
    results = []
    for twin in todo:
        readme = root / twin / "README.md"
        if not readme.exists():
            results.append(Result(twin, "error", "the registry names a twin with no README.md"))
            continue
        try:
            results.append(check_twin(twin, registry.get(twin), readme.read_text(encoding="utf-8")))
        except KeyError_ as e:
            results.append(Result(twin, "error", str(e)))
        except Exception as e:  # an engine that will not import or run is a finding, not a crash
            results.append(Result(twin, "error", f"{type(e).__name__}: {e}"))
    return results


def failed(results: list[Result], strict: bool = False) -> bool:
    return any(r.mismatches or r.stale_allow or r.status == "error" or (strict and r.status == "unchecked")
               for r in results)


def print_report(results: list[Result], listing: bool = False) -> None:
    mismatches = [f for r in results for f in r.mismatches]
    if mismatches:
        print("README trace tables that disagree with the engine:")
        print("twin | row | column | README | engine")
        for f in mismatches:
            print("  " + f.line())
    for r in results:
        if r.status == "error":
            print(f"ERROR {r.twin}: {r.note}")
        for line in r.stale_allow:
            print("STALE " + line)
    allowed = [(f, why) for r in results for f, why in r.allowed]
    if allowed:
        print("Known disagreements (allow-listed, waiting for the README's owner):")
        for f, why in allowed:
            print(f"  {f.line()} | {why}")
    unchecked = [r for r in results if r.status == "unchecked"]
    if unchecked:
        print("Unchecked (a table with no key): " + ", ".join(r.twin for r in unchecked))
    if listing:
        for r in results:
            detail = (f"{r.cells} cells compared, {r.skipped} skipped, {len(r.mismatches)} mismatched, "
                      f"{len(r.allowed)} allow-listed") if r.status == "checked" else r.note
            print(f"{r.status:9} {r.twin}: {detail}")
    checked = [r for r in results if r.status == "checked"]
    print(f"{len(checked)} table(s) checked, {sum(r.cells for r in checked)} cells compared, "
          f"{len(mismatches)} mismatch(es), {len(allowed)} allow-listed, {len(unchecked)} unchecked, "
          f"{sum(1 for r in results if r.status == 'declared')} declared out of scope, "
          f"{sum(1 for r in results if r.status == 'no-table')} with the heading and no table")


def main(argv: list[str]) -> int:
    flags = {a for a in argv if a.startswith("--")}
    names = [a for a in argv if not a.startswith("--")]
    odd = flags - {"--report-only", "--strict", "--list"}
    if odd:
        print("unknown option: " + ", ".join(sorted(odd)))
        return 2
    results = check_all(names or None)
    print_report(results, listing="--list" in flags)
    if "--report-only" in flags:
        return 0
    return 1 if failed(results, strict="--strict" in flags) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
