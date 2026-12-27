"""The director model against a measured grey-to-grey matrix (DCI-313).

``app/lcresponse.py`` serves a VA cell with estimated constants. This module
serves the check of the model itself: the same ``twinkit.lcresponse`` solver,
given the constants Chen and others published for a VA laboratory cell
(Optica 2016) and then fitted in three combinations to that paper's measured
8 x 8 matrix. The answers are generated once (``scripts/gen_lc_fit.py``,
about 45 s) and kept in ``lc_fit.py``.

Two things the reader should not take from it: that the strip's cell was
fitted (its constants are unchanged estimates), or that any monitor was
measured (the matrix is a laboratory cell's, driven with overdrive and
undershoot of unpublished size).

Same purity rule as the engine: no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from twinkit.lcresponse import CHEN_2016_GTG, CHEN_2016_VTH_V

from .lc_fit import FIT
from .leveling import L
from .models import LcFitCell, LcFitModel, LcFitParam, SourceLink

#: A transition "matches" when the model is within this of the measurement.
WITHIN_PERCENT = 25

SOURCES = [
    SourceLink(
        label=(
            "Chen, Peng, Gou, Lee, Wand and Wu, Nematic LCD with motion "
            "picture response time comparable to organic LEDs, Optica 3, "
            "1033 (2016): Table 1, measured grey-to-grey times of a VA cell "
            "with overdrive and undershoot, and the mixture's constants"
        ),
        url="https://api.creol.ucf.edu/Publications/11161.pdf",
    ),
]


def _cells() -> list[LcFitCell]:
    fitted = FIT["fitted"]["matrix"]
    published = FIT["published"]["matrix"]
    out = []
    for a, row in enumerate(CHEN_2016_GTG):
        for b, measured in enumerate(row):
            if measured is None:
                continue
            got = fitted[a][b]
            out.append(LcFitCell(
                start=a + 1, end=b + 1, measured_ms=measured, fitted_ms=got,
                published_ms=published[a][b],
                fitted_error_percent=round((got / measured - 1) * 100, 1) + 0.0,
            ))
    return out


def lc_fit_model() -> LcFitModel:
    f, p = FIT["fitted"], FIT["published"]
    cells = _cells()
    misses = [c for c in cells if abs(c.fitted_error_percent) > WITHIN_PERCENT]
    n = f["transitions"]
    fit_rms = round(f["rms_log"] * 100, 1)
    pub_rms = round(p["rms_log"] * 100, 1)
    worst = max(cells, key=lambda c: abs(c.fitted_error_percent))
    slow = max(cells, key=lambda c: c.measured_ms)
    miss_list = ", ".join(
        f"{c.start} to {c.end} ({c.fitted_error_percent:+.0f}%)" for c in misses)
    return LcFitModel(
        title="Checked against a measured cell",
        note=L(
            novice=(
                "Is the pixel model above any good? To check, it was given "
                "the values a university lab published for its own "
                "liquid-crystal test cell, and asked how long each of 56 "
                "changes between 8 shades should take. Three of the values "
                "were then nudged to fit. After that, "
                f"{f['within_25']} of the {n} times come within a quarter of "
                f"what the lab measured. Before the nudge, {p['within_25']} "
                "did. The slowest change, as in the lab, is a bright shade "
                f"going to black: {slow.measured_ms:.2f} ms measured, "
                f"{slow.fitted_ms:.2f} ms from the model."
            ),
            standard=(
                "The solver behind the strip, given the constants Chen and "
                "others published for a VA laboratory cell, and then fitted "
                "in three combinations (viscosity over elasticity, the "
                "threshold through the anisotropy, and the cell's "
                "retardation), against their measured 8 x 8 matrix. Fitted, "
                f"{f['within_25']} of {n} transitions are within "
                f"{WITHIN_PERCENT}% (rms {fit_rms}% in the log); with the "
                f"published constants as they are, {p['within_25']} "
                f"({pub_rms}%). The fitted threshold is "
                f"{f['threshold_v']:.2f} V against the {CHEN_2016_VTH_V:g} V "
                "the paper measured, a figure the fit was not given. The "
                f"misses: {miss_list}."
            ),
            expert=(
                f"Fit of gamma1/K, Vth, d dn to Chen et al. 2016 Table 1 "
                f"(56 GTG, 10-90%). Fitted: {f['within_25']}/{n} within "
                f"{WITHIN_PERCENT}%, rms-log {fit_rms}%; published "
                f"constants: {p['within_25']}/{n}, {pub_rms}%. Vth "
                f"{f['threshold_v']:.3f} V fitted vs {CHEN_2016_VTH_V:g} V "
                f"measured. Worst {worst.start}-{worst.end} "
                f"{worst.fitted_error_percent:+.0f}%."
            ),
        ),
        limits=L(
            novice=(
                "The lab's cell is not a monitor, and not the pixel in the "
                "strip above, whose values are still guesses. The lab "
                "pushed its pixel harder to speed it up but did not say how "
                "hard, so the model pushes as hard as it can. That guess "
                "matters most for the quickest changes."
            ),
            standard=(
                "A laboratory cell, not a monitor, and not the strip's cell: "
                "the strip's constants are unchanged estimates. The paper "
                "does not give its overdrive and undershoot voltages, so the "
                "model drives at its limit (taken as the paper's 6.7 V peak) "
                "or at 0 V until the change is 90% done; its eight levels "
                "are read as equal steps of transmittance. Splay constant, "
                "pretilt and ordinary index are estimates."
            ),
            expert=(
                "Lab cell, not a monitor; strip constants unfitted. Drive: "
                "limit (6.7 V, assumed) or 0 V to 90%; levels equal in T "
                "(reading of the paper); K11 = K33, pretilt 1.5 deg, n_o "
                "estimated."
            ),
        ),
        levels=len(CHEN_2016_GTG),
        transitions=n,
        within_percent=WITHIN_PERCENT,
        fitted_within=f["within_25"],
        published_within=p["within_25"],
        fitted_rms_percent=fit_rms,
        published_rms_percent=pub_rms,
        measured_threshold_volts=CHEN_2016_VTH_V,
        fitted_threshold_volts=f["threshold_v"],
        published_threshold_volts=p["threshold_v"],
        params=[
            LcFitParam(name="Rotational viscosity", paper="59.5 mPa s",
                       fitted=f"{FIT['gamma1_mpa_s']:g} mPa s"),
            LcFitParam(name="Dielectric anisotropy", paper="-2.47",
                       fitted=f"{FIT['delta_eps']:.2f}"),
            LcFitParam(name="Birefringence at 633 nm", paper="0.098",
                       fitted=f"{FIT['delta_n']:.3f}"),
        ],
        cells=cells,
        misses=misses,
        sources=SOURCES,
    )
