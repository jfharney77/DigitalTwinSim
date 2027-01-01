#!/usr/bin/env python3
"""The Twins tab of the Dell product sheet, made from the repo (IMP-268).

The sheet lists every working Dell twin with the products it covers. Its rows come
from ``components.json`` (which twins exist, and their area) and ``dell_coverage.json``
(which products each covers), so that a new twin cannot be forgotten.

    python3 scripts/dell_sheet.py                       # the rows, as CSV, to paste into the sheet
    python3 scripts/dell_sheet.py --counts              # how many, by kind and by area
    python3 scripts/dell_sheet.py --check               # does every working Dell twin say what it covers?
    python3 scripts/dell_sheet.py --compare twins.csv   # what differs from an exported Twins tab

``--check`` and ``--compare`` exit 1 when something differs.
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEAD = ["Twin", "What it covers", "Kind", "Area"]


def dell_twins(components: list[dict]) -> dict[str, dict]:
    """The Dell components that run; specs without an app are not on the sheet."""
    return {c["name"]: c for c in components if c["name"].startswith("Dell") and c.get("frontendPort")}


def missing(components: list[dict], coverage: dict[str, dict]) -> list[str]:
    """One line for each twin that says nothing of what it covers, or entry without a twin."""
    twins = dell_twins(components)
    return ([f"{n}: a working Dell twin with no entry in dell_coverage.json" for n in sorted(set(twins) - set(coverage))]
            + [f"{n}: in dell_coverage.json, and no such working twin" for n in sorted(set(coverage) - set(twins))])


def rows(components: list[dict], coverage: dict[str, dict]) -> list[list[str]]:
    twins = dell_twins(components)
    return [[n, ", ".join(coverage[n]["covers"]), coverage[n]["kind"], twins[n]["family"]]
            for n in sorted(set(twins) & set(coverage), key=str.lower)]


def differences(ours: list[list[str]], sheet: list[list[str]]) -> list[str]:
    """What the exported tab says differently, twin by twin."""
    body = [[c.strip() for c in r[:4]] for r in sheet if any(c.strip() for c in r)]
    if not body or body[0] != HEAD:
        return [f"the export does not start with the columns {', '.join(HEAD)}"]
    theirs = {r[0]: r for r in body[1:]}
    mine = {r[0]: r for r in ours}
    out = [f"{n}: missing from the sheet" for n in mine if n not in theirs]
    out += [f"{n}: on the sheet, and not a working Dell twin" for n in theirs if n not in mine]
    for n, r in mine.items():
        for column, a, b in zip(HEAD[1:], r[1:], theirs.get(n, r)[1:]):
            if a != b:
                out.append(f"{n}: {column} is {b!r} on the sheet and {a!r} here")
    repeated = [n for n, k in collections.Counter(r[0] for r in body[1:]).items() if k > 1]
    return out + [f"{n}: on the sheet more than once" for n in repeated]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group()
    what.add_argument("--counts", action="store_true")
    what.add_argument("--check", action="store_true")
    what.add_argument("--compare", metavar="CSV", type=pathlib.Path)
    args = ap.parse_args(argv)
    components = json.loads((ROOT / "components.json").read_text(encoding="utf-8"))["components"]
    coverage = json.loads((ROOT / "dell_coverage.json").read_text(encoding="utf-8"))["twins"]
    found = missing(components, coverage)
    made = rows(components, coverage)
    if args.compare:
        with args.compare.open(newline="", encoding="utf-8-sig") as f:
            found += differences(made, list(csv.reader(f)))
    elif args.counts:
        for i in (2, 3):
            print(f"By {HEAD[i].lower()}:")
            for k, n in collections.Counter(r[i] for r in made).most_common():
                print(f"  {n:>4}  {k}")
    elif not args.check:
        csv.writer(sys.stdout, lineterminator="\n").writerows([HEAD, *made])
    print("\n".join(found) or f"{len(made)} Dell twins, nothing missing", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
