#!/usr/bin/env python3
"""Write ``backend/app/lc_settle_tables.py`` from ``twinkit.lcresponse``
(DCI-313, the per-frame settle time).

    python3 NvidiaGSync/scripts/gen_lc_settle.py           # rewrite
    python3 NvidiaGSync/scripts/gen_lc_settle.py --check   # fail if it would change

For every frame of the three traces this twin serves, each frame taken as
one grey step from rest, the director model is run for the frame's own hold
(scan start to the next scan start, from ``engine.present_variable``) at the
drive each overdrive policy would choose, then at the target's own voltage
until the pixel settles. The answers are keyed by ``(expected hold, hold)``
in ticks so the module serving them only looks them up.
"""

from __future__ import annotations

import pprint
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "NvidiaGSync" / "backend"))

from twinkit import lcresponse as lc  # noqa: E402

from app.engine import ALL_FRAMES, SCAN_TICKS, TICKS_PER_MS  # noqa: E402
from app.overdrive import scan_gaps  # noqa: E402
from app.scenarios import ALL_FRAMES as FLOOR_FRAMES, BLUR_CLIFF_FRAMES  # noqa: E402

OUT = ROOT / "NvidiaGSync" / "backend" / "app" / "lc_settle_tables.py"
LEVELS = (0, 63, 127, 191, 255)
#: The grey steps served: a dark rise, a mid rise, black to white, white to black.
TRANSITIONS = [(0, 63), (63, 127), (0, 255), (255, 0)]

TRACES = {
    "frames": ALL_FRAMES,
    "below-the-floor": FLOOR_FRAMES,
    "blur-cliff": [d for _, batch in BLUR_CLIFF_FRAMES for d in batch],
}


def r(x, n=3):
    return round(x, n) + 0.0


def pairs() -> list[tuple[int | None, int]]:
    """Every ``(expected hold, hold)`` the three policies meet, in ticks.
    ``None`` is overdrive off."""
    out: set[tuple[int | None, int]] = set()
    for frames in TRACES.values():
        for before, after in scan_gaps(frames):
            if after is None:
                continue
            out.update({(None, after), (SCAN_TICKS, after), (before, after)})
    return sorted(out, key=lambda p: (-1 if p[0] is None else p[0], p[1]))


def build() -> dict:
    panel = lc.Panel(lc.BASELINE, LEVELS)
    wanted = pairs()
    expected = sorted({e for e, _ in wanted if e is not None})
    out = {}
    for a, b in TRANSITIONS:
        key = f"{a}-{b}"
        volts = {e: panel.overdrive_voltage(a, b, e / TICKS_PER_MS / 1000) for e in expected}
        rows = {}
        for e, h in wanted:
            v, ok = (panel.volts[b], True) if e is None else volts[e]
            s = lc.settle(panel, a, b, v, h / TICKS_PER_MS / 1000)
            rows[(e, h)] = dict(
                volts=r(v), reachable=ok, settle_ms=r(s.settle_ms, 2),
                overshoot=r(s.overshoot_of_white, 2),
                at_next_scan=r(s.at_next_scan_of_white, 2),
                in_hold=s.settled_in_hold,
            )
        out[key] = dict(
            start=a, end=b,
            start_of_white=r(panel.t[a] / panel.white * 100, 2),
            target_of_white=r(panel.t[b] / panel.white * 100, 2),
            rows=rows,
        )
    return out


HEADER = '''"""Per-frame settle times for the strip (DCI-313). **Generated** by
``NvidiaGSync/scripts/gen_lc_settle.py`` from ``twinkit.lcresponse`` over this
twin's three traces; do not edit. Keys of ``rows`` are ``(expected hold, hold)``
in ticks, ``None`` for overdrive off. Every figure comes from estimated cell
constants, not from a monitor."""

SETTLE = '''


def text() -> str:
    return HEADER + pprint.pformat(build(), width=100, sort_dicts=False) + "\n"


def main(argv) -> int:
    new = text()
    if "--check" in argv:
        if OUT.read_text() != new:
            print("lc_settle_tables.py is stale: run NvidiaGSync/scripts/gen_lc_settle.py")
            return 1
        print("lc_settle_tables.py is current")
        return 0
    OUT.write_text(new)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
