"""Where the pixel's time constant comes from (DCI-313).

``app/overdrive.py`` gives every pixel one time constant. A real
liquid-crystal pixel has no such number: how fast it moves depends on which
grey it leaves and which it goes to. This module serves the answers of a
vertically aligned (VA) cell solved from its director equation in
``twinkit.lcresponse``, with estimated constants. The solve takes about a
quarter of a minute, so the answers are kept as data in ``lc_tables.py``
(written by ``scripts/gen_lc_tables.py``) and only worded here.

The cell is **not** the twin's panel and not any monitor. Its 48 to 120 Hz
range is the vertical frequency Dell lists for one VA monitor, used as an
example of a range one overdrive table has to cover.

Same purity rule as the engine: no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from twinkit.lcresponse import BASELINE

from .engine import MAX_REFRESH_HZ
from .lc_tables import CEILING_HZ, K11_PN, K33_PN, LONG_HZ, SHORT_HZ, TABLES
from .leveling import L
from .models import (
    LcCeiling,
    LcConstant,
    LcHeld,
    LcOverdriven,
    LcRefinement,
    LcResponseModel,
    LcTransition,
    LcVrr,
    SourceLink,
)

assert CEILING_HZ == MAX_REFRESH_HZ, "regenerate lc_tables.py for the engine's ceiling"

SOURCES = [
    SourceLink(
        label=(
            "Chen, Peng, Yamaguchi, Song and Wu, Crystals 2013: negative "
            "dielectric anisotropy mixtures for VA cells (rotational "
            "viscosity 93 to 123 mPa s, anisotropy -3.1 to -4.4, "
            "birefringence 0.098 to 0.119 at 550 nm)"
        ),
        url="https://www.mdpi.com/2073-4352/3/3/483",
    ),
    SourceLink(
        label=(
            "Liu and others (TCL CSOT), SID 2025 Digest P-265: K11 13.3 to "
            "13.6 pN and K33 14.6 to 15.3 pN for three negative mixtures, "
            "cell gaps near 3 micrometres"
        ),
        url="https://sid.org/Portals/sid/Files/SID-Digest/docs/P-265.pdf",
    ),
    SourceLink(
        label=(
            "Dell, 34 Plus USB-C Monitor S3425DW: a VA panel, vertical "
            "frequency 48 Hz to 120 Hz, and three response times (5 ms, "
            "3 ms Fast, 1 ms Extreme)"
        ),
        url="https://www.dell.com/en-us/shop/p/APD/210-BRMV/",
    ),
]

REFINEMENT_LABELS = {
    "one-constant": "One elastic constant, uniform field, voltage held",
    "two-constants": f"Splay {K11_PN:g} pN and bend {K33_PN:g} pN",
    "field": "Field redistributed through the cell",
    "charge": "Charge held, not voltage",
    "all": "All three together",
}


def _plain(a: int, b: int) -> float:
    return next(r["ms"] for r in TABLES["plain"] if (r["a"], r["b"]) == (a, b))


def _constants() -> list[LcConstant]:
    p = BASELINE
    return [
        LcConstant(name="Rotational viscosity", value=f"{p.gamma1_pa_s * 1000:g} mPa s"),
        LcConstant(name="Elastic constant", value=f"{p.k33_pn:g} pN"),
        LcConstant(name="Dielectric anisotropy", value=f"{p.delta_eps:g}"),
        LcConstant(name="Birefringence", value=f"{p.n_e - p.n_o:.2f} at {p.wavelength_nm:g} nm"),
        LcConstant(name="Cell gap", value=f"{p.gap_um:g} micrometres"),
        LcConstant(name="Pretilt from the normal", value=f"{p.pretilt_deg:g} degrees"),
        LcConstant(name="Drive limit", value=f"{p.v_max:g} V"),
    ]


def lc_response_model() -> LcResponseModel:
    """What the strip draws. Every number in the prose is read from the
    tables, so the two cannot drift apart."""
    t = TABLES
    dark, white = t["levels"][1], t["levels"][-1]
    slow = _plain(0, dark)
    fast = _plain(0, white)
    fall = next(r for r in t["overdrive_short"] if (r["a"], r["b"]) == (white, 0))
    held = t["held"][0]
    worst = lambda key: max(r[key] for r in t["vrr"])  # noqa: E731
    one, two, three = worst("one_table_miss"), worst("two_table_miss"), worst("interpolated3_miss")
    from_black = [r for r in t["ceiling"] if r["a"] == 0]
    least_left = min(r["residual_percent"] for r in from_black)
    scan_ms = 1000 / CEILING_HZ
    short_ms, long_ms = 1000 / SHORT_HZ, 1000 / LONG_HZ
    vth = t["threshold_v"]
    v_dark = t["volts"][dark]

    return LcResponseModel(
        title="Where the time constant comes from",
        note=L(
            novice=(
                "The strip above pretends a pixel has one speed. It does "
                "not. This is a common kind of liquid-crystal pixel worked "
                "out from its physics, with typical values that are "
                "estimates, not any real screen. The crystals only start to "
                f"move above a certain voltage, {vth:.2f} V here. A dark "
                "grey sits just above it, so the push is tiny: going from "
                f"black to that dark grey takes {slow:.0f} ms with no help, "
                f"while black to white takes {fast:.1f} ms. Pushing harder "
                f"for one picture at {SHORT_HZ} pictures a second fixes "
                "every change to a brighter shade. It cannot fix a change "
                "to black, because the push cannot go below zero: white to "
                f"black still has {fall['residual_percent']:.0f}% of the way "
                f"to go. And if that same hard push stays for one {LONG_HZ} "
                f"Hz picture ({long_ms:.1f} ms) the dark grey, meant to be "
                f"{held['target']:.1f}% as bright as white, flashes up to "
                f"{held['reached']:.0f}%."
            ),
            plain=(
                "A pixel does not have one response time. This is a "
                "vertically aligned (VA) liquid-crystal cell worked out from "
                "its physics with estimated values; it is not this twin's "
                f"panel or any monitor. Just above the {vth:.2f} V threshold "
                "the push on the crystal is nearly cancelled, so black to a "
                f"dark grey takes {slow:.0f} ms unaided and black to white "
                f"{fast:.1f} ms. One {SHORT_HZ} Hz frame of overdrive lands "
                "every rise. A fall into black cannot be pushed, since the "
                "drive stops at 0 V: white to black has "
                f"{fall['residual_percent']:.0f}% of its step left. The "
                f"voltage that is right for {SHORT_HZ} Hz, held for one "
                f"{LONG_HZ} Hz frame, takes a {held['target']:.1f}% grey to "
                f"{held['reached']:.0f}% of white. Across {LONG_HZ} to "
                f"{SHORT_HZ} Hz the best single table still misses by up to "
                f"{one:.0f}% of white, and a table read between three tuned "
                f"rates by {three:.1f}%."
            ),
            standard=(
                "A grey-to-grey time is a matrix, not a number. This is a "
                "vertically aligned (VA) cell solved from its director "
                "equation with estimated constants; it is not this twin's "
                f"panel or any monitor. Just above the {vth:.3f} V threshold "
                "the field's torque is nearly cancelled by elasticity, so "
                f"grey 0 to {dark} ({v_dark:.3f} V) takes {slow:.0f} ms "
                f"unaided (10 to 90%) and 0 to {white} takes {fast:.1f} ms. "
                f"One {SHORT_HZ} Hz frame of overdrive lands every rise; a "
                "fall into black cannot be driven below 0 V, and "
                f"{white} to 0 still has {fall['residual_percent']:.0f}% of "
                f"its step left. The {SHORT_HZ} Hz voltage held for one "
                f"{LONG_HZ} Hz frame takes 0 to {dark}, a "
                f"{held['target']:.1f}% target, to {held['reached']:.1f}% of "
                f"white. Over {LONG_HZ} to {SHORT_HZ} Hz the best single "
                f"table misses by up to {one:.0f}% of white, two tables by "
                f"{two:.0f}%, and a line through three tuned rates by "
                f"{three:.1f}%: that is the case for variable overdrive. At "
                f"this twin's {CEILING_HZ} Hz ceiling no rise from black "
                f"lands in one {scan_ms:.2f} ms scan at the {BASELINE.v_max:g} "
                f"V limit; the nearest has {least_left:.0f}% left."
            ),
            technical=(
                "One-dimensional director model of a VA cell (negative "
                "anisotropy, strong anchoring), estimated constants, "
                f"Vth {vth:.3f} V, elastic time {t['tau0_ms']:.1f} ms. First "
                f"mode at grey {dark} ({v_dark:.3f} V) grows with a "
                f"{t['rate_63_ms']:.0f} ms time constant: 0 to {dark} "
                f"{slow:.0f} ms, 0 to {white} {fast:.2f} ms, 10 to 90%. "
                f"One-frame overdrive at {SHORT_HZ} Hz lands all rises; "
                f"{white} to 0 keeps {fall['residual_percent']:.1f}% (drive "
                f"floor 0 V). {SHORT_HZ} Hz voltage held {long_ms:.1f} ms: "
                f"0 to {dark} reaches {held['reached']:.1f}% of white "
                f"against {held['target']:.1f}%. Worst miss over {LONG_HZ} "
                f"to {SHORT_HZ} Hz with the frame length known: one table "
                f"{one:.0f}%, two {two:.0f}%, three-point interpolation "
                f"{three:.1f}% of white. At {CEILING_HZ} Hz no rise from "
                f"black lands inside {scan_ms:.2f} ms."
            ),
            expert=(
                f"VA director model, estimated constants. Vth {vth:.3f} V, "
                f"tau0 {t['tau0_ms']:.1f} ms. 0-{dark} {slow:.0f} ms, "
                f"0-{white} {fast:.2f} ms. OD at {SHORT_HZ} Hz: rises land, "
                f"{white}-0 keeps {fall['residual_percent']:.1f}%. Held "
                f"{LONG_HZ} Hz: {held['target']:.1f}% becomes "
                f"{held['reached']:.1f}%. Worst miss {LONG_HZ}-{SHORT_HZ} "
                f"Hz: 1 table {one:.0f}%, 2 {two:.0f}%, 3-point "
                f"{three:.1f}%."
            ),
        ),
        limits=L(
            novice=(
                "Every value going in is a typical one chosen for the "
                "lesson, so the results show the shape of the problem and "
                "are not measurements. No reviewer's table of measured "
                "times could be read as numbers, so the model has not been "
                "matched to a real monitor. The screens this twin is based "
                "on use a different, faster kind of liquid crystal."
            ),
            plain=(
                "All the constants are estimates inside the ranges two "
                "papers publish, and nothing here is a measurement. The "
                "model has not been fitted to a real monitor: no reviewer's "
                "grey-to-grey table could be read as numbers. It leaves out "
                "flow in the liquid, ions and the pixel's sideways "
                "structure. The Pulsar monitors are IPS, not VA."
            ),
            standard=(
                "Estimates throughout: the constants are round values "
                "inside the ranges of the two papers below, and no figure "
                "is a measurement. The model is not fitted to any monitor, "
                "because no reviewer's grey-to-grey matrix was found as "
                "numbers. Backflow, ions and the in-plane structure of a "
                "multi-domain pixel are left out. The table of refinements "
                "shows how far two elastic constants, a redistributed field "
                "and a held charge move the headline figures. The Pulsar "
                "monitors are IPS; this is VA."
            ),
            technical=(
                "Estimated constants inside published ranges; unfitted (no "
                "numeric reviewer matrix found). No backflow, ions, "
                "in-plane structure or finite anchoring. Overdrive misses "
                "assume the frame length is known when the voltage is "
                "chosen; a mispredicted frame adds to them. VA, not the "
                "Pulsar monitors' IPS."
            ),
            expert=(
                "Estimates; unfitted. No backflow, ions or in-plane "
                "structure. Frame length assumed known. VA, not IPS."
            ),
        ),
        short_hz=SHORT_HZ,
        long_hz=LONG_HZ,
        ceiling_hz=CEILING_HZ,
        threshold_volts=vth,
        elastic_time_ms=t["tau0_ms"],
        dark_grey_time_constant_ms=t["rate_63_ms"],
        levels=t["levels"],
        level_volts=[t["volts"][g] for g in t["levels"]],
        level_percent_of_white=[t["of_white"][g] for g in t["levels"]],
        constants=_constants(),
        plain=[LcTransition(start=r["a"], end=r["b"], ms=r["ms"]) for r in t["plain"]],
        overdriven=[
            LcOverdriven(start=r["a"], end=r["b"], volts=r["volts"], lands=r["lands"],
                         residual_percent=r["residual_percent"], ms=r["ms"])
            for r in t["overdrive_short"]
        ],
        held=[
            LcHeld(start=r["a"], end=r["b"], target=r["target"], reached=r["reached"],
                   volts_short=r["volts_short"], volts_long=r["volts_long"])
            for r in t["held"]
        ],
        vrr=[
            LcVrr(start=r["a"], end=r["b"], target=r["target_of_white"],
                  short_table_miss=r["short_table_miss"],
                  one_table_volts=r["one_table_volts"],
                  one_table_miss=r["one_table_miss"],
                  two_table_miss=r["two_table_miss"],
                  line_miss=r["interpolated_miss"],
                  three_point_miss=r["interpolated3_miss"])
            for r in t["vrr"]
        ],
        ceiling=[
            LcCeiling(start=r["a"], end=r["b"], lands=r["lands"], volts=r["volts"],
                      residual_percent=r["residual_percent"])
            for r in t["ceiling"]
        ],
        refinements=[
            LcRefinement(
                key=r["key"], label=REFINEMENT_LABELS[r["key"]],
                threshold_volts=r["threshold_v"], dark_grey_volts=r["volts_63"],
                white_volts=r["volts_255"], dark_rise_ms=r["rise_0_63_ms"],
                full_rise_ms=r["rise_0_255_ms"], full_fall_ms=r["fall_255_0_ms"],
                held_reached=r["reached_0_63"],
            )
            for r in t["refinements"]
        ],
        curve_short=t["curve_short"],
        curve_long=t["curve_long"],
        sources=SOURCES,
    )
