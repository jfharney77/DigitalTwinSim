"""Dell's claims for the KM746 and what each one implies: backend data.

Pure. Every number is computed by ``cell.py``; this module only arranges
the results and attaches the prose. Dell's sentences are quoted from the
product page (``cell.PRODUCT_PAGE``, read on ``cell.READ_ON``). Everything
else is the twin's estimate and the response marks it so.
"""

from __future__ import annotations

import math

from . import cell
from .leveling import L
from .models import (
    ClaimsResponse,
    ConstantRow,
    MouseClaim,
    MouseRow,
    RuntimeClaim,
    ShapeFacts,
    TurboClaim,
    TurboRow,
)

#: A cell left long enough to be nearly empty, for the exception row.
EMPTY_V = 0.05

#: Constant currents into the cell that the claims page tabulates, amperes.
#: The first two are Dell's figures; the rest are round numbers.
CELL_CURRENTS = (
    ("cell-0-70", cell.KEYBOARD_CHARGE_A_MIN, True),
    ("cell-0-82", cell.KEYBOARD_CHARGE_A_MAX, True),
    ("cell-1", 1.0, False),
    ("cell-2", 2.0, False),
    ("cell-3", 3.0, False),
)

TITLE = L(
    novice="What Dell says, and what it would take to be true",
    standard="Dell's claims and the cell each one implies",
    expert="Claims and implied constants",
)

INTRO = L(
    novice=(
        "Dell makes two claims about this keyboard: it runs up to 3 months, "
        "and five seconds of charging give a full day. Dell does not say how "
        "big the energy store is. This page works backwards from each claim "
        "to the numbers it needs. Rows marked Dell are quoted from Dell's "
        "product page. Everything else is this twin's estimate, and a "
        "different guess about how much power the keyboard uses would change "
        "every one of them."
    ),
    standard=(
        "Two claims, stored energy (months) and charge acceptance (seconds), "
        "and the constants each implies. Dell's figures are quoted from its "
        "product page; every other number is the twin's estimate and moves "
        "with the assumed draw, voltage window and leakage."
    ),
    expert="Dell's claims; implied constants. Non-Dell rows are estimates.",
)

RUNTIME_TEXT = L(
    novice=(
        "Start with the three months. The twin guesses how much power the "
        "keyboard uses on average, and how the energy store behaves, and "
        "then asks how big the store must be to last 90 days. The answer is "
        "the capacitance below. Some of the stored energy never reaches the "
        "keys: the cell leaks a little all the time. Take the leak away and "
        "the same cell would run longer, and the difference is what the leak "
        "costs."
    ),
    standard=(
        "The capacitance is solved so that the run lasts exactly 90 days at "
        "the twin's average draw, through the boost converter, with leakage "
        "as one resistor. The same cell with no leakage runs longer; the "
        "difference is the leak's cost."
    ),
    expert="C solved for 90 days with leakage; no-leak run for comparison.",
)

TURBO_TEXT = L(
    novice=(
        "Now the five seconds. How many joules five seconds add depends on "
        "how hard the charger pushes. Dell's table gives a charging current "
        "of 700 to 820 milliamps and does not say where it is measured, so "
        "the table below tries it both ways and adds some round numbers. "
        "Each row starts with the cell at the cut-off, the state of a "
        "keyboard that has just stopped. A row meets Dell's claim if the "
        "joules it adds cover one average day."
    ),
    standard=(
        "Five seconds from the cut-off, under each reading of the charger. "
        "Dell's 700 to 820 mA is tried as current into the cell and as "
        "current at a 5 V port; the other rows are round currents. A row "
        "meets the claim when the joules added cover one day at the run's "
        "average rate."
    ),
    expert="5 s from the cut-off by charger reading; one average day is the bar.",
)

READINGS_NOTE = L(
    novice=(
        "The two readings of Dell's 820 milliamps give very different "
        "answers. If it is the current going into the cell, five seconds "
        "fall short of a day on this twin's estimates. If it is the current "
        "drawn from a 5 volt USB port, a converter can turn it into several "
        "amps at the cell's low voltage, and five seconds cover two days. "
        "Dell's page does not say which it is. The trace on the main page "
        "uses the second reading."
    ),
    standard=(
        "Read as cell current, Dell's 820 mA adds about 4 J in five seconds, "
        "short of a day on these estimates. Read as current at a 5 V port it "
        "is 4.1 W, and at 85% about 17 J, which covers two days. Dell's page "
        "does not say where the current is measured; the trace uses the port "
        "reading."
    ),
    expert="0.82 A at the cell: about 4 J. At a 5 V port: about 17 J. Unstated by Dell.",
)

EXCEPTION_NOTE = L(
    novice=(
        "The five seconds only work if the cell starts at the cut-off. A "
        "keyboard left unused for a long time leaks down toward zero. From "
        "there, the first seconds of charging only lift the cell back up to "
        "the cut-off, and until it gets there the keyboard has nothing to "
        "run on. Five seconds from a nearly empty cell add no usable energy "
        "at all."
    ),
    standard=(
        "From a cell left to leak far below the cut-off, the first seconds "
        "of charge only climb back to it. Five seconds from there add no "
        "usable joules."
    ),
    expert="From near 0 V: 0 J usable in 5 s; the climb to the cut-off comes first.",
)

MOUSE_TEXT = L(
    novice=(
        "Dell's page gives the mouse two different run times: 1.5 months in "
        "the description and 2 months in the specification table. The twin "
        "does not pick one. For each, it shows two things. First, how much "
        "power the mouse could use on average if its cell were the same size "
        "as the keyboard's. Second, how big its cell would have to be if the "
        "mouse used as much power as the twin guesses an optical mouse does. "
        "The second answer comes out larger than the keyboard's cell, in a "
        "mouse that weighs under 80 grams, so one of the twin's guesses is "
        "probably wrong for the mouse."
    ),
    standard=(
        "The page states 1.5 months in its copy and 2 months in its table. "
        "Both are shown, with the average draw each allows on a cell the "
        "size of the keyboard's and the capacitance each implies at the "
        "twin's low and high draw estimates. Those capacitances exceed the "
        "keyboard's in a 79 g mouse, so the draw estimate or the plain "
        "double-layer window is probably wrong for the mouse. The twin does "
        "not resolve it."
    ),
    expert="Mouse: 45 or 60 days per Dell. Implied C exceeds the keyboard's at the estimated draw.",
)

MOUSE_CHARGING_NOTE = L(
    novice=(
        "Dell's page also disagrees with itself about charging the mouse. "
        "One table gives a maximum charging power of 11 watts. Another part "
        "of the same page shows the placeholder \"tbd in P3\" for the same "
        "line. The minimum charging current is given as 500 milliamps."
    ),
    standard=(
        "Mouse charging on Dell's page: maximum power 11 W in the "
        "specification table, \"tbd in P3\" for the same row under "
        "Additional Information, minimum current 500 mA."
    ),
    expert="Mouse charging: 11 W or \"tbd in P3\" (same page); 500 mA minimum.",
)

SHAPE_TEXT = L(
    novice=(
        "The energy in a capacitor depends on its voltage multiplied by "
        "itself. That has two consequences that look as if they disagree. "
        "The bottom volt of the cell holds little energy, so stopping at the "
        "cut-off wastes little. But charging at a steady current raises the "
        "voltage at a steady rate, so climbing that bottom volt from empty "
        "takes a large share of the charging time."
    ),
    standard=(
        "Energy goes as V squared. The band below the cut-off holds a small "
        "share of a full cell's energy, so the cut-off wastes little; at "
        "constant current it takes a much larger share of the charge time to "
        "climb back through it from empty."
    ),
    expert="Below the cut-off: small share of energy, large share of constant-current time.",
)

HYBRID_NOTE = L(
    novice=(
        "One more unknown. Dell says supercapacitor and nothing else. Some "
        "parts sold under that name are hybrids that work between higher "
        "voltages. If the cell were one of those, with the voltages guessed "
        "here, it would need fewer farads for the same three months, and "
        "more of its energy would sit below the cut-off. This row is a "
        "what-if, not a claim about the product."
    ),
    standard=(
        "A what-if: Dell says supercapacitor and no more. With a hybrid "
        "(lithium-ion capacitor) window, assumed here, the same 90 days need "
        "fewer farads and a larger share of the cell's energy lies below the "
        "cut-off."
    ),
    expert="What-if: hybrid window, fewer farads, more energy below the cut-off.",
)


def _value(c: cell.Constant) -> str:
    v = c.value
    if c.unit == "W" and v < 1:
        text = f"{v * 1e3:g} mW" if v >= 1e-3 else f"{v * 1e6:g} µW"
    elif c.unit == "A" and v < 1e-3:
        text = f"{v * 1e6:g} µA"
    elif c.unit == "":
        text = f"{v * 100:.3g}%"
    else:
        text = f"{v:g} {c.unit}"
    return text


def turbo_rows(c_f: float, day_j: float, load_w: float, r_leak: float) -> list[TurboRow]:
    """Five seconds from the cut-off: constant currents into the cell, then
    Dell's two currents read as port current at constant power."""
    rows: list[TurboRow] = []

    def days_typing(added: float) -> float:
        v1 = math.sqrt(cell.V_CUT ** 2 + 2.0 * added / c_f)
        return cell.runtime_days(c_f, load_w, cell.BOOST_ETA, r_leak, v1)

    for rid, amps, dells in CELL_CURRENTS:
        added = cell.turbo_j(c_f, cell.V_CUT, amps)
        rows.append(TurboRow(
            id=rid,
            label=(
                f"{amps:g} A into the cell" + (" (Dell's figure, read as cell current)" if dells else "")
            ),
            dells_figure=dells,
            cell_a=amps,
            added_j=added,
            days_at_average=added / day_j,
            days_typing=days_typing(added),
            meets_claim=added >= day_j,
            empty_to_cutoff_s=cell.time_to_cutoff_s(c_f, 0.0, cell.V_CUT, amps),
            cutoff_to_full_s=cell.time_to_full_s(c_f, cell.V_CUT, amps),
        ))
    for rid, port_a in (("port-0-70", cell.KEYBOARD_CHARGE_A_MIN),
                        ("port-0-82", cell.KEYBOARD_CHARGE_A_MAX)):
        p = cell.charger_cell_w(port_a)
        limit = cell.charger_current_limit_a(p)
        v1 = cell.charge(c_f, cell.V_CUT, cell.TURBO_SECONDS, p, limit)
        added = cell.usable_added_j(c_f, cell.V_CUT, v1)
        rows.append(TurboRow(
            id=rid,
            label=f"{port_a:g} A at a 5 V port (Dell's figure, read as port current)",
            dells_figure=True,
            cell_w=p,
            added_j=added,
            days_at_average=added / day_j,
            days_typing=days_typing(added),
            meets_claim=added >= day_j,
            empty_to_cutoff_s=cell.charge_time_s(c_f, 0.0, cell.V_CUT, p, limit),
            cutoff_to_full_s=cell.charge_time_s(c_f, cell.V_CUT, cell.V_MAX, p, limit),
        ))
    return rows


def mouse_rows(c_f: float, r_leak: float) -> list[MouseRow]:
    out = []
    for rid, text, where, days in (
        ("copy", "the mouse lasts 1.5 months on a full charge", "marketing copy", cell.MOUSE_COPY_DAYS),
        ("table", "Maximum Battery Run Time Pointing Device: 2 Month", "specification table", cell.MOUSE_TABLE_DAYS),
    ):
        out.append(MouseRow(
            id=rid,
            dell_text=text,
            where=where,
            days=days,
            load_at_keyboard_cell_uw=1e6 * cell.load_for_runtime_w(c_f, days, cell.BOOST_ETA, r_leak),
            capacitance_low_f=cell.fit_capacitance(days, cell.MOUSE_LOAD_LOW_W, cell.BOOST_ETA, r_leak),
            capacitance_high_f=cell.fit_capacitance(days, cell.MOUSE_LOAD_HIGH_W, cell.BOOST_ETA, r_leak),
        ))
    return out


def claims_response() -> ClaimsResponse:
    c_f = cell.keyboard_cell_f()
    r_leak = cell.leak_resistance_ohm()
    load = cell.average_load_w()
    usable = cell.usable_j(c_f)
    no_leak = cell.runtime_days(c_f, load, cell.BOOST_ETA, None)
    day_j = usable / cell.KEYBOARD_CLAIM_DAYS

    p = cell.charger_cell_w()
    limit = cell.charger_current_limit_a(p)
    v_after = cell.charge(c_f, EMPTY_V, cell.TURBO_SECONDS, p, limit)

    hybrid_r = cell.HYBRID_V_MAX / cell.LEAK_A_AT_FULL
    hybrid_c = cell.fit_capacitance(
        cell.KEYBOARD_CLAIM_DAYS, load, cell.BOOST_ETA, hybrid_r,
        cell.HYBRID_V_MAX, cell.HYBRID_V_CUT,
    )

    return ClaimsResponse(
        title=TITLE,
        intro=INTRO,
        runtime=RuntimeClaim(
            dell_text="The keyboard lasts up to 3 months",
            days=cell.KEYBOARD_CLAIM_DAYS,
            load_uw=load * 1e6,
            capacitance_f=c_f,
            usable_j=usable,
            usable_wh=usable / 3600.0,
            no_leak_days=no_leak,
            leak_cost_days=no_leak - cell.KEYBOARD_CLAIM_DAYS,
            leak_share=(no_leak - cell.KEYBOARD_CLAIM_DAYS) / no_leak,
            explanation=RUNTIME_TEXT,
        ),
        turbo=TurboClaim(
            dell_text="Turbo charge in just five seconds for a full day's use",
            seconds=cell.TURBO_SECONDS,
            day_j=day_j,
            rows=turbo_rows(c_f, day_j, load, r_leak),
            one_day_cell_a=cell.current_for_turbo_a(c_f, day_j),
            empty_v=EMPTY_V,
            empty_usable_added_j=cell.usable_added_j(c_f, EMPTY_V, v_after),
            empty_seconds_to_cutoff=cell.charge_time_s(c_f, EMPTY_V, cell.V_CUT, p, limit),
            explanation=TURBO_TEXT,
            readings_note=READINGS_NOTE,
            exception_note=EXCEPTION_NOTE,
        ),
        mouse=MouseClaim(
            rows=mouse_rows(c_f, r_leak),
            load_low_uw=cell.MOUSE_LOAD_LOW_W * 1e6,
            load_high_uw=cell.MOUSE_LOAD_HIGH_W * 1e6,
            explanation=MOUSE_TEXT,
            charging_note=MOUSE_CHARGING_NOTE,
        ),
        shape=ShapeFacts(
            below_cutoff_energy_share=cell.V_CUT ** 2 / cell.V_MAX ** 2,
            below_cutoff_time_share=cell.V_CUT / cell.V_MAX,
            half_energy_v=math.sqrt((cell.V_MAX ** 2 + cell.V_CUT ** 2) / 2.0),
            hybrid_v_max=cell.HYBRID_V_MAX,
            hybrid_v_cut=cell.HYBRID_V_CUT,
            hybrid_capacitance_f=hybrid_c,
            hybrid_below_cutoff_energy_share=cell.HYBRID_V_CUT ** 2 / cell.HYBRID_V_MAX ** 2,
            explanation=SHAPE_TEXT,
            hybrid_note=HYBRID_NOTE,
        ),
        constants=[
            ConstantRow(
                id=c.id, label=c.label, value=_value(c), estimated=c.estimated,
                origin=(
                    "estimate" if c.estimated
                    else "dell" if c.reason.startswith("Dell US product page")
                    else "definition"
                ),
                reason=c.reason,
            )
            for c in cell.CONSTANTS
        ],
        source_label="Dell US product page, KM746",
        source_url=cell.PRODUCT_PAGE,
        read_on=cell.READ_ON,
    )


#: Built once at import: the response has no arguments.
CLAIMS = claims_response()
