#!/usr/bin/env python3
"""Write ``backend/app/response_tables.py`` from ``twinkit.lcresponse``
(DCI-313, the va-34c response matrix).

    python3 PhysicsDisplay/scripts/gen_response_tables.py           # rewrite
    python3 PhysicsDisplay/scripts/gen_response_tables.py --check   # fail if it would change

Dell lists three response times for the S3425DW, one per overdrive setting.
Dell does not say what drive each setting applies, so the three modes are
drawn as three overdrive **strengths** on the director model's estimated VA
cell: the drive for the first 120 Hz frame is the target's own voltage plus
a fraction (0, one half, all) of the boost that would land the step at the
end of that frame. Then the target's own voltage until the step is measured.
"""

from __future__ import annotations

import pprint
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from twinkit import lcresponse as lc  # noqa: E402

OUT = ROOT / "PhysicsDisplay" / "backend" / "app" / "response_tables.py"
LEVELS = (0, 63, 127, 191, 255)
FRAME_HZ = 120
#: Estimates: the fraction of the one-frame boost each setting applies.
STRENGTHS = {"normal": 0.0, "fast": 0.5, "extreme": 1.0}
AFTER_S = 0.4


def r(x, n=2):
    return None if x is None else round(x, n) + 0.0


def build() -> dict:
    panel = lc.Panel(lc.BASELINE, LEVELS)
    frame = 1 / FRAME_HZ
    pairs = [(a, b) for a in LEVELS for b in LEVELS if a != b]
    od = lc.overdrive_table(panel, frame, pairs)
    modes = {}
    for mode, strength in STRENGTHS.items():
        cells = []
        for a, b in pairs:
            v = lc.scaled_volts(panel, b, od[(a, b)][0], strength)
            got = panel.overdriven(a, b, v, frame, AFTER_S)
            cells.append(dict(a=a, b=b, volts=r(v, 3), ms=r(got.t10_90_ms),
                              overshoot_percent=r(got.overshoot_percent, 1),
                              residual_percent=r(got.residual_percent, 1)))
        modes[mode] = dict(strength=strength, cells=cells)
    return dict(
        levels=list(LEVELS),
        of_white={g: r(panel.t[g] / panel.white * 100) for g in LEVELS},
        volts={g: r(v, 3) for g, v in panel.volts.items()},
        modes=modes,
    )


HEADER = '''"""The va-34c response matrix (DCI-313). **Generated** by
``PhysicsDisplay/scripts/gen_response_tables.py`` from ``twinkit.lcresponse``;
do not edit. Every figure comes from estimated cell constants and estimated
overdrive strengths, not from a monitor."""

FRAME_HZ = {frame}
AFTER_S = {after}

TABLES = '''


def text() -> str:
    head = HEADER.format(frame=FRAME_HZ, after=AFTER_S)
    return head + pprint.pformat(build(), width=100, sort_dicts=False) + "\n"


def main(argv) -> int:
    new = text()
    if "--check" in argv:
        if OUT.read_text() != new:
            print("response_tables.py is stale: run PhysicsDisplay/scripts/gen_response_tables.py")
            return 1
        print("response_tables.py is current")
        return 0
    OUT.write_text(new)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
