"""Dell's figures for the Alienware Pro Wireless Gaming Mouse and what each
implies: the ``GET /api/claims`` payload.

Pure data built once at import from ``mouse.py`` and the engine's tables.
Nothing here is in the trace; the page it feeds exists so that every number
the trace quotes can be seen beside the sentence of Dell's it came from, or
beside the word "estimate".
"""

from __future__ import annotations

from . import mouse
from .engine import figures, motion_table, rate_rows
from .leveling import L
from .models import CapacityRow, ClaimsResponse, ConstantRow, DellFactRow

_UPPER = mouse.capacity_bounds(1.0)
_LIKELY = mouse.capacity_bounds(mouse.CHARGE_ETA)
_FIXED, _REPORTS = mouse.power_line()
_H8 = mouse.runtime_h(mouse.WIRED_ONLY_HZ)
_FLOOR = mouse.min_rate_no_clip(mouse.MAX_SPEED_IPS, mouse.MAX_DPI)
_SHARE = mouse.share_of_reflex(mouse.FAST_RATE_HZ)


def _capacity_row(row_id: str, label: str, c: mouse.Capacity, estimated: bool) -> CapacityRow:
    return CapacityRow(
        id=row_id, label=label, eta=c.eta, estimated=estimated,
        charge_wh=round(c.charge_wh, 6), draw_1khz_mw=round(c.draw_1khz_mw, 6),
        capacity_wh=round(c.capacity_wh, 6), capacity_mah=round(c.capacity_mah, 6),
        fixed_mw=round(c.fixed_mw, 6), per_report_uj=round(c.per_report_uj, 6),
    )


CLAIMS = ClaimsResponse(
    title="Dell's figures, and what follows from them",
    intro=L(
        novice=(
            "Everything this twin says starts from a handful of sentences "
            "on Dell's product page. This page lists them in Dell's words, "
            "then shows the arithmetic done on them. Where a number is "
            "Dell's it says so. Where it is worked out, or assumed, it says "
            "that instead, and shows the assumption beside the result."
        ),
        standard=(
            "Dell's statements in Dell's words, then the arithmetic on "
            "them. A number is marked Dell's, a definition, or the twin's "
            "estimate, and each estimate shows the assumption it rests on."
        ),
        expert="Dell's statements, then derived figures with their assumptions.",
    ),
    facts=[DellFactRow(id=f.id, label=f.label, text=f.text) for f in mouse.DELL],
    rates=rate_rows(),
    figures=figures(),
    line_note=L(
        novice=(
            "Dell gives two battery figures. The mouse lasts 120 hours at "
            "1,000 reports a second and 32 hours at 4,000, so at 4,000 it "
            f"drains {mouse.runtime_ratio():.2f} times as fast. Suppose the "
            "drain has two parts: one that is the same at every setting, "
            "and one that grows in step with the number of reports. Two "
            "figures are exactly enough to find the split, without knowing "
            f"anything about the battery: reports are {100 * _REPORTS:.1f}% "
            f"of the drain at 1 kHz and the fixed part is {100 * _FIXED:.1f}%. "
            "From there every other row follows. The rows marked estimate "
            "are read off that straight line. A real radio need not follow "
            "a straight line, for example if it has to resend more at high "
            "rates, and two points cannot show a curve."
        ),
        standard=(
            f"Dell's two run times give a drain ratio of {mouse.runtime_ratio():.2f} "
            "between 4 kHz and 1 kHz. Written as a fixed part plus a part "
            "proportional to report rate, that ratio alone puts "
            f"{100 * _REPORTS:.1f}% of the 1 kHz drain on reports and "
            f"{100 * _FIXED:.1f}% on the rest, with no knowledge of the "
            "cell. Rows marked estimate are read off that line. Two points "
            "fix a line and cannot test it: a radio that retransmits more "
            "at high rates would bend it."
        ),
        expert=(
            f"P(f) = a + bf through Dell's two points: ratio {mouse.runtime_ratio():.2f}, "
            f"a/b = {mouse.fixed_per_report_hz():.1f} Hz, {100 * _REPORTS:.1f}% reports at 1 kHz. "
            "Linearity assumed."
        ),
    ),
    response_note=L(
        novice=(
            "Dell's page says \"4KHz wireless - 0.25ms response times\" and "
            "\"8KHz wired - 0.125ms response times\". Each number is one "
            "second divided by the report rate: the gap between two "
            "reports. A click can wait that long only if it just missed a "
            "report. A click that lands at a random moment waits half the "
            "gap on average, which is the column next to it."
        ),
        standard=(
            "Dell's \"0.25ms\" at 4 kHz and \"0.125ms\" at 8 kHz are each "
            "the report interval, which is the worst-case wait. The average "
            "wait for a press that lands at a random moment is half the "
            "interval."
        ),
        expert="Dell's response times are intervals (worst case); the mean wait is half.",
    ),
    wired_note=L(
        novice=(
            "Dell offers 8 kHz only with the cable plugged in and does not "
            "say why. On the straight line above, the battery would last "
            f"about {_H8:.0f} hours at 8 kHz. A mouse that has to be "
            "charged that often is one possible reason to keep the setting "
            "on the cable. That is this twin's guess. Dell has not said it, "
            "and other reasons, such as the radio link itself, are just as "
            "possible."
        ),
        standard=(
            "Dell offers 8 kHz wired only and gives no reason. The line "
            f"gives about {_H8:.0f} hours at 8 kHz on the cell, which fits "
            "the choice. That is an inference, not Dell's explanation; a "
            "limit in the radio link would fit as well."
        ),
        expert=f"8 kHz wired only (no reason given). Line: about {_H8:.0f} h on the cell. Inference.",
    ),
    capacity=[
        _capacity_row("upper", "Every watt of the 1.50 W reaches the cell (upper bound)", _UPPER, False),
        _capacity_row(
            "likely",
            f"{100 * mouse.CHARGE_ETA:.0f}% of it reaches the cell (the twin's estimate)",
            _LIKELY, True,
        ),
    ],
    capacity_note=L(
        novice=(
            "Dell's page does not give the battery's size. It does give "
            "two things that bound it. The charging power is 1.50 watts, "
            "and five minutes of charging buys six hours of play at 1 kHz. "
            "Five minutes at 1.50 watts is at most "
            f"{_UPPER.charge_wh:.3f} watt-hours, so six hours of play "
            f"uses at most that, which is {_UPPER.draw_1khz_mw:.1f} "
            "milliwatts. At that draw, Dell's 120 hours needs "
            f"{_UPPER.capacity_wh:.1f} watt-hours. The battery cannot be "
            "bigger than that if Dell's sentences are all true and the "
            "1.50 watts is the most the charger delivers. If only "
            f"{100 * mouse.CHARGE_ETA:.0f}% of the charger's power reaches "
            "the battery, which is this twin's estimate, the answer is "
            f"{_LIKELY.capacity_wh:.1f} watt-hours. Neither number is "
            "Dell's. The run times on this page do not depend on either."
        ),
        standard=(
            "Dell states no capacity on the page read. Five minutes at "
            f"1.50 W is at most {_UPPER.charge_wh:.3f} Wh; over Dell's six "
            f"hours that is {_UPPER.draw_1khz_mw:.1f} mW at 1 kHz, and "
            f"over 120 hours {_UPPER.capacity_wh:.1f} Wh: an upper bound, "
            "if 1.50 W is the most the charger delivers. At an assumed "
            f"{100 * mouse.CHARGE_ETA:.0f}% into the cell it is "
            f"{_LIKELY.capacity_wh:.1f} Wh. Dell does not say where the "
            "1.50 W is measured. The run-time line uses neither figure."
        ),
        expert=(
            f"Cell at most {_UPPER.capacity_wh:.1f} Wh from 5 min at 1.50 W for 6 h; "
            f"{_LIKELY.capacity_wh:.1f} Wh at {100 * mouse.CHARGE_ETA:.0f}% (estimate). Not Dell's."
        ),
    ),
    motion=motion_table(),
    width_note=L(
        novice=(
            "Each report carries how far the mouse moved since the last "
            "one, as a count. The faster the hand and the higher the "
            "resolution, the bigger the count; the more reports a second, "
            "the smaller each one. A report has a fixed amount of room. "
            "Dell does not publish how much. If it is 16 bits for each "
            "direction, which is this twin's assumption, the largest count "
            f"is {mouse.report_field_max():,}. At Dell's two ceilings "
            "together, 650 inches a second at 26,000 DPI, the mouse would "
            f"need at least {_FLOOR:.0f} reports a second to fit. At "
            "resolutions and speeds people actually play at, every rate "
            "fits with room to spare."
        ),
        standard=(
            "Counts per report are hand speed times DPI over report rate. "
            "If each axis is a signed 16-bit field, the twin's assumption, "
            f"it holds {mouse.report_field_max():,}, so Dell's two ceilings "
            f"together need at least {_FLOOR:.0f} Hz. Dell publishes no "
            "report format, and some mice report motion differently at "
            "high rates."
        ),
        expert=(
            f"650 in/s x 26,000 DPI / {mouse.report_field_max():,} = {_FLOOR:.0f} Hz "
            "minimum, if the axis is signed 16-bit (assumed)."
        ),
    ),
    reflex_share=round(_SHARE, 6),
    reflex_note=L(
        novice=(
            "Going from 1 kHz to 4 kHz saves 0.375 of a millisecond on a "
            "typical click. Another twin in this collection, NvidiaReflex, "
            "follows the same click through the game and the graphics card "
            f"and finds {mouse.REFLEX_SAVED_MS:g} milliseconds to remove on "
            "its example machine. The mouse setting is worth about "
            f"{100 * _SHARE:.1f}% of that. Both numbers are illustrations "
            "of size, not measurements of any one game."
        ),
        standard=(
            "From 1 kHz to 4 kHz the average wait falls by 0.375 ms. The "
            "NvidiaReflex twin's default trace takes "
            f"{mouse.REFLEX_SAVED_MS:g} ms off the same click, so the rate "
            f"change is about {100 * _SHARE:.1f}% of that. The Reflex "
            "figure is that twin's illustrative machine."
        ),
        expert=(
            f"0.375 ms vs the Reflex twin's {mouse.REFLEX_SAVED_MS:g} ms: "
            f"{100 * _SHARE:.1f}%. Illustrative."
        ),
    ),
    not_stated=[
        "Battery capacity, in mAh or Wh",
        "The conditions of the 32-hour and 120-hour figures: status light, motion, test method",
        "Why 8 kHz is offered on the cable only",
        "The report format, including the width of each axis",
        "A debounce time for the optical switches",
        "Any latency for the radio link or the dongle",
        "Sleep timeouts",
    ],
    constants=[
        ConstantRow(
            id="runtime-1khz", label="Run time at 1 kHz", value="120 h",
            estimated=False, origin="dell", reason="\"120hrs at 1KHz\".",
        ),
        ConstantRow(
            id="runtime-4khz", label="Run time at 4 kHz", value="32 h",
            estimated=False, origin="dell", reason="\"Up to 32hrs at 4KHz\".",
        ),
        ConstantRow(
            id="fast-charge", label="Fast charge", value="5 min for 6 h at 1 kHz",
            estimated=False, origin="dell", reason="\"5-minute charge for 6hrs of 1KHz gameplay\".",
        ),
        ConstantRow(
            id="charge-w", label="Charging power", value="1.50 W",
            estimated=False, origin="dell",
            reason="Minimum and Maximum Charging Power in the specification table. The page does not say where it is measured.",
        ),
        ConstantRow(
            id="dpi", label="Top resolution", value="26,000 DPI",
            estimated=False, origin="dell", reason="Movement Resolution (dpi) in the specification table.",
        ),
        ConstantRow(
            id="speed", label="Top tracking speed", value="650 in/s",
            estimated=False, origin="dell", reason="Mouse Tracking Speed in the specification table.",
        ),
        ConstantRow(
            id="mean-wait", label="Average wait for the next report", value="half the interval",
            estimated=False, origin="definition",
            reason="The mean of a wait that is equally likely to be anything from nothing to one interval.",
        ),
        ConstantRow(
            id="line", label="Drain against report rate", value="a straight line",
            estimated=True, origin="estimate",
            reason="The simplest model two points allow: a fixed draw plus a fixed energy per report.",
        ),
        ConstantRow(
            id="extra-rates", label="125 Hz, 500 Hz and 2 kHz", value="not on Dell's page",
            estimated=True, origin="estimate",
            reason="Dell lists 1, 4 and 8 kHz. The other three are drawn to show the line and the report-width floor.",
        ),
        ConstantRow(
            id="report-bits", label="Report width, each axis", value=f"{mouse.REPORT_BITS} bits, signed",
            estimated=True, origin="estimate",
            reason="An assumption. Dell publishes no report format, and HID report layouts vary between mice.",
        ),
        ConstantRow(
            id="charge-eta", label="Share of 1.50 W reaching the cell",
            value=f"{100 * mouse.CHARGE_ETA:.0f}%", estimated=True, origin="estimate",
            reason="A round figure for a small charger; not from Dell. Used only for the second capacity row.",
        ),
        ConstantRow(
            id="cell-v", label="Nominal cell voltage", value=f"{mouse.CELL_NOMINAL_V} V",
            estimated=True, origin="estimate",
            reason="The usual nominal voltage of a lithium-ion polymer cell. Used only to state watt-hours as milliamp-hours.",
        ),
        ConstantRow(
            id="reflex", label="What Reflex saves on the same click",
            value=f"{mouse.REFLEX_SAVED_MS:g} ms", estimated=True, origin="twin",
            reason="The NvidiaReflex twin's default trace: 40.0 ms without Reflex, 23.5 ms with it. Illustrative there.",
        ),
    ],
    source_label="Dell: Alienware Pro Wireless Gaming Mouse, US product page",
    source_url=mouse.PRODUCT_PAGE,
    read_on=mouse.READ_ON,
)
