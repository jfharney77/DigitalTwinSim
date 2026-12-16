"""A mix of work: Dell's three battery times per laptop, combined by the share
of time spent on each. The pack is spent in watts, so the hours for a mix are
70 divided by the mixed watts, never the average of the hours. Pure."""

from __future__ import annotations

from .leveling import L
from .models import MixMachine, MixResponse, MixRow, MixScreen
from .power import (
    CLAIM_NITS, MIX_WORKLOADS, claim_for, mix_hours, workload_hours,
)
from .profiles import BATTERY_WH, PROCESSOR_NAMES, PROFILES

#: id, label, panel (None = Dell's figures only), nits.
SCREENS: tuple[tuple[str, str, str | None, int], ...] = (
    ("dell", "Dell's figures only", None, CLAIM_NITS),
    ("lcd-150", "My screen: LCD, 150 nits", "lcd", 150),
    ("lcd-300", "My screen: LCD, 300 nits", "lcd", 300),
    ("oled-150", "My screen: OLED, 150 nits", "oled", 150),
    ("oled-300", "My screen: OLED, 300 nits", "oled", 300),
)

EQUAL_THIRDS = {w: 1 / 3 for w in MIX_WORKLOADS}
DEFAULT_NEED_HOURS = 24


def _screen(machine: str, screen: tuple[str, str, str | None, int]) -> MixScreen:
    sid, label, panel, nits = screen
    hours = workload_hours(machine, nits, panel)
    rows = []
    for w in MIX_WORKLOADS:
        c = claim_for(machine, w)
        processor = PROCESSOR_NAMES[c["processor"]]
        rows.append(MixRow(
            workload=w,
            hours=hours[w],
            watts=BATTERY_WH / hours[w],
            basis="dell-claim" if panel is None else "estimate",
            processor=processor,
            tested_on=(f"{processor}, {c['memory']}, {c['storage']} SSD, "
                       f"{c['test']}"),
        ))
    total = mix_hours(machine, EQUAL_THIRDS, nits, panel)
    return MixScreen(
        id=sid, label=label, panel=panel, nits=nits, rows=rows,
        equal_thirds_watts=BATTERY_WH / total,
        equal_thirds_hours=total,
        mean_of_hours=sum(hours.values()) / len(hours),
    )


def mix() -> MixResponse:
    return MixResponse(
        battery_wh=BATTERY_WH,
        lead=L(
            standard=(
                "Dell ran these tests on different processors and memory, so "
                "a mix of them describes no single laptop that shipped."
            ),
            novice=(
                "Take the answer as a guide, not a promise: Dell did not run "
                "all three tests on the same laptop. The processor, memory or "
                "storage differ from test to test, so no one machine you can "
                "buy is being described."
            ),
            expert="Claims span different CPU/RAM/SSD configs; the mix is no shipped SKU.",
        ),
        mean_note=L(
            standard=(
                "Shares are shares of time. The pack is spent in watts, so a "
                "heavy hour uses more of it than a light one and the answer "
                "is always below the average of the hours, unless the whole "
                "time goes to one workload."
            ),
            novice=(
                "You might expect to average the three battery times. That "
                "gives too high a number. The battery holds a fixed amount of "
                "energy, and an hour of demanding work uses more of it than "
                "an hour of playing a film, so the demanding hours count for "
                "more. The two bars show this: share of your time above, "
                "share of the battery below."
            ),
            expert="Time-weighted watts: weighted harmonic mean of hours, ≤ arithmetic.",
        ),
        need_note=L(
            standard=(
                "The streaming and local video time keeps the proportion set "
                "above. Where productivity is the lighter load, more of it "
                "helps, and the limit is the least you need."
            ),
            novice=(
                "Say how long you must last without a charger. The twin works "
                "out how much of that time can go on productivity work, "
                "keeping your balance of streaming and saved films. On one of "
                "these laptops productivity uses less power than streaming, "
                "so there the answer can be a minimum instead of a maximum."
            ),
            expert="Linear in the share; streaming:video fixed. Interval may be bounded below.",
        ),
        dell_note=L(
            standard=(
                "Dell's claim hours and nothing else, all tested at 150 nits "
                "on an FHD panel. No estimate is used."
            ),
            novice=(
                "This uses only the battery times Dell published, measured "
                "with the screen at a modest 150 nits. The twin adds no "
                "guesses of its own."
            ),
            expert="Claims only; FHD, 150 nit; no estimated term.",
        ),
        screen_note=L(
            standard=(
                "Estimate: each claim minus the twin's guess for an LCD at "
                "150 nits, plus its guess for the screen chosen. Dell "
                "publishes no panel power. An LCD at 150 nits gives Dell's "
                "figures back by construction."
            ),
            novice=(
                "These numbers are the twin's guess. Dell does not say how "
                "much power any of its screens uses, so the twin takes away "
                "a guessed figure for the tested screen and adds one for "
                "yours. Choosing an ordinary (LCD) screen at 150 nits "
                "returns Dell's own numbers, which proves nothing about the "
                "guess."
            ),
            expert="Remainder + estimated panel; LCD/150 is identity by construction.",
        ),
        test_note=L(
            standard=(
                "MobileMark 30 is already a mix of tasks; \"productivity\" is "
                "Dell's word for it. The footnotes do not say whether a test "
                "ran from full to shutdown or kept a reserve; a reserve would "
                "lower every figure."
            ),
            novice=(
                "\"Productivity\" is Dell's name for a standard test called "
                "MobileMark 30, which itself runs a mixture of office-style "
                "tasks. Dell also does not say whether the battery was run "
                "completely flat. If you keep some charge in reserve, you "
                "will get fewer hours than shown."
            ),
            expert="MobileMark 30 is itself composite; depth of discharge unstated.",
        ),
        default_need_hours=DEFAULT_NEED_HOURS,
        machines=[
            MixMachine(machine=m, name=p["name"],
                       screens=[_screen(m, s) for s in SCREENS])
            for m, p in PROFILES.items()
        ],
    )


#: Built at import, like the tour, so the prose is registered before any request.
MIX_RESPONSE = mix()
