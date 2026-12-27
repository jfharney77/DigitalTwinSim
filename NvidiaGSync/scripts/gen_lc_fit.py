#!/usr/bin/env python3
"""Write ``backend/app/lc_fit.py``: the director model fitted to a measured
grey-to-grey matrix (DCI-313).

    python3 NvidiaGSync/scripts/gen_lc_fit.py           # rewrite (about 45 s)
    python3 NvidiaGSync/scripts/gen_lc_fit.py --check   # fail if it would change

The measured matrix is Table 1 of Chen and others, Optica 2016
(``twinkit.lcresponse.CHEN_2016_GTG``): a VA laboratory cell, not a monitor.
Three combinations are fitted, as the spec asks (gamma1/K, the threshold
through the anisotropy, and d dn through the birefringence); the rest are the
paper's figures or labelled estimates (see ``chen_2016_cell``). The strip's
own cell (``BASELINE``) is not changed by the fit: the fit checks the model,
not the strip's constants.
"""

from __future__ import annotations

import pprint
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from twinkit import lcresponse as lc  # noqa: E402

OUT = ROOT / "NvidiaGSync" / "backend" / "app" / "lc_fit.py"


def r(x, n=3):
    return None if x is None else round(x, n) + 0.0



def summary(p) -> dict:
    m = lc.fastest_drive_gtg(p)
    rms, within, count = lc.gtg_misfit(m)
    return dict(
        threshold_v=r(lc.threshold_v(p)),
        white_v=r(lc.white_voltage(p)),
        tau0_ms=r(lc.tau0_s(p) * 1e3),
        d_dn_um=r(p.gap_um * (p.n_e - p.n_o), 4),
        rms_log=r(rms, 4),
        within_25=within,
        transitions=count,
        matrix=[[r(x, 2) for x in row] for row in m],
    )


def build() -> dict:
    fit = lc.fit_gtg()
    published = lc.chen_2016_cell()
    fitted = lc.chen_2016_cell(fit.gamma_scale, fit.delta_eps, fit.delta_n)
    return dict(
        gamma_scale=r(fit.gamma_scale, 4),
        gamma1_mpa_s=r(fitted.gamma1_pa_s * 1000, 2),
        delta_eps=r(fit.delta_eps, 4),
        delta_n=r(fit.delta_n, 5),
        evaluations=fit.evaluations,
        published=summary(published),
        fitted=summary(fitted),
    )


HEADER = '''"""The director model fitted to a measured grey-to-grey matrix (DCI-313).
**Generated** by ``NvidiaGSync/scripts/gen_lc_fit.py`` from
``twinkit.lcresponse``; do not edit. The measured matrix is
``twinkit.lcresponse.CHEN_2016_GTG`` (a VA laboratory cell, Optica 2016)."""

FIT = '''


def text() -> str:
    return HEADER + pprint.pformat(build(), width=100, sort_dicts=False) + "\n"


def main(argv) -> int:
    new = text()
    if "--check" in argv:
        if not OUT.exists() or OUT.read_text() != new:
            print("lc_fit.py is stale: run NvidiaGSync/scripts/gen_lc_fit.py")
            return 1
        print("lc_fit.py is current")
        return 0
    OUT.write_text(new)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
