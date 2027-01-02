#!/usr/bin/env python3
"""Which components a pull request opens in a real browser (IMP-1209).

    python3 scripts/smoke_sample.py --base origin/main              # names, one per line
    python3 scripts/smoke_sample.py --base origin/main --shard 2/4  # only that shard's

The list is a fixed sample of five, one of each kind of app, and then every
component whose own files differ from --base. At most LIMIT components are
opened, so that a change to every twin does not take hours. The ones left out
are named on standard error: run them with `scripts/smoke.sh <Component>`.
With no --base it is the fixed sample alone.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

#: GPU has its own design, PowerStore the narrated pattern, the R760 thermal app
#: sliders and labs, PeakShift the one-idea page and compose two engines at once.
SAMPLE = ["GPU", "DellPowerStore", "DellPowerEdgeR760Thermal", "DellPeakShift", "compose"]
LIMIT = 32


def runnable() -> dict[str, str]:
    """Directory to name, for every component that has a smoke manifest."""
    rows = json.loads((ROOT / "components.json").read_text())["components"]
    return {c["directory"]: c["name"] for c in rows
            if c["backendPort"] and (ROOT / c["directory"] / "frontend" / "smoke.json").is_file()}


def choose(changed: list[str], apps: dict[str, str], limit: int = LIMIT) -> tuple[list[str], list[str]]:
    """(the components to open, the changed ones that do not fit)."""
    touched = sorted({apps[d] for d in (path.split("/", 1)[0] for path in changed) if d in apps} - set(SAMPLE))
    room = limit - len(SAMPLE)
    return SAMPLE + touched[:room], touched[room:]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base")
    ap.add_argument("--shard", default="1/1")
    args = ap.parse_args()
    changed: list[str] = []
    if args.base:
        # Markdown alone changes nothing a browser shows.
        changed = [p for p in subprocess.run(["git", "diff", "--name-only", f"{args.base}...HEAD"], cwd=ROOT, check=True,
                                             capture_output=True, text=True).stdout.splitlines() if not p.endswith(".md")]
    chosen, left = choose(changed, runnable())
    if left:
        print(f"{len(left)} changed components are not opened here (limit {LIMIT}): {' '.join(left)}", file=sys.stderr)
    index, total = (int(n) for n in args.shard.split("/"))
    print("\n".join(chosen[index - 1::total]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
