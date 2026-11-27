#!/usr/bin/env python3
"""List the announced-product claims that are due a second look.

status_watch.json records every claim a twin makes about a product that was
announced, not shipping, or of unconfirmed status when the twin was written.
This prints the entries whose ``recheckBy`` date has passed. It reminds and
nothing more: checking a status is web research, and the copy is corrected by
hand.

    python3 scripts/status_watch.py            # what is due today
    python3 scripts/status_watch.py --all       # every entry, soonest first
    python3 scripts/status_watch.py --strict    # exit 1 if anything is more
                                                # than 120 days overdue (for a
                                                # scheduled job, never a merge)
"""

from __future__ import annotations

import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAX_OVERDUE_DAYS = 120


def load() -> list[dict]:
    return json.loads((ROOT / "status_watch.json").read_text())["entries"]


def overdue_days(entry: dict, today: datetime.date) -> int:
    return (today - datetime.date.fromisoformat(entry["recheckBy"])).days


def main() -> int:
    today = datetime.date.today()
    entries = sorted(load(), key=lambda e: e["recheckBy"])
    show = entries if "--all" in sys.argv else [e for e in entries if overdue_days(e, today) >= 0]
    for e in show:
        days = overdue_days(e, today)
        when = f"due {e['recheckBy']}" + (f", {days} days ago" if days > 0 else "")
        print(f"{e['twin']}  ({when}; last checked {e['checked'] or 'not recorded'})\n    {e['claim']}")
    if not show:
        print(f"nothing due as of {today}")
    stale = [e["twin"] for e in entries if overdue_days(e, today) > MAX_OVERDUE_DAYS]
    if "--strict" in sys.argv and stale:
        print(f"\nmore than {MAX_OVERDUE_DAYS} days overdue: {', '.join(stale)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
