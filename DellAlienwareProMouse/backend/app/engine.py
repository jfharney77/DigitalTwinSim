"""Pure engine for the Alienware Pro Wireless Gaming Mouse twin.

``simulate()`` returns the deterministic trace of one button press on one
mouse at one report rate, from the finger to the computer's USB port:
at rest, the press, the optical switch, the motion counted since the last
report, the wait for the next report, the hop to the computer (2.4 GHz to
the dongle, or the cable at 8 kHz), and the computer. Same purity rule as
every twin in this repo: no FastAPI, no IO, no timers, no randomness. The
frontend owns the playback clock.

Every number on a state comes from ``mouse.py`` and ``twinkit.reportrate``,
and the prose reads its numbers from the same run. Two identities hold on
every step and ``tests/test_engine.py`` rebuilds each side independently:

    wait_ms        == interval_ms / 2          (the average is half the interval)
    drain_relative == fixed_drain + report_drain

What is Dell's and what is the twin's. Dell states the three rates (1, 4 and
8 kHz, the last wired only), 32 hours at 4 kHz and 120 hours at 1 kHz, the
"0.25ms" and "0.125ms" response times, 26,000 DPI and 650 inches a second
(product page, ``sources.json``). The straight line through the two run
times, the run time at every other rate, the 16-bit report field and the
rates 125, 500 and 2,000 Hz are the twin's. Dell publishes no time for the
switch, the radio or the USB port, so the trace's clock counts only the wait
for the next report. Each surface that shows a number says whose it is.
"""

from __future__ import annotations

from . import mouse
from .leveling import L
from .models import ClickState, MotionCell, MouseFigures, RateRow

#: The default trace: Dell's headline wireless rate, at the sensor's ceilings.
DEFAULT_RATE_HZ = mouse.FAST_RATE_HZ
DEFAULT_DPI = mouse.MAX_DPI
DEFAULT_SPEED_IPS = float(mouse.MAX_SPEED_IPS)

#: The other rates, each played by ``?scenario=<id>``.
SCENARIO_RATES: dict[str, int] = {
    "rate-125hz": 125,
    "rate-500hz": 500,
    "rate-1khz": 1000,
    "rate-2khz": 2000,
    "wired-8khz": 8000,
}

#: The resolutions and hand speeds of the report-width table. The last of
#: each is Dell's ceiling; the others are round numbers of the twin's.
MOTION_DPI = (800, 1600, 3200, mouse.MAX_DPI)
MOTION_SPEED_IPS = (50.0, 200.0, 400.0, float(mouse.MAX_SPEED_IPS))

#: The regions each hop lights.
WIRELESS_PATH = ["radio", "dongle"]
WIRED_PATH = ["usb-c", "cable"]


def link_of(rate_hz: int) -> str:
    return "wireless" if mouse.offered_wireless(rate_hz) else "wired"


def scenario_of(rate_hz: int) -> str | None:
    return next((k for k, v in SCENARIO_RATES.items() if v == rate_hz), None)


def figures() -> MouseFigures:
    fixed, reports = mouse.power_line()
    return MouseFigures(
        runtime_ratio=mouse.runtime_ratio(),
        fixed_share=fixed,
        report_share=reports,
        fixed_as_rate_hz=mouse.fixed_per_report_hz(),
        report_bits=mouse.REPORT_BITS,
        report_field_max=mouse.report_field_max(),
        max_dpi=mouse.MAX_DPI,
        max_speed_ips=float(mouse.MAX_SPEED_IPS),
        min_rate_no_clip_hz=mouse.min_rate_no_clip(mouse.MAX_SPEED_IPS, mouse.MAX_DPI),
        reflex_saved_ms=mouse.REFLEX_SAVED_MS,
    )


def rate_rows() -> list[RateRow]:
    """Every rate the twin draws, on the line through Dell's two run times."""
    return [
        RateRow(
            rate_hz=f,
            scenario=scenario_of(f),
            link=link_of(f),
            on_dells_page=mouse.on_dells_page(f),
            wireless_offered=mouse.offered_wireless(f),
            interval_ms=mouse.interval_ms(f),
            wait_ms=mouse.avg_wait_ms(f),
            dell_response_ms=mouse.DELL_RESPONSE_MS.get(f),
            drain_relative=_r(mouse.drain_relative(f)),
            runtime_h=_r(mouse.runtime_h(f)),
            runtime_source="dell" if mouse.runtime_is_dells(f) else "estimate",
            wait_saved_ms=mouse.wait_saved_ms(f),
            hours_given_up=_r(mouse.hours_given_up(f)),
            ms_bought_per_hour_of_battery=_r(mouse.ms_bought_per_hour(f), 9),
            counts_per_report_at_max=_r(
                mouse.counts_per_report(f, mouse.MAX_SPEED_IPS, mouse.MAX_DPI)
            ),
            clips_at_max=mouse.clips(f, mouse.MAX_SPEED_IPS, mouse.MAX_DPI),
        )
        for f in mouse.RATES_HZ
    ]


def motion_table() -> list[MotionCell]:
    """Each hand speed at each resolution against every rate."""
    return [
        MotionCell(
            dpi=dpi,
            speed_ips=speed,
            counts_per_second=mouse.counts_per_second(speed, dpi),
            min_rate_hz=_r(mouse.min_rate_no_clip(speed, dpi)),
            counts_per_report=[_r(mouse.counts_per_report(f, speed, dpi)) for f in mouse.RATES_HZ],
            clips=[mouse.clips(f, speed, dpi) for f in mouse.RATES_HZ],
        )
        for dpi in MOTION_DPI
        for speed in MOTION_SPEED_IPS
    ]


def _r(x: float, places: int = 6) -> float:
    """Six decimal places on the wire, and never "-0"."""
    return round(x, places) + 0.0


def _events(link: str) -> list[dict]:
    hop = "dongle" if link == "wireless" else "cable"
    return [
        dict(phase="idle", cost=1),
        dict(phase="press", cost=2),
        dict(phase="switch", cost=2),
        dict(phase="sample", cost=3),
        dict(phase="report", cost=6),
        dict(phase=hop, cost=4),
        dict(phase="host", cost=3),
    ]


def _active(phase: str, link: str) -> tuple[list[str], list[str]]:
    """Lit regions and the regions the press is moving through."""
    path = WIRELESS_PATH if link == "wireless" else WIRED_PATH
    out = path[0]
    if phase == "idle":
        # Reporting with nothing pressed: the sensor is read, the controller
        # builds a report, and it goes out, every interval.
        return ["sensor", "controller", *path, "host", "cell", "interval"], []
    if phase == "press":
        return ["switch", "interval"], []
    if phase == "switch":
        return ["switch", "controller"], ["switch", "controller"]
    if phase == "sample":
        return ["sensor", "controller"], ["sensor", "controller"]
    if phase == "report":
        return ["controller", out, "interval"], ["controller", out]
    if phase == "dongle":
        return ["cell", "controller", "radio", "dongle"], ["radio", "dongle"]
    if phase == "cable":
        return ["usb-c", "cable", "host", "cell"], ["usb-c", "cable", "host"]
    if phase == "host":
        last = path[1]
        return [last, "host"], [last, "host"]
    raise ValueError(f"unknown phase {phase!r}")


def _run(rate_hz: int, dpi: int, speed_ips: float) -> list[dict]:
    """One row of numbers per step, with no prose."""
    link = link_of(rate_hz)
    interval = mouse.interval_ms(rate_hz)
    wait = mouse.avg_wait_ms(rate_hz)
    fixed = _r(mouse.fixed_drain())
    reports = _r(mouse.report_drain(rate_hz))
    # The total is the sum of the rounded parts, so the identity holds
    # exactly on the wire and not merely to a millionth.
    drain = fixed + reports
    rows = []
    for i, e in enumerate(_events(link)):
        waited = e["phase"] in ("report", "dongle", "cable", "host")
        rows.append(dict(
            step=i, phase=e["phase"], link=link,
            rate_hz=rate_hz,
            rate_on_dells_page=mouse.on_dells_page(rate_hz),
            wireless_offered=mouse.offered_wireless(rate_hz),
            interval_ms=interval, wait_ms=wait,
            worst_wait_ms=mouse.worst_wait_ms(rate_hz),
            dell_response_ms=mouse.DELL_RESPONSE_MS.get(rate_hz),
            wait_saved_ms=mouse.wait_saved_ms(rate_hz),
            drain_relative=drain, fixed_drain=fixed, report_drain=reports,
            drain_unplaced=_r(mouse.drain_relative(rate_hz) - mouse.fixed_drain()
                              - mouse.report_drain(rate_hz)),
            runtime_h=_r(mouse.runtime_h(rate_hz)),
            runtime_source="dell" if mouse.runtime_is_dells(rate_hz) else "estimate",
            hours_given_up=_r(mouse.hours_given_up(rate_hz)),
            ms_bought_per_hour_of_battery=_r(mouse.ms_bought_per_hour(rate_hz), 9),
            dpi=dpi, speed_ips=speed_ips,
            counts_per_report=_r(mouse.counts_per_report(rate_hz, speed_ips, dpi)),
            report_field_max=mouse.report_field_max(),
            clips=mouse.clips(rate_hz, speed_ips, dpi),
            click_age_ms=wait if waited else 0.0,
            cycle_cost=e["cost"],
        ))
    return rows


# --- prose ---------------------------------------------------------------------


def rate_name(rate_hz: int) -> str:
    return f"{rate_hz // 1000} kHz" if rate_hz % 1000 == 0 else f"{rate_hz} Hz"


def _g(x: float) -> str:
    """A millisecond figure with no trailing zeros: 0.125, 0.0625, 4."""
    return f"{x:.6g}"


def _n(x: float, digits: int = 0) -> str:
    return f"{x:,.{digits}f}"


def _count(x: float) -> str:
    """A whole number of counts, halves rounded up as the page rounds them."""
    return f"{int(x + 0.5):,}"


def _prose(row: dict) -> list[tuple[str, str]]:
    """(label, description) for each step of one rate's trace."""
    f = row["rate_hz"]
    wired = row["link"] == "wired"
    R = rate_name(f)
    per_s = _n(f)
    gap = _g(row["interval_ms"])
    avg = _g(row["wait_ms"])
    hours = _n(row["runtime_h"])
    drain = _n(row["drain_relative"], 2)
    share = _n(100 * row["report_drain"] / row["drain_relative"], 1)
    base_share = _n(100 * mouse.power_line()[1], 1)
    cps = _n(mouse.counts_per_second(row["speed_ips"], row["dpi"]) / 1e6, 1)
    cpr = _count(row["counts_per_report"])
    top = _n(row["report_field_max"])
    floor_hz = _n(mouse.min_rate_no_clip(row["speed_ips"], row["dpi"]))
    saved = row["wait_saved_ms"]
    given = row["hours_given_up"]
    bought_us = _n(row["ms_bought_per_hour_of_battery"] * 1000.0, 2)
    reflex = _g(mouse.REFLEX_SAVED_MS)
    pct = _n(100 * abs(mouse.share_of_reflex(f)), 1)

    # --- fragments that depend on which rate this is --------------------------
    if f in (mouse.BASE_RATE_HZ, mouse.FAST_RATE_HZ):
        listed = f"{R} is one of the rates Dell lists."
        listed_1 = f"Dell's page lists {R} as one of this mouse's settings."
        life = f"{hours} hours on a full charge, which is Dell's own figure"
        life_5 = f"{hours} h (Dell)"
    elif wired:
        listed = f"{R} is on Dell's page as the wired rate."
        listed_1 = (
            f"Dell's page lists {R} and says it is for the cable only: \"4KHz "
            "wireless\" and \"8KHz wired\"."
        )
        life = (
            f"about {hours} hours on a full charge if it ran from the cell, "
            "which is the twin's estimate for a mode Dell does not offer"
        )
        life_5 = f"about {hours} h on the cell (estimate; not offered)"
    else:
        listed = (
            f"{R} is not on Dell's page, which lists 1, 4 and 8 kHz; it is "
            "here to show the line."
        )
        listed_1 = (
            f"Dell's page lists 1, 4 and 8 kHz for this mouse and does not "
            f"mention {R}. This twin includes it only to show how the "
            "numbers change with the rate."
        )
        life = (
            f"about {hours} hours on a full charge, an estimate from Dell's "
            "two figures"
        )
        life_5 = f"about {hours} h (estimate)"

    if row["clips"]:
        fits = (
            f"so a flick that fast at that resolution does not fit in one "
            f"report at {R}: any rate under about {floor_hz} Hz clips it"
        )
        fits_1 = (
            f"That is more than the report can hold at {R}, so the fastest "
            "flick at the highest resolution would be cut short. Any rate "
            f"below about {floor_hz} reports a second has that problem"
        )
        fits_5 = f"clips below about {floor_hz} Hz"
    else:
        fits = (
            f"so it fits at {R}; only a rate under about {floor_hz} Hz "
            "would clip it"
        )
        fits_1 = (
            f"That fits at {R} with room to spare. Only a rate below about "
            f"{floor_hz} reports a second would be too slow to carry it"
        )
        fits_5 = f"fits; clips below about {floor_hz} Hz"

    if f == mouse.FAST_RATE_HZ:
        quote = (
            "Dell's page says \"4KHz wireless - 0.25ms response times\": "
            "that is the whole interval, the worst case, not the average."
        )
        quote_1 = (
            "Dell's page says \"4KHz wireless - 0.25ms response times\". "
            "That 0.25 is the full gap between two reports, which is the "
            "longest a press can wait. The usual wait is half of it."
        )
        quote_5 = "Dell's \"0.25ms\" is the interval."
    elif wired:
        quote = (
            "Dell's page says \"8KHz wired - 0.125ms response times\": that "
            "is the whole interval, the worst case, not the average."
        )
        quote_1 = (
            "Dell's page says \"8KHz wired - 0.125ms response times\". That "
            "0.125 is the full gap between two reports, which is the longest "
            "a press can wait. The usual wait is half of it."
        )
        quote_5 = "Dell's \"0.125ms\" is the interval."
    else:
        quote = (
            "Dell's page gives a response time only at 4 kHz and 8 kHz, "
            "0.25 ms and 0.125 ms, and each is the whole interval at that "
            "rate, not the average."
        )
        quote_1 = (
            "Dell's page gives a response time for 4 kHz and for 8 kHz "
            "only, 0.25 and 0.125 milliseconds. Each of those is the full "
            "gap between two reports at that setting, the longest wait and "
            "not the usual one."
        )
        quote_5 = "Dell quotes intervals (0.25, 0.125 ms) at 4 and 8 kHz only."

    if saved > 0:
        versus = f"Against 1 kHz, where the average is 0.5 ms, {R} saves {_g(saved)} ms."
        versus_1 = (
            "At 1,000 reports a second the usual wait is half a "
            f"millisecond, so {R} saves {_g(saved)} of a millisecond on a "
            "typical press."
        )
        versus_5 = f"Saves {_g(saved)} ms vs 1 kHz."
    elif saved < 0:
        versus = f"Against 1 kHz, where the average is 0.5 ms, {R} adds {_g(-saved)} ms."
        versus_1 = (
            "At 1,000 reports a second the usual wait is half a "
            f"millisecond, so {R} adds {_g(-saved)} milliseconds to a "
            "typical press."
        )
        versus_5 = f"Adds {_g(-saved)} ms vs 1 kHz."
    else:
        versus = "1 kHz is the rate every other rate on this page is measured against."
        versus_1 = (
            "This is the setting the others on this page are compared "
            "with, so there is nothing saved or added here."
        )
        versus_5 = "Baseline rate."

    if wired:
        end_label = f"At the computer: {_g(saved)} ms saved, on the cable"
        end = (
            f"The cable hands the report to the computer's USB port and the "
            f"game can read the click. Set against 1 kHz, {R} saves "
            f"{_g(saved)} ms of average wait. On the cable that costs no run "
            f"time; on the cell it would give up about {_n(given)} of 1 "
            f"kHz's 120 hours, {bought_us} microseconds saved per hour. In "
            f"the NvidiaReflex twin's default machine Reflex takes {reflex} "
            f"ms off the same click, so the rate is worth about {pct}% of "
            "that. No time is counted for the cable or the port: Dell "
            "publishes none."
        )
        end_1 = (
            f"The report reaches the computer through the cable, and the "
            f"game can now see the click. Compared with 1,000 reports a "
            f"second, {R} saved {_g(saved)} of a millisecond on a typical "
            "press. On the cable the mouse is being powered, so that saving "
            "costs no battery time. If the cell had to pay for it, the "
            f"twin's estimate is about {_n(given)} hours given up out of "
            f"120, or {bought_us} millionths of a second saved for each "
            "hour. For scale, another twin in this collection, "
            f"NvidiaReflex, removes {reflex} milliseconds from the same "
            f"click, so the rate setting is worth about {pct}% of that. "
            "This twin adds no time for the cable or the USB port, because "
            "Dell gives none."
        )
        end_2 = (
            f"The report reaches the computer over the cable. Against 1 "
            f"kHz, {R} saves {_g(saved)} ms on a typical press and, on the "
            "cable, costs no battery time. On the cell it would cost about "
            f"{_n(given)} of 120 hours (estimate). The NvidiaReflex twin "
            f"removes {reflex} ms from the same click; this is about {pct}% "
            "of that."
        )
        end_4 = (
            f"Host has the report. Vs 1 kHz: -{_g(saved)} ms average wait, "
            f"no run-time cost wired; on the cell about {_n(given)} h of 120 "
            f"(estimate), {bought_us} µs per hour. About {pct}% of the "
            f"Reflex twin's {reflex} ms. Cable and port time not counted."
        )
        end_5 = f"-{_g(saved)} ms vs 1 kHz; {pct}% of Reflex's {reflex} ms. Wired."
    elif saved > 0:
        end_label = f"At the computer: {_g(saved)} ms bought for {_n(given)} hours"
        end = (
            f"The dongle hands the report to the computer's USB port and "
            f"the game can read the click. Set against 1 kHz, {R} bought "
            f"{_g(saved)} ms of average wait and gave up {_n(given)} of 120 "
            f"hours of run time: {bought_us} microseconds saved per hour "
            f"given up. In the NvidiaReflex twin's default machine Reflex "
            f"takes {reflex} ms off the same click, so the rate is worth "
            f"about {pct}% of that. No time is counted for the radio or "
            "the port: Dell publishes none."
        )
        end_1 = (
            f"The dongle passes the report to the computer, and the game "
            f"can now see the click. Compared with 1,000 reports a second, "
            f"{R} saved {_g(saved)} of a millisecond on a typical press, and "
            f"the battery lasts {_n(given)} hours less out of 120. That "
            f"works out at {bought_us} millionths of a second saved for "
            "each hour of battery given up. For scale, another twin in this "
            f"collection, NvidiaReflex, removes {reflex} milliseconds from "
            f"the same click, so the rate setting is worth about {pct}% of "
            "that. This twin adds no time for the radio or the USB port, "
            "because Dell gives none."
        )
        end_2 = (
            f"The report reaches the computer through the dongle. Against "
            f"1 kHz, {R} saves {_g(saved)} ms on a typical press and costs "
            f"{_n(given)} of 120 hours of battery, {bought_us} millionths "
            "of a second per hour. The NvidiaReflex twin removes "
            f"{reflex} ms from the same click; this is about {pct}% of that."
        )
        end_4 = (
            f"Host has the report. Vs 1 kHz: -{_g(saved)} ms average wait "
            f"for -{_n(given)} h of 120, {bought_us} µs per hour. About "
            f"{pct}% of the Reflex twin's {reflex} ms. Radio and port time "
            "not counted."
        )
        end_5 = (
            f"-{_g(saved)} ms for -{_n(given)} h; {bought_us} µs/h; {pct}% "
            f"of Reflex's {reflex} ms."
        )
    elif saved < 0:
        end_label = f"At the computer: {_n(-given)} hours gained for {_g(-saved)} ms"
        end = (
            f"The dongle hands the report to the computer's USB port and "
            f"the game can read the click. Set against 1 kHz, {R} gains "
            f"about {_n(-given)} hours of run time on the twin's line and "
            f"adds {_g(-saved)} ms of average wait: {bought_us} "
            "microseconds added per hour gained. In the NvidiaReflex twin's "
            f"default machine Reflex takes {reflex} ms off the same click, "
            f"so the rate costs about {pct}% of that. No time is counted "
            "for the radio or the port: Dell publishes none."
        )
        end_1 = (
            f"The dongle passes the report to the computer, and the game "
            f"can now see the click. Compared with 1,000 reports a second, "
            f"{R} adds {_g(-saved)} milliseconds to a typical press, and on "
            f"this twin's estimate the battery lasts about {_n(-given)} "
            f"hours longer. That works out at {bought_us} millionths of a "
            "second added for each hour gained. For scale, another twin in "
            f"this collection, NvidiaReflex, removes {reflex} milliseconds "
            f"from the same click, so this setting gives back about {pct}% "
            "of that. This twin adds no time for the radio or the USB "
            "port, because Dell gives none."
        )
        end_2 = (
            f"The report reaches the computer through the dongle. Against "
            f"1 kHz, {R} adds {_g(-saved)} ms to a typical press and gains "
            f"about {_n(-given)} hours of battery (estimate). The "
            f"NvidiaReflex twin removes {reflex} ms from the same click; "
            f"this gives back about {pct}% of that."
        )
        end_4 = (
            f"Host has the report. Vs 1 kHz: +{_g(-saved)} ms average wait "
            f"for +{_n(-given)} h (estimate), {bought_us} µs per hour. "
            f"About {pct}% of the Reflex twin's {reflex} ms. Radio and port "
            "time not counted."
        )
        end_5 = (
            f"+{_g(-saved)} ms for +{_n(-given)} h (est.); {pct}% of "
            f"Reflex's {reflex} ms."
        )
    else:
        end_label = "At the computer: the rate the others are measured against"
        end = (
            "The dongle hands the report to the computer's USB port and "
            "the game can read the click. 1 kHz is the rate every other "
            "rate here is compared with, so nothing is bought and nothing "
            "is given up: an average wait of 0.5 ms and Dell's 120 hours. "
            f"In the NvidiaReflex twin's default machine Reflex takes "
            f"{reflex} ms off the same click, and that twin's first stage "
            "assumes this rate. No time is counted for the radio or the "
            "port: Dell publishes none."
        )
        end_1 = (
            "The dongle passes the report to the computer, and the game "
            "can now see the click. This setting, 1,000 reports a second, "
            "is the one the others are compared with, so there is no trade "
            "to count: a typical press waits half a millisecond and the "
            "battery lasts the 120 hours Dell states. Another twin in this "
            f"collection, NvidiaReflex, removes {reflex} milliseconds from "
            "the same click and assumes this setting for its mouse. This "
            "twin adds no time for the radio or the USB port, because Dell "
            "gives none."
        )
        end_2 = (
            "The report reaches the computer through the dongle. 1 kHz is "
            "the comparison rate: a typical press waits 0.5 ms and the "
            "battery lasts Dell's 120 hours. The NvidiaReflex twin removes "
            f"{reflex} ms from the same click and assumes this rate."
        )
        end_4 = (
            "Host has the report. Baseline: 0.5 ms average wait, 120 h "
            f"(Dell). The Reflex twin's {reflex} ms assumes this rate. "
            "Radio and port time not counted."
        )
        end_5 = "Baseline: 0.5 ms, 120 h (Dell)."

    # --- the hop ----------------------------------------------------------------
    if wired:
        hop_label = f"Down the cable: why {R} is not offered on the cell"
        hop = (
            "The report runs down the 2 m cable, which also powers the "
            "mouse and charges the cell at Dell's 1.50 W. Dell offers "
            f"{R} on the cable only and gives no reason. On the straight "
            f"line through its two run times, {R} would drain the cell "
            f"{drain} times as fast as 1 kHz and last about {hours} hours, "
            f"with {share}% of the drain going on reports. That fits the "
            "choice; it is the twin's inference, not Dell's explanation."
        )
        hop_1 = (
            "At this setting the report travels down the 2 metre cable "
            "instead of over the radio. The cable also powers the mouse "
            f"and charges its battery. Dell offers {R} only on the cable "
            "and does not say why. This twin can offer one reading. Dell "
            "gives two battery figures, 32 hours and 120 hours, and if "
            "they are joined by a straight line, the same battery at "
            f"{R} would empty {drain} times as fast as at 1 kHz and last "
            f"about {hours} hours, with {share}% of its energy going on "
            "sending reports. A mouse that needs charging that often is a "
            "reason to keep the setting on the cable. That is this twin's "
            "guess, not something Dell has said."
        )
        hop_2 = (
            f"The report goes down the cable, which also powers the mouse. "
            f"Dell offers {R} on the cable only and gives no reason. On the "
            f"twin's line the battery would drain {drain} times as fast as "
            f"at 1 kHz and last about {hours} hours. That would fit Dell's "
            "choice, and it is a guess."
        )
        hop_4 = (
            f"Wired hop. {R} is cable-only (Dell, no reason given). Line "
            f"through Dell's two run times: {drain}x the 1 kHz drain, about "
            f"{hours} h, {share}% on reports. Inference, not Dell's."
        )
        hop_5 = f"Cable. On the cell: {drain}x drain, about {hours} h (inference)."
    else:
        hop_label = f"Across 2.4 GHz: what {per_s} reports a second cost"
        hop = (
            "The report crosses the 2.4 GHz link to the USB-C dongle. "
            "Every report costs the cell some energy, whether or not "
            "anything moved. Dell states 32 hours at 4 kHz and 120 hours "
            "at 1 kHz; read as a straight line in report rate, those two "
            f"figures put {share}% of the drain at {R} on reports and the "
            f"rest on what runs at any rate. The drain is {drain} times "
            f"the drain at 1 kHz, which is {life}. The line is the twin's "
            "reading of two points, and a real radio may not follow it."
        )
        hop_1 = (
            "The report now crosses to the small USB-C dongle by radio. "
            "Each report takes a little energy from the battery, even when "
            "the mouse has not moved. Dell gives two battery figures: 32 "
            "hours at 4,000 reports a second and 120 hours at 1,000. If "
            "those two are joined by a straight line, the battery's drain "
            "splits into a part that never changes and a part that grows "
            f"with every report. At {R} the reports take {share}% of the "
            f"drain. The battery empties {drain} times as fast as at 1 "
            f"kHz, which is {life}. The straight line is this twin's way "
            "of reading two numbers; a real radio may behave differently "
            "between and beyond them."
        )
        hop_2 = (
            "The report crosses to the dongle by radio, and each report "
            "costs the battery a little. Dell states 32 hours at 4 kHz and "
            "120 hours at 1 kHz. A straight line through those puts "
            f"{share}% of the drain at {R} on reports. The drain is "
            f"{drain} times the drain at 1 kHz: {life}."
        )
        hop_4 = (
            f"2.4 GHz hop to the dongle. Line through Dell's two run "
            f"times: {share}% of the drain at {R} is reports, {drain}x the "
            f"1 kHz drain, {life_5}. Two points; linearity is assumed."
        )
        hop_5 = f"Radio hop. {share}% reports, {drain}x drain, {life_5}."

    # --- at rest ------------------------------------------------------------------
    if wired:
        rest = (
            f"The mouse is on its cable and set to {R}. {listed} It sends a "
            f"report every {gap} ms whether or not anything has changed, "
            "and that clock is what the rest of this trace is about. The "
            "cable powers the mouse, so no run time applies here."
        )
        rest_1 = (
            f"The mouse is plugged in with its cable and set to send "
            f"{per_s} reports a second. {listed_1} A report is a small "
            "message that says how far the mouse has moved and which "
            f"buttons are down. One goes out every {gap} milliseconds, "
            "whether or not anything has changed, and the rest of this "
            "walk-through is about that steady beat. Because the cable is "
            "powering the mouse, battery life does not come into it here."
        )
        rest_2 = (
            f"The mouse is on its cable at {R}. {listed} It sends a report "
            f"every {gap} ms, moved or not. The cable powers it, so there "
            "is no battery life to count."
        )
        rest_4 = (
            f"Wired, {R}: one report per {gap} ms. Cable-powered; no run "
            "time applies."
        )
        rest_5 = f"Wired {R}, {gap} ms interval."
    else:
        rest = (
            f"The mouse is set to {R}. {listed} It sends a report every "
            f"{gap} ms whether or not anything has changed, and that clock "
            f"is what the rest of this trace is about. At this rate it "
            f"runs {life}."
        )
        rest_1 = (
            f"The mouse is set to send {per_s} reports a second. "
            f"{listed_1} A report is a small message that says how far the "
            "mouse has moved and which buttons are down. One goes out "
            f"every {gap} milliseconds, whether or not anything has "
            "changed, and the rest of this walk-through is about that "
            f"steady beat. At this setting the mouse runs {life}."
        )
        rest_2 = (
            f"The mouse is set to {R}. {listed} It sends a report every "
            f"{gap} ms, moved or not. It runs {life}."
        )
        rest_4 = f"Wireless, {R}: one report per {gap} ms. Run time {life_5}."
        rest_5 = f"{R}, {gap} ms interval, {life_5}."

    return [
        (
            f"At rest, reporting {per_s} times a second",
            L(novice=rest_1, plain=rest_2, standard=rest, technical=rest_4, expert=rest_5),
        ),
        (
            "The finger lands, somewhere inside an interval",
            L(
                novice=(
                    "The button goes down. The finger has no way to know "
                    "when the mouse will send its next report, so the press "
                    f"lands at a moment that could be anywhere in the {gap} "
                    "milliseconds between two reports, with no part of that "
                    "gap more likely than another. It might have just "
                    "missed a report, or one might be about to go. That one "
                    "fact decides both waits further on: the longest and "
                    "the usual."
                ),
                plain=(
                    "The button goes down. The press is not timed to the "
                    f"reports, so it can land anywhere in the {gap} ms "
                    "between two of them. It may have just missed one or be "
                    "about to catch one."
                ),
                standard=(
                    "The button goes down. The finger knows nothing about "
                    "the report clock, so the press lands at a moment that "
                    f"is equally likely to be anywhere in the {gap} ms "
                    "between two reports. That one fact sets both waits "
                    "that follow: the press may have just missed a report "
                    "or may be about to catch one."
                ),
                technical=(
                    f"Press at t = 0, uniform over the {gap} ms report "
                    "interval and independent of it."
                ),
                expert=f"Press: uniform in the {gap} ms interval.",
            ),
        ),
        (
            "An optical switch: no contacts to settle",
            L(
                novice=(
                    "Under the button is a switch. In most mice it is two "
                    "pieces of metal that touch, and when metal contacts "
                    "close they bounce for an instant, so the mouse waits a "
                    "moment to be sure the press is real. That wait is "
                    "called debounce. Dell says this mouse uses optical "
                    "switches, where the press cuts a beam of light, under "
                    "what it calls Magnetic-Force Keyplates. Light has "
                    "nothing to bounce. Dell says debounce is faster and "
                    "gives no number, so this twin adds no time here and "
                    "the press's clock stays at zero."
                ),
                plain=(
                    "Dell says the buttons use optical switches under "
                    "Magnetic-Force Keyplates, with faster debounce and no "
                    "figure. A metal contact bounces when it closes and has "
                    "to be waited out; a light beam does not. The twin adds "
                    "no time here."
                ),
                standard=(
                    "Dell describes optical switches under Magnetic-Force "
                    "Keyplates and says button debounce is faster, with no "
                    "figure. A metal contact bounces for a moment when it "
                    "closes and firmware waits that out; a beam of light "
                    "being cut has no bounce to wait for. The twin adds no "
                    "time here, because Dell gives none: the press's clock "
                    "stays at 0."
                ),
                technical=(
                    "Optical switch under Magnetic-Force Keyplates (Dell). "
                    "\"Faster\" debounce, no figure published; the trace "
                    "adds 0 ms."
                ),
                expert="Optical switch. Debounce unpublished; 0 ms added.",
            ),
        ),
        (
            f"{cpr} counts of motion for the same report",
            L(
                novice=(
                    "The report that will carry the click also carries how "
                    "far the mouse has moved since the last report. The "
                    "sensor measures movement in counts. Dell gives two "
                    "ceilings for it: a hand speed of 650 inches a second "
                    "and a resolution of 26,000 counts per inch. Multiply "
                    f"them and the sensor makes {cps} million counts a "
                    f"second, which is {cpr} counts between two reports at "
                    f"{R}. A report has a fixed amount of room for that "
                    "number. Dell does not say how much. If it is 16 bits, "
                    "which is this twin's assumption, the largest number it "
                    f"can hold is {top}. {fits_1}."
                ),
                plain=(
                    "The same report carries the movement since the last "
                    "one. At Dell's top speed and top resolution, 650 "
                    f"inches a second and 26,000 DPI, that is {cpr} counts "
                    f"per report at {R}. A 16-bit report, which is the "
                    f"twin's assumption, holds {top}. {fits_1}."
                ),
                standard=(
                    "The same report carries the motion since the last one. "
                    "At Dell's top tracking speed, 650 inches a second, and "
                    "top resolution, 26,000 DPI, the sensor adds "
                    f"{cps} million counts a second, which is {cpr} counts "
                    f"per report at {R}. If one axis of the report is a "
                    "signed 16-bit number, which is the twin's assumption "
                    f"and not Dell's statement, it holds {top}, {fits}."
                ),
                technical=(
                    f"650 in/s x 26,000 DPI = {cps} M counts/s; {cpr} per "
                    f"report at {R}. Signed 16-bit field assumed: {top}; "
                    f"{fits_5}."
                ),
                expert=f"{cpr} counts/report vs {top} (16-bit assumed): {fits_5}.",
            ),
        ),
        (
            f"The wait for the next report: {avg} ms on average, {gap} ms at worst",
            L(
                novice=(
                    "The press now has to wait for the next report to go "
                    "out. If it just missed one, it waits the whole gap, "
                    f"{gap} milliseconds. If one was about to go, it waits "
                    "almost nothing. Every wait in between is just as "
                    f"likely, so the usual wait is half the gap: {avg} "
                    f"milliseconds. {quote_1} {versus_1}"
                ),
                plain=(
                    "The press waits for the next report. The longest wait "
                    f"is the whole gap, {gap} ms, and the usual wait is "
                    f"half of it, {avg} ms. {quote} {versus}"
                ),
                standard=(
                    "The press now waits for the next report. If it just "
                    f"missed one it waits the whole interval, {gap} ms; if "
                    "one was about to go it waits almost nothing; on "
                    f"average it waits half, {avg} ms. {quote} {versus}"
                ),
                technical=(
                    f"Wait for the next report: mean {avg} ms (interval / "
                    f"2), worst {gap} ms. {quote_5} {versus_5}"
                ),
                expert=f"Mean {avg} ms, worst {gap} ms. {quote_5} {versus_5}",
            ),
        ),
        (
            hop_label,
            L(novice=hop_1, plain=hop_2, standard=hop, technical=hop_4, expert=hop_5),
        ),
        (
            end_label,
            L(novice=end_1, plain=end_2, standard=end, technical=end_4, expert=end_5),
        ),
    ]


def simulate(
    rate_hz: int = DEFAULT_RATE_HZ,
    dpi: int = DEFAULT_DPI,
    speed_ips: float = DEFAULT_SPEED_IPS,
) -> list[ClickState]:
    """One press's journey at one report rate, as pure data."""
    if rate_hz not in mouse.RATES_HZ:
        raise ValueError(f"report rate {rate_hz!r} is not one of {mouse.RATES_HZ}")
    if not (0 < dpi <= mouse.MAX_DPI):
        raise ValueError(f"resolution must be 1 to {mouse.MAX_DPI} DPI, got {dpi!r}")
    if not (0 < speed_ips <= mouse.MAX_SPEED_IPS):
        raise ValueError(f"hand speed must be up to {mouse.MAX_SPEED_IPS} in/s, got {speed_ips!r}")
    rows = _run(rate_hz, dpi, float(speed_ips))
    prose = _prose(rows[0])
    if len(prose) != len(rows):
        raise ValueError("every step needs its prose")
    states: list[ClickState] = []
    for row, (label, description) in zip(rows, prose):
        active, flow = _active(row["phase"], row["link"])
        states.append(
            ClickState(
                label=label,
                description=description,
                active_regions=active,
                flow_regions=flow,
                **row,
            )
        )
    return states


def simulate_scenario(scenario: str) -> list[ClickState]:
    """The trace at one of the other rates. KeyError for an unknown id."""
    return simulate(rate_hz=SCENARIO_RATES[scenario])


ESTIMATE_NOTE = L(
    novice=(
        "Dell states the run time at two settings, 32 hours at 4 kHz and "
        "120 hours at 1 kHz. Every other run time on this page comes from "
        "drawing a straight line through those two, which is this twin's "
        "estimate and not a figure from Dell. Dell does not say whether its "
        "two figures were measured with the status light on or how much "
        "the mouse was moving."
    ),
    standard=(
        "Dell states 32 hours at 4 kHz and 120 hours at 1 kHz. Every other "
        "run time is an estimate from Dell's two figures, read as a "
        "straight line in report rate. The page read for this twin does "
        "not state the test conditions."
    ),
    expert="Run times off 1 and 4 kHz: estimates from Dell's two figures. Conditions unstated.",
)

WIDTH_NOTE = L(
    novice=(
        "The limit of 32,767 counts in one report assumes the report keeps "
        "16 bits for each direction of movement. Dell does not publish the "
        "report's layout, so read every \"does not fit\" on this page as "
        "\"would not fit if the report is 16 bits\"."
    ),
    standard=(
        "The 32,767 limit holds if the report is 16 bits a side. Dell "
        "publishes no report format; the width is the twin's assumption."
    ),
    expert="Clip limit assumes a signed 16-bit axis; format unpublished.",
)
