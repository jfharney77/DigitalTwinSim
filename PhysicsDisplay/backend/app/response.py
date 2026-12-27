"""The va-34c class's grey-to-grey matrix in Dell's three response settings
(DCI-313).

Dell lists three response times for the S3425DW, each a single number. A
VA pixel has a matrix of them, and which number a setting quotes is not
said. This module serves the matrix of a VA cell worked out from its
director equation in ``twinkit.lcresponse`` (estimated constants, the same
cell NvidiaGSync's ``/api/lcresponse`` serves), with each setting drawn as an
overdrive **strength**: the drive for the first 120 Hz frame is the target's
own voltage plus 0, one half or all of the boost that would land the step
at the end of that frame. The strengths are estimates; Dell does not publish
the drive behind a setting. Nothing here is fitted to the S3425DW or any
monitor: the one measured matrix found is a laboratory cell's, and
NvidiaGSync's ``/api/lcfit`` checks the solver against it.

The solve takes about twenty seconds, so the answers are kept as data in
``response_tables.py`` (``scripts/gen_response_tables.py``) and only worded
here. The trace, the default scenario and the labs do not read this module.

Same purity rule as the engine: no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .leveling import L
from .models import ResponseCell, ResponseMatrix, ResponseMode
from .response_tables import FRAME_HZ, TABLES

DELL_URL = "https://www.dell.com/en-us/shop/p/APD/210-BRMV/"
MDPI_URL = "https://www.mdpi.com/2073-4352/3/3/483"
SID_URL = "https://sid.org/Portals/sid/Files/SID-Digest/docs/P-265.pdf"

#: Dell's words for the three settings, as read from the product page on
#: 2026-12-19 and again, unchanged, on 2026-12-26.
DELL = {
    "normal": (5.0, "5ms GTG"),
    "fast": (3.0, "3ms GTG (Fast)"),
    "extreme": (1.0, "1ms GTG (Extreme Mode)"),
}
LABELS = {
    "normal": "5 ms setting",
    "fast": "Fast (3 ms)",
    "extreme": "Extreme (1 ms)",
}


def _median(xs: list[float]) -> float:
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def _ms(ms: float) -> str:
    """Milliseconds as the panel shows them: 118 ms, 9.6 ms, 1.99 ms."""
    return f"{ms:.0f} ms" if ms >= 20 else f"{ms:.1f} ms" if ms >= 2 else f"{ms:.2f} ms"


def _mode(key: str) -> ResponseMode:
    m = TABLES["modes"][key]
    cells = [ResponseCell(start=c["a"], end=c["b"], volts=c["volts"], ms=c["ms"],
                          overshoot_percent=c["overshoot_percent"],
                          residual_percent=c["residual_percent"]) for c in m["cells"]]
    times = [c.ms for c in cells if c.ms is not None]
    dell_ms, words = DELL[key]
    fastest, median, slowest = min(times), round(_median(times), 2), max(times)
    landed = sum(abs(c.residual_percent) < 0.5 for c in cells)
    push = ("no overdrive" if m["strength"] == 0
            else f"{m['strength'] * 100:g}% of the one-frame boost")
    return ResponseMode(
        key=key, label=LABELS[key], dell_ms=dell_ms, dell_words=words,
        strength=m["strength"],
        fastest_ms=fastest, median_ms=median, slowest_ms=slowest, landed=landed,
        summary=(f"Dell: {words}. Model, drawn as {push} (estimate): fastest "
                 f"{_ms(fastest)}, median {_ms(median)}, slowest {_ms(slowest)}; "
                 f"{landed} of {len(cells)} on target when the first {FRAME_HZ} Hz "
                 "frame ends."),
        rows=[[_printed(cells, a, b) for b in TABLES["levels"]] for a in TABLES["levels"]],
        cells=cells,
    )


def _printed(cells: list[ResponseCell], a: int, b: int) -> list[str]:
    c = next((c for c in cells if (c.start, c.end) == (a, b)), None)
    if c is None or c.ms is None:
        return ["", ""]
    left = abs(c.residual_percent)
    return [_ms(c.ms), "" if left < 0.5 else f"{left:.0f}% left"]


MODES = [_mode(k) for k in ("normal", "fast", "extreme")]


def _cell(mode: ResponseMode, a: int, b: int) -> ResponseCell:
    return next(c for c in mode.cells if (c.start, c.end) == (a, b))


def _figures() -> dict:
    normal, fast, extreme = MODES
    return dict(
        dark_normal=_cell(normal, 0, 63).ms,
        dark_fast=_cell(fast, 0, 63).ms,
        dark_extreme=_cell(extreme, 0, 63).ms,
        fall_left=_cell(extreme, 255, 0).residual_percent,
        fall_ms=_cell(extreme, 255, 0).ms,
        ext_fast=extreme.fastest_ms,
        ext_median=extreme.median_ms,
        ext_landed=extreme.landed,
        normal_median=normal.median_ms,
        fast_median=fast.median_ms,
        n=len(extreme.cells),
    )


FIGURES = _figures()


def _note() -> str:
    f = FIGURES
    return L(
        novice=(
            "Dell gives this monitor three speeds, one for each overdrive "
            "setting: 5, 3 and 1 ms. Overdrive means pushing a pixel harder "
            "than it needs so it gets to its new shade sooner. Each speed is "
            "one number, but a pixel has a different speed for every change "
            "of shade. These tables work out all 20 changes on a typical "
            "pixel of this kind with guessed values, so they are not "
            "measurements of this monitor. From black to a dark grey takes "
            f"{f['dark_normal']:.0f} ms with no push and still "
            f"{f['dark_fast']:.0f} ms with half the push, then "
            f"{f['dark_extreme']:.1f} ms with the full push. Going to black "
            "cannot be pushed at all: white to black still has "
            f"{f['fall_left']:.0f}% of the way to go when the next picture "
            "arrives."
        ),
        plain=(
            "Dell lists one response time per setting: 5 ms, 3 ms Fast and "
            "1 ms Extreme. A VA pixel has a different time for every pair of "
            "greys. These are the 20 steps between five greys on a VA cell "
            "worked out from its physics with estimated values, the three "
            "settings drawn as no push, half the push and the full push that "
            "lands a step in one 120 Hz frame. None of it is measured on this "
            "monitor. Black to a dark grey takes "
            f"{f['dark_normal']:.0f} ms unaided and {f['dark_fast']:.0f} ms "
            "with half the push, because the slow part comes after the frame "
            f"ends; the full push brings it to {f['dark_extreme']:.1f} ms. "
            "Falls into black cannot be pushed: white to black has "
            f"{f['fall_left']:.0f}% left after the first frame in every "
            "setting."
        ),
        standard=(
            "Dell quotes one grey-to-grey time per setting (5 ms, 3 ms Fast, "
            "1 ms Extreme). The model's matrix has 20. This is the VA cell of "
            "the director model with estimated constants, each setting drawn "
            "as an overdrive strength (estimate): 0, a half or all of the "
            "boost that lands the step at the end of one 120 Hz frame. Grey "
            f"0 to 63 takes {f['dark_normal']:.0f} ms at strength 0 and "
            f"{f['dark_fast']:.0f} ms at a half, since near threshold the "
            "slow growth happens after the frame; the full boost lands it in "
            f"{f['dark_extreme']:.2f} ms. At full strength the median of the "
            f"{f['n']} steps is {f['ext_median']:.1f} ms and the fastest "
            f"{f['ext_fast']:.1f} ms, against Dell's 1 ms; {f['ext_landed']} "
            f"of {f['n']} land in the frame. 255 to 0 takes "
            f"{f['fall_ms']:.2f} ms in every setting and keeps "
            f"{f['fall_left']:.0f}% of its step after the frame: the drive "
            "cannot go below 0 V."
        ),
        technical=(
            "Director-model VA cell (estimated constants), 10 to 90%. "
            "Settings as overdrive strength s in V = Vb + s (Vod - Vb) for "
            "one 120 Hz frame, s = 0, 0.5, 1 (estimates). 0-63: "
            f"{f['dark_normal']:.0f} / {f['dark_fast']:.0f} / "
            f"{f['dark_extreme']:.2f} ms. Medians {f['normal_median']:.1f} / "
            f"{f['fast_median']:.1f} / {f['ext_median']:.1f} ms; fastest at "
            f"s = 1 {f['ext_fast']:.1f} ms (Dell: 1 ms). {f['ext_landed']} "
            f"of {f['n']} land in one frame at s = 1. 255-0 "
            f"{f['fall_ms']:.2f} ms, {f['fall_left']:.0f}% left, any s."
        ),
        expert=(
            f"VA director model, est. 0-63 {f['dark_normal']:.0f}/"
            f"{f['dark_fast']:.0f}/{f['dark_extreme']:.2f} ms at s = 0/0.5/1. "
            f"Medians {f['normal_median']:.1f}/{f['fast_median']:.1f}/"
            f"{f['ext_median']:.1f} ms. 255-0 {f['fall_left']:.0f}% left."
        ),
    )


NOTE = _note()

LIMITS = L(
    novice=(
        "Every value going in is a guess, including how hard each setting "
        "pushes. The tables are not fitted to this monitor, because no "
        "measured table for it could be read as numbers. Real fast "
        "settings often push too far and leave a bright edge; these never "
        "do, because the push is worked out to land exactly."
    ),
    plain=(
        "The cell's constants and the three strengths are estimates, and "
        "nothing is fitted to the S3425DW: no measured table for it "
        "could be read as numbers. The full push is chosen to land exactly, "
        "so it never overshoots; real Extreme settings often do. Dell's "
        "figures are quoted from its page as read on 26 December 2026."
    ),
    standard=(
        "Estimates throughout: cell constants inside published ranges, and "
        "the strengths behind the three settings, which Dell does not "
        "publish. Unfitted: no reviewer's grey-to-grey matrix was found as "
        "numbers. The full strength is the voltage that lands each step at "
        "the frame's end, so it never overshoots; a real Extreme setting may. "
        "No backflow, ions or in-plane pixel structure. Dell's three figures "
        "are quoted from its product page as read on 2026-12-26."
    ),
    technical=(
        "Estimated constants and strengths; unfitted. s = 1 is exact landing "
        "(no overshoot by construction). No backflow, ions, in-plane "
        "structure. Dell figures quoted, not modelled."
    ),
    expert="Estimates; unfitted; s = 1 lands exactly. Dell figures quoted.",
)


RESPONSE = ResponseMatrix(
    estimated=True,
    model="va-34c",
    title="Response time is a matrix, not a number",
    note=NOTE,
    limits=LIMITS,
    frame_hz=FRAME_HZ,
    levels=TABLES["levels"],
    level_percent_of_white=[TABLES["of_white"][g] for g in TABLES["levels"]],
    modes=MODES,
    caption=("10 to 90% time from the row's grey to the column's; under it, the "
             "share of the step still to go when the first frame ends."),
    dell_source=(
        "Dell S3425DW product page, Response Time Details: '3ms GTG (Fast) "
        "5ms GTG 1ms GTG (Extreme Mode)' (read 2026-12-26)"
    ),
    sources=[
        {"label": "Dell, 34 Plus USB-C Monitor S3425DW (response settings, 120 Hz)",
         "url": DELL_URL},
        {"label": "Chen and others, Crystals 2013: VA mixture viscosity, anisotropy, birefringence",
         "url": MDPI_URL},
        {"label": "Liu and others, SID 2025 Digest P-265: splay and bend constants",
         "url": SID_URL},
    ],
)
