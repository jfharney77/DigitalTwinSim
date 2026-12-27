"""The other report rates, each a trace of its own (``?scenario=<id>``).

The default trace is 4 kHz wireless, Dell's headline setting. A scenario
plays the same press at another rate; nothing about the default changes.
1 kHz and 8 kHz wired are on Dell's page. 125, 500 and 2,000 Hz are not:
they are the twin's, there to show the line between and beyond Dell's two
run times and the rate at which a 16-bit report stops holding a fast flick.
"""

from __future__ import annotations

from . import mouse
from .engine import SCENARIO_RATES, link_of, rate_name
from .leveling import L
from .models import ScenarioInfo

SCENARIOS = SCENARIO_RATES


def _hours(rate_hz: int) -> str:
    return f"{mouse.runtime_h(rate_hz):,.0f}"


_TEXT: dict[str, tuple[str, str]] = {
    "rate-125hz": (
        "125 Hz: the line's far end, and a report too small for a fast flick",
        L(
            novice=(
                "The same press with the mouse sending only 125 reports a "
                "second, a common setting for office mice. Dell's page does "
                "not list this rate for this mouse; it is here to show where "
                "the numbers go. A typical press waits 4 milliseconds, the "
                f"twin's estimate of battery life is about {_hours(125)} "
                "hours, and the fastest flick at the highest resolution no "
                "longer fits in one report."
            ),
            standard=(
                "The same press at 125 Hz, which is not on Dell's page. The "
                f"average wait is 4 ms, the line gives about {_hours(125)} "
                "hours, and at Dell's top speed and resolution a 16-bit "
                "report clips."
            ),
            expert=f"125 Hz (not Dell's): 4 ms mean wait, about {_hours(125)} h, clips at maxima.",
        ),
    ),
    "rate-500hz": (
        "500 Hz: just under the rate a 16-bit report needs",
        L(
            novice=(
                "The same press at 500 reports a second. Dell's page does "
                "not list this rate for this mouse. It is here because it "
                "sits just below about 516 reports a second, the slowest "
                "rate at which one report can still hold the fastest flick "
                "at the highest resolution, if the report is the size this "
                "twin assumes. A typical press waits 1 millisecond and the "
                f"twin's estimate of battery life is about {_hours(500)} "
                "hours."
            ),
            standard=(
                "The same press at 500 Hz, which is not on Dell's page. The "
                f"average wait is 1 ms, the line gives about {_hours(500)} "
                "hours, and the rate is just under the 516 Hz a 16-bit "
                "report needs at Dell's top speed and resolution."
            ),
            expert=f"500 Hz (not Dell's): 1 ms mean wait, about {_hours(500)} h, below the 516 Hz floor.",
        ),
    ),
    "rate-1khz": (
        "1 kHz: Dell's 120 hours, and the rate the others are measured against",
        L(
            novice=(
                "The same press at 1,000 reports a second, one of the two "
                "settings Dell gives a battery figure for: 120 hours. A "
                "typical press waits half a millisecond. Every other "
                "setting on this page is compared with this one."
            ),
            standard=(
                "The same press at 1 kHz: Dell's 120 hours and an average "
                "wait of 0.5 ms. Every other rate here is measured against "
                "it."
            ),
            expert="1 kHz: 0.5 ms mean wait, 120 h (Dell). Baseline.",
        ),
    ),
    "rate-2khz": (
        "2 kHz: halfway between Dell's two figures",
        L(
            novice=(
                "The same press at 2,000 reports a second. Dell's page does "
                "not list this rate for this mouse; it sits between the two "
                "settings Dell gives battery figures for. A typical press "
                "waits a quarter of a millisecond and the twin's estimate "
                f"of battery life is about {_hours(2000)} hours."
            ),
            standard=(
                "The same press at 2 kHz, which is not on Dell's page. The "
                f"average wait is 0.25 ms and the line gives about "
                f"{_hours(2000)} hours."
            ),
            expert=f"2 kHz (not Dell's): 0.25 ms mean wait, about {_hours(2000)} h.",
        ),
    ),
    "wired-8khz": (
        "8 kHz on the cable: the rate Dell does not offer on the cell",
        L(
            novice=(
                "The same press at 8,000 reports a second, which Dell "
                "offers only with the cable plugged in. A typical press "
                "waits one sixteenth of a millisecond. Dell does not say "
                "why this setting is cable only. On this twin's estimate "
                f"the battery would last about {_hours(8000)} hours at "
                "this rate, which would fit, and that is a guess."
            ),
            standard=(
                "The same press at 8 kHz, which Dell offers wired only and "
                "gives no reason for. The average wait is 0.0625 ms. On "
                f"the line the cell would last about {_hours(8000)} hours; "
                "that it fits Dell's choice is an inference."
            ),
            expert=f"8 kHz wired: 0.0625 ms mean wait; about {_hours(8000)} h on the cell (inference).",
        ),
    ),
}


def scenario_infos() -> list[ScenarioInfo]:
    return [
        ScenarioInfo(
            id=sid,
            title=_TEXT[sid][0],
            summary=_TEXT[sid][1],
            rate_hz=rate,
            link=link_of(rate),
            on_dells_page=mouse.on_dells_page(rate),
        )
        for sid, rate in SCENARIOS.items()
    ]


#: (title, intro) for a scenario's page.
INTROS = {sid: (f"{rate_name(rate)}: {_TEXT[sid][0].split(': ', 1)[1]}", _TEXT[sid][1])
          for sid, rate in SCENARIOS.items()}
