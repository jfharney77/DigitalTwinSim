#!/usr/bin/env python3
"""List the prices quoted in twin copy that are due a second look (DCI-315).

price_watch.json records each shelf, list, launch or subscription price a twin
states, where and when it was seen, and when to look again. Like
status_watch.py this only reminds: it reads no shop, and the copy is corrected
by hand. An entry with a ``drift`` is one where a different price has already
been seen; those are always listed until the copy is corrected.

    python3 scripts/price_watch.py            # what is due, and known drift
    python3 scripts/price_watch.py --all      # every entry, soonest first
    python3 scripts/price_watch.py --strict   # exit 1 if anything is more
                                              # than 120 days overdue (for a
                                              # scheduled job, never a merge)
    python3 scripts/price_watch.py --check    # exit 1 if a registered price is
                                              # gone from a file that stated it;
                                              # also reports dollar amounts with
                                              # no entry (a hint, never a failure)
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAX_OVERDUE_DAYS = 120
KINDS = ("retail", "list", "launch", "subscription")
#: "$1,099.99", "$599"; not "$20 billion", which is no shelf price.
AMOUNT = re.compile(r"\$\d[\d,]*(?:\.\d+)?(?<!,)(?!\s*(?:billion|million))(?![\d.]*\d)")


def load(root: pathlib.Path = ROOT) -> list[dict]:
    return json.loads((root / "price_watch.json").read_text(encoding="utf-8"))["entries"]


def overdue_days(entry: dict, today: datetime.date) -> int:
    return (today - datetime.date.fromisoformat(entry["recheckBy"])).days


def due(entries: list[dict], today: datetime.date) -> list[dict]:
    return [e for e in entries if overdue_days(e, today) >= 0]


def stale(entries: list[dict], today: datetime.date) -> list[dict]:
    return [e for e in entries if overdue_days(e, today) > MAX_OVERDUE_DAYS]


def amounts(text: str) -> set[str]:
    """Whole dollar amounts in the text: "$599.99" does not contain "$599"."""
    return set(AMOUNT.findall(text))


def orphans(entries: list[dict], root: pathlib.Path = ROOT) -> list[str]:
    """Registered prices no longer printed in a file that should state them."""
    problems = []
    for e in entries:
        for name in e["statedIn"]:
            path = root / e["twin"] / name
            if not path.is_file():
                problems.append(f"{e['twin']}/{name}: no such file")
            elif e["stated"] not in amounts(path.read_text(encoding="utf-8")):
                problems.append(f"{e['twin']}/{name}: no longer states {e['stated']} ({e['product']})")
    return problems


def unregistered(entries: list[dict], root: pathlib.Path = ROOT) -> dict[str, list[str]]:
    """Dollar amounts in each twin's README and backend with no entry."""
    known: dict[str, set[str]] = {}
    for e in entries:
        known.setdefault(e["twin"], set()).add(e["stated"])
    found = {}
    for readme in sorted(root.glob("*/README.md")):
        twin = readme.parent
        app = twin / "backend" / "app"
        if not app.is_dir():
            continue
        seen: set[str] = set()
        for path in [readme, *sorted(app.glob("*.py"))]:
            seen |= amounts(path.read_text(encoding="utf-8"))
        extra = seen - known.get(twin.name, set())
        if extra:
            found[twin.name] = sorted(extra, key=lambda a: float(a[1:].replace(",", "")))
    return found


def main(argv: list[str] | None = None, root: pathlib.Path = ROOT,
         today: datetime.date | None = None) -> int:
    parser = argparse.ArgumentParser(description="List quoted prices that are due a second look.")
    parser.add_argument("--all", action="store_true", help="every entry, soonest first")
    parser.add_argument("--strict", action="store_true",
                        help=f"exit 1 if anything is more than {MAX_OVERDUE_DAYS} days overdue")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if a registered price is gone from the copy")
    args = parser.parse_args(argv)
    today = today or datetime.date.today()
    entries = sorted(load(root), key=lambda e: e["recheckBy"])

    if args.check:
        problems = orphans(entries, root)
        for p in problems:
            print(p, file=sys.stderr)
        extra = unregistered(entries, root)
        if extra:
            print("dollar amounts with no entry (report only; many are not shelf prices):")
            for twin, found in extra.items():
                print(f"  {twin}: {', '.join(found[:8])}" + (f" and {len(found) - 8} more" if len(found) > 8 else ""))
        print(f"{len(entries)} registered prices, {len(problems)} missing from the copy")
        if problems:
            return 1
    else:
        show = entries if args.all else due(entries, today)
        for e in show:
            days = overdue_days(e, today)
            when = f"due {e['recheckBy']}" + (f", {days} days ago" if days > 0 else "")
            print(f"{e['twin']}  ({when}; last checked {e['checked']})\n"
                  f"    {e['product']}: {e['stated']}, {e['kind']}; {e['seenAt']}")
        if not show:
            print(f"nothing due as of {today}")
        drifted = [e for e in entries if e.get("drift")]
        if drifted:
            print("\ncopy known to differ from a later price:")
            for e in drifted:
                d = e["drift"]
                print(f"  {e['twin']}: states {e['stated']}; {d['seen']} seen {d['date']} ({d['where']})")

    late = stale(entries, today)
    if args.strict and late:
        print(f"\nmore than {MAX_OVERDUE_DAYS} days overdue: "
              f"{', '.join(sorted({e['twin'] for e in late}))}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
