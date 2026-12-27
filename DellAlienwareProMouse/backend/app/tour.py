"""The narrated tour of the Alienware Pro Wireless Gaming Mouse: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
that follow one button press across the map at 4 kHz, from the finger to the
computer's USB port. The frontend player owns the clock; nothing here knows
about time, IO or the web (AST-checked in ``tests/test_tour.py``, the same
rule as ``engine.py``).

The signature beat is ``half-the-interval-not-the-interval``: the press
waits for the next report, half the interval on average and the whole
interval at worst, and Dell's "0.25ms response times" is the whole interval.
Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; each beat's ``trace_cursor`` is the
step whose description says the same thing, and the numbers in the scripts
are read from that step.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model. There are two:

    0  what sits outside the mouse: the dongle, the cable and the computer
    1  the mouse: switch, sensor, controller, radio, USB-C port, cell, and
       the report interval drawn under them
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourPhoto,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from . import mouse
from .engine import simulate
from .leveling import L
from .models import MouseAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "half-the-interval-not-the-interval"

_OUTSIDE = 0
_MOUSE = 1


def layer_map(anatomy: MouseAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its zone so a new region lands
    somewhere sensible without an edit here."""
    return {
        region.id: _MOUSE if region.zone == "mouse" else _OUTSIDE
        for region in anatomy.regions
    }


#: No photographs: none of the product is licensed for this repo.
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def _photos() -> list[TourPhoto]:
    return []


def _g(x: float) -> str:
    return f"{x:.6g}"


def _n(x: float, digits: int = 0) -> str:
    return f"{x:,.{digits}f}"


def build_tour(anatomy: MouseAnatomy) -> Tour:
    """The mouse tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    trace = simulate()
    rest, sample, report, hop, end = trace[0], trace[3], trace[4], trace[5], trace[6]
    gap = _g(report.interval_ms)
    avg = _g(report.wait_ms)
    saved = _g(report.wait_saved_ms)
    hours = _n(rest.runtime_h)
    drain = _n(hop.drain_relative, 2)
    share = _n(100 * hop.report_drain / hop.drain_relative, 1)
    base_share = _n(100 * mouse.power_line()[1], 1)
    cpr = f"{int(sample.counts_per_report + 0.5):,}"
    top = _n(sample.report_field_max)
    floor_hz = _n(mouse.min_rate_no_clip(sample.speed_ips, sample.dpi))
    given = _n(end.hours_given_up)
    h8 = _n(mouse.runtime_h(mouse.WIRED_ONLY_HZ))
    reflex = _g(mouse.REFLEX_SAVED_MS)
    pct = _n(100 * mouse.share_of_reflex(report.rate_hz), 1)

    steps = [
        TourStep(
            id="a-mouse-that-reports",
            title="A mouse that reports",
            script=L(
                novice=(
                    "This is a map of what happens to one click inside a "
                    "wireless gaming mouse. Read it from left to right: the "
                    "switch under the button and the sensor underneath, the "
                    "controller chip, the radio, the small dongle in the "
                    "computer, and the computer. A mouse does not send a "
                    "click the instant it happens. It sends messages called "
                    "reports at a steady rate, and the click rides on the "
                    "next one. This mouse is set to 4,000 reports a second, "
                    f"so one goes out every {gap} milliseconds. Dell says "
                    f"the battery lasts {hours} hours at this setting."
                ),
                standard=(
                    "The Alienware Pro Wireless Gaming Mouse, drawn as the "
                    "path one press takes: switch and sensor, controller, "
                    "2.4 GHz radio, dongle, computer. The mouse reports at "
                    f"a fixed rate, 4 kHz here, one report every {gap} ms, "
                    "and a press goes out with the next report. Dell states "
                    f"up to {hours} hours at this rate."
                ),
                expert=(
                    f"Press path at 4 kHz: {gap} ms report interval, "
                    f"{hours} h (Dell)."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=22_000,
        ),
        TourStep(
            id="the-press-lands-anywhere",
            title="The press lands anywhere",
            script=L(
                novice=(
                    "The finger comes down. The bar along the bottom of the "
                    f"map is the gap between two reports, {gap} "
                    "milliseconds wide. The finger has no way to time "
                    "itself to that gap, so the press can land anywhere "
                    "along the bar, and no spot is more likely than "
                    "another. Keep that in mind: it decides how long the "
                    "click waits."
                ),
                standard=(
                    "The press lands at a moment the report clock knows "
                    f"nothing of: equally likely anywhere in the {gap} ms "
                    "interval drawn under the mouse. That is the only fact "
                    "the two waits ahead depend on."
                ),
                expert=f"Press: uniform over the {gap} ms interval.",
            ),
            camera=frame("switch", "interval"),
            region_ids=["switch", "interval"],
            layer_reveal=_MOUSE,
            trace_cursor=1,
            duration_ms=18_000,
        ),
        TourStep(
            id="light-not-contacts",
            title="Light, not contacts",
            script=L(
                novice=(
                    "Under the button is the switch. Most mice use two "
                    "metal contacts, which bounce for an instant when they "
                    "close, so the mouse has to wait before it trusts the "
                    "press. Dell says this mouse uses optical switches, "
                    "where the press cuts a beam of light. Light does not "
                    "bounce. Dell says the result is faster and gives no "
                    "number, so this twin adds no time for this stage."
                ),
                standard=(
                    "Dell describes optical switches under Magnetic-Force "
                    "Keyplates and faster debounce, with no figure. A cut "
                    "beam has no contact bounce to wait out. The twin adds "
                    "no time here, because Dell gives none."
                ),
                expert="Optical switch; debounce unpublished, 0 ms added.",
            ),
            camera=frame("switch", "controller"),
            region_ids=["switch", "controller"],
            layer_reveal=_MOUSE,
            trace_cursor=2,
            duration_ms=18_000,
        ),
        TourStep(
            id="counts-in-the-same-report",
            title="Counts in the same report",
            script=L(
                novice=(
                    "The report that carries the click also carries how "
                    "far the mouse has moved, as a count from the sensor. "
                    "At the fastest hand speed and highest resolution Dell "
                    f"lists, that is {cpr} counts between two reports. A "
                    "report has limited room for the number. If the room "
                    "is 16 bits, which is this twin's assumption and not "
                    f"something Dell states, it holds {top}, so this fits. "
                    f"Below about {floor_hz} reports a second it would not."
                ),
                standard=(
                    "The same report carries the motion since the last "
                    "one. At Dell's 650 inches a second and 26,000 DPI "
                    f"that is {cpr} counts per report at 4 kHz. A signed "
                    f"16-bit field, the twin's assumption, holds {top}; "
                    f"only a rate under about {floor_hz} Hz would clip."
                ),
                expert=(
                    f"{cpr} counts/report at maxima vs {top} (16-bit "
                    f"assumed); floor about {floor_hz} Hz."
                ),
            ),
            camera=frame("sensor", "controller"),
            region_ids=["sensor", "controller"],
            layer_reveal=_MOUSE,
            trace_cursor=3,
            duration_ms=20_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Half the interval, not the interval",
            script=L(
                novice=(
                    "Now the click waits for the next report. Look at the "
                    "bar. If the press landed just after a report left, it "
                    f"waits the whole bar: {gap} milliseconds. If it landed "
                    "just before one, it waits almost nothing. Every case "
                    "in between is equally likely, so the usual wait is "
                    f"half the bar: {avg} milliseconds. Dell's page says "
                    "\"0.25ms response times\" for this setting. That is "
                    "the whole bar, the longest wait, not the usual one. "
                    "At 1,000 reports a second the usual wait is half a "
                    f"millisecond, so this setting saves {saved} of a "
                    "millisecond on a typical click."
                ),
                standard=(
                    "The press waits for the next report: the whole "
                    f"interval, {gap} ms, if it just missed one, and half "
                    f"of it, {avg} ms, on average. Dell's \"0.25ms "
                    "response times\" at 4 kHz is the interval, the worst "
                    "case. Against 1 kHz, where the average is 0.5 ms, 4 "
                    f"kHz saves {saved} ms."
                ),
                expert=(
                    f"Mean wait {avg} ms, worst {gap} ms. Dell's 0.25 ms "
                    f"is the interval. Saves {saved} ms vs 1 kHz."
                ),
            ),
            camera=frame("controller", "radio", "interval"),
            region_ids=["controller", "radio", "interval"],
            layer_reveal=_MOUSE,
            trace_cursor=4,
            duration_ms=34_000,
        ),
        TourStep(
            id="every-report-is-paid-for",
            title="Every report is paid for",
            script=L(
                novice=(
                    "The report crosses to the dongle by radio, and each "
                    "one costs the battery a little energy. Dell gives two "
                    "battery figures: 120 hours at 1,000 reports a second "
                    f"and {hours} hours at 4,000. Join them with a "
                    "straight line and the battery's drain splits in two: "
                    "a small part that never changes and a part that grows "
                    f"with every report. At 1,000, reports are {base_share}% "
                    f"of the drain. At 4,000 they are {share}%, and the "
                    f"battery empties {drain} times as fast. Dell offers "
                    "8,000 reports a second only on the cable and does not "
                    "say why. On this line the battery would last about "
                    f"{h8} hours there, which would fit, and that is this "
                    "twin's guess."
                ),
                standard=(
                    "Every report is a transmission. Dell's 120 hours at 1 "
                    f"kHz and {hours} hours at 4 kHz, read as a straight "
                    f"line in report rate, put {base_share}% of the 1 kHz "
                    f"drain and {share}% of the 4 kHz drain on reports: "
                    f"{drain} times the drain for four times the rate. On "
                    f"that line 8 kHz would last about {h8} hours, which "
                    "fits Dell offering it wired only; Dell gives no "
                    "reason, and the line is the twin's."
                ),
                expert=(
                    f"Line through Dell's two run times: {share}% reports "
                    f"at 4 kHz, {drain}x drain. 8 kHz: about {h8} h "
                    "(inference)."
                ),
            ),
            camera=frame("cell", "controller", "radio", "dongle"),
            region_ids=["cell", "controller", "radio", "dongle"],
            layer_reveal=_MOUSE,
            trace_cursor=5,
            duration_ms=30_000,
        ),
        TourStep(
            id="what-the-rate-bought",
            title="What the rate bought",
            script=L(
                novice=(
                    "The dongle hands the report to the computer, and the "
                    "game can see the click. Add it up against 1,000 "
                    f"reports a second: {saved} of a millisecond saved on "
                    f"a typical click, and {given} hours less battery. For "
                    "a sense of scale, the NvidiaReflex twin in this "
                    f"collection removes {reflex} milliseconds from the "
                    "same click further along, so the mouse setting is "
                    f"worth about {pct}% of that. The two battery figures "
                    "and the report rates are Dell's. The straight line "
                    "between them is this twin's."
                ),
                standard=(
                    "At the computer's USB port the trade is complete: "
                    f"{saved} ms of average wait bought for {given} of 120 "
                    "hours. The NvidiaReflex twin's default trace takes "
                    f"{reflex} ms off the same click, so the rate is about "
                    f"{pct}% of that. Dell states the rates and the two "
                    "run times; the line is the twin's."
                ),
                expert=(
                    f"{saved} ms for {given} h; {pct}% of the Reflex "
                    f"twin's {reflex} ms."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=6,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="alienware-pro-mouse-tour",
        title="One press at 4 kHz: half the interval, 3.75 times the drain",
        intro=L(
            novice=(
                "A guided walk through one click on a wireless gaming "
                "mouse, narrated beat by beat. Sit back and watch, or "
                "pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk through one press, from switch to USB "
                "port. Watch it play, or pause and explore; Resume tour "
                "brings the camera back."
            ),
            expert="Narrated press trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: MouseAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
