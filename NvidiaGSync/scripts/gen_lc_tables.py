#!/usr/bin/env python3
"""Write ``backend/app/lc_tables.py`` from ``twinkit.lcresponse`` (DCI-313).

    python3 NvidiaGSync/scripts/gen_lc_tables.py           # rewrite
    python3 NvidiaGSync/scripts/gen_lc_tables.py --check   # fail if it would change

The director model takes about a quarter of a minute for every table, too
long for a request, so the answers are worked out here and kept as data.
``tests/test_lcresponse.py`` recomputes a sample from ``twinkit`` and from the
independent ``tools/lc_response_tables.py``.
"""

from __future__ import annotations

import pprint
import sys
from dataclasses import asdict, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from twinkit import lcresponse as lc  # noqa: E402

OUT = ROOT / "NvidiaGSync" / "backend" / "app" / "lc_tables.py"
LEVELS = (0, 63, 127, 191, 255)
SHORT_HZ, LONG_HZ, CEILING_HZ = 120, 48, 360
HELD = [(0, 63), (0, 127), (0, 191), (63, 127), (127, 191), (255, 191)]
# Published two-constant set used for the refinement rows: TCL CSOT's
# reference mixture (SID 2025 P-265, Table 3). An example, not this cell's.
K11_PN, K33_PN = 13.3, 15.3


def r(x, n=3):
    return None if x is None else round(x, n) + 0.0


def build() -> dict:
    p = lc.BASELINE
    panel = lc.Panel(p, LEVELS)
    short, long_ = 1 / SHORT_HZ, 1 / LONG_HZ
    pairs = [(a, b) for a in LEVELS for b in LEVELS if a != b]

    plain = [dict(a=a, b=b, ms=r(panel.plain(a, b).t10_90_ms, 2)) for a, b in pairs]

    table = lc.overdrive_table(panel, short)
    od = []
    for (a, b), (volts, ok) in table.items():
        got = panel.overdriven(a, b, volts, short, 0.03)
        od.append(dict(a=a, b=b, volts=r(volts), lands=abs(got.residual_percent) < 0.5,
                       residual_percent=r(got.residual_percent, 1),
                       ms=r(got.t10_90_ms, 2)))

    held = []
    for a, b in HELD:
        v120 = table[(a, b)][0]
        held.append(dict(
            a=a, b=b,
            target=r(panel.t[b] / panel.white * 100, 1),
            reached=r(panel.end_of_frame(a, v120, long_) / panel.white * 100, 1),
            volts_short=r(v120, 2),
            volts_long=r(panel.overdrive_voltage(a, b, long_)[0], 2),
        ))

    vrr = [{k: (r(v, 2) if isinstance(v, float) else v)
            for k, v in asdict(lc.vrr_study(panel, a, b, short, long_)).items()}
           for a, b in HELD]

    ceiling = []
    for a, b in pairs:
        if b > a:
            volts, ok = panel.overdrive_voltage(a, b, 1 / CEILING_HZ)
            left = panel.overdriven(a, b, volts, 1 / CEILING_HZ).residual_percent
            ceiling.append(dict(a=a, b=b, lands=abs(left) < 0.5, volts=r(volts, 2),
                                residual_percent=r(left, 1)))

    two = replace(p, k11_pn=K11_PN, k33_pn=K33_PN)
    variants = [
        ("one-constant", p, "voltage"),
        ("two-constants", two, "voltage"),
        ("field", replace(p, redistribute_field=True), "voltage"),
        ("charge", p, "charge"),
        ("all", replace(two, redistribute_field=True), "charge"),
    ]
    refinements = []
    for key, q, hold in variants:
        v = panel if key == "one-constant" else lc.Panel(q, LEVELS, hold=hold)
        volts, _ = v.overdrive_voltage(0, 63, short)
        refinements.append(dict(
            key=key,
            threshold_v=r(lc.threshold_v(q)),
            volts_63=r(v.volts[63]),
            volts_255=r(v.volts[255]),
            rise_0_63_ms=r(v.plain(0, 63).t10_90_ms, 1),
            rise_0_255_ms=r(v.plain(0, 255).t10_90_ms, 2),
            fall_255_0_ms=r(v.plain(255, 0).t10_90_ms, 2),
            reached_0_63=r(v.end_of_frame(0, volts, long_) / v.white * 100, 1),
        ))

    def curve(volts):
        samples = lc.march(p, panel.profile[0], [(volts, long_)])[1]
        picked = samples[::25] + [samples[-1]]
        return [[r(t * 1e3, 2), r(y / panel.white * 100, 2)] for t, y in picked]

    v120 = table[(0, 63)][0]
    v48 = panel.overdrive_voltage(0, 63, long_)[0]
    return dict(
        threshold_v=r(lc.threshold_v(p)),
        tau0_ms=r(lc.tau0_s(p) * 1e3),
        levels=list(LEVELS),
        volts={g: r(v) for g, v in panel.volts.items()},
        of_white={g: r(panel.t[g] / panel.white * 100, 2) for g in LEVELS},
        rate_63_ms=r(1e3 / lc.first_mode_rate(p, panel.volts[63]), 0),
        plain=plain,
        overdrive_short=od,
        held=held,
        vrr=vrr,
        ceiling=ceiling,
        refinements=refinements,
        curve_short=curve(v120),
        curve_long=curve(v48),
    )


HEADER = '''"""Liquid-crystal response tables for the strip (DCI-313). **Generated** by
``NvidiaGSync/scripts/gen_lc_tables.py`` from ``twinkit.lcresponse``; do not
edit. Every figure comes from estimated cell constants, not from a monitor."""

SHORT_HZ = {short}
LONG_HZ = {long}
CEILING_HZ = {ceiling}
K11_PN = {k11}
K33_PN = {k33}

TABLES = '''


def text() -> str:
    head = HEADER.format(short=SHORT_HZ, long=LONG_HZ, ceiling=CEILING_HZ,
                         k11=K11_PN, k33=K33_PN)
    return head + pprint.pformat(build(), width=100, sort_dicts=False) + "\n"


def main(argv) -> int:
    new = text()
    if "--check" in argv:
        if OUT.read_text() != new:
            print("lc_tables.py is stale: run NvidiaGSync/scripts/gen_lc_tables.py")
            return 1
        print("lc_tables.py is current")
        return 0
    OUT.write_text(new)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
