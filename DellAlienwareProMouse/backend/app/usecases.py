"""Use-case sheets for the Alienware Pro Wireless Gaming Mouse twin: backend
data. Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). The three players are representative,
not reported deployments, and every outcome is either Dell's stated figure
or a number from the twin's arithmetic, labelled as such."""

from __future__ import annotations

from . import mouse
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_H8 = f"{mouse.runtime_h(8000):.0f}"
_PCT = f"{100 * mouse.share_of_reflex(4000):.1f}"

USE_CASES: list[UseCase] = [
    UseCase(
        id="competitive-evening",
        title="Competitive play, charged every few days",
        summary=(
            "Someone who plays a shooter most evenings, wants the shortest "
            "wait the radio offers, and does not mind plugging the mouse in "
            "twice a week."
        ),
        narrative=[
            L(
                novice=(
                    "This player sets the mouse to 4,000 reports a second. "
                    "A click now waits an eighth of a millisecond on "
                    "average for the next report, where at 1,000 it would "
                    "wait half a millisecond. The saving is three eighths "
                    "of a millisecond. Dell's page describes the setting as "
                    "0.25 milliseconds, which is the longest wait, not the "
                    "usual one."
                ),
                standard=(
                    "At 4 kHz the average wait for the next report is "
                    "0.125 ms against 0.5 ms at 1 kHz: 0.375 ms saved. "
                    "Dell's 0.25 ms is the interval, the worst case."
                ),
                expert="4 kHz: 0.125 ms mean wait, 0.375 ms under 1 kHz.",
            ),
            L(
                novice=(
                    "The price is battery life. Dell says 32 hours at this "
                    "setting against 120 at the slower one. At three hours "
                    "an evening that is about ten evenings between charges "
                    "in place of forty. If the battery runs low mid-match, "
                    "Dell says five minutes on the cable buys six hours at "
                    "1 kHz; on this twin's arithmetic that is about an "
                    "hour and a half at 4 kHz."
                ),
                standard=(
                    "Dell's 32 hours against 120: about ten three-hour "
                    "evenings per charge against forty. Dell's five-minute "
                    "charge buys six hours at 1 kHz, which is 1.6 hours at "
                    "4 kHz on the 3.75 ratio."
                ),
                expert="32 h vs 120 h (Dell). 5 min buys 6 h at 1 kHz, 1.6 h at 4 kHz.",
            ),
            (
                "For scale: the NvidiaReflex twin's example machine removes "
                f"16.5 ms from the same click, so the rate change is about {_PCT}% "
                "of that. The mouse setting is the last fraction of a "
                "millisecond, taken after the larger delays are dealt with."
            ),
        ],
        config=[
            UseCaseItem(category_id="report-rate", option_id="rate-4khz", qty=1,
                        rationale="The shortest wait Dell offers without the cable."),
            UseCaseItem(category_id="battery", option_id="two-run-times", qty=1,
                        rationale="32 hours is Dell's figure at this setting."),
            UseCaseItem(category_id="battery", option_id="fast-charge", qty=1,
                        rationale="A five-minute top-up covers the rest of an evening."),
            UseCaseItem(category_id="link", option_id="dongle", qty=1,
                        rationale="The radio path; the dongle stores in the mouse."),
        ],
        outcomes=[
            Stat(label="Average wait for the next report", value="0.125 ms (the twin's arithmetic)"),
            Stat(label="Longest wait", value="0.25 ms (the figure Dell quotes)"),
            Stat(label="Run time", value="Up to 32 hours (Dell)"),
            Stat(label="Saved against 1 kHz", value="0.375 ms for 88 hours"),
        ],
    ),
    UseCase(
        id="week-away",
        title="A week away from a charger",
        summary=(
            "Someone travelling with a laptop who wants the mouse to last "
            "the trip and would rather not think about it."
        ),
        narrative=[
            L(
                novice=(
                    "This player leaves the mouse at 1,000 reports a "
                    "second. Dell says the battery lasts up to 120 hours "
                    "at that setting, which is five full days of "
                    "continuous use. A click waits half a millisecond on "
                    "average for the next report, three eighths of a "
                    "millisecond more than at the fastest wireless setting."
                ),
                standard=(
                    "At 1 kHz Dell states up to 120 hours. The average "
                    "wait for the next report is 0.5 ms, 0.375 ms more "
                    "than at 4 kHz."
                ),
                expert="1 kHz: 120 h (Dell), 0.5 ms mean wait.",
            ),
            L(
                novice=(
                    "The two battery figures say why this setting lasts so "
                    "much longer. Nearly all of the mouse's energy goes on "
                    "sending reports, so sending a quarter as many makes "
                    "the battery last almost four times as long. Dell does "
                    "not say whether its figures assume the status light "
                    "is off or how much the mouse is moving, so treat 120 "
                    "hours as the best case."
                ),
                standard=(
                    "On the line through Dell's two figures, reports are "
                    "91.7% of the drain at 1 kHz, so a quarter of the "
                    "reports is nearly a quarter of the drain. The page "
                    "read does not give the test conditions."
                ),
                expert="91.7% of the 1 kHz drain is reports (linear model). Conditions unstated.",
            ),
        ],
        config=[
            UseCaseItem(category_id="report-rate", option_id="rate-1khz", qty=1,
                        rationale="The setting Dell gives its longest run time for."),
            UseCaseItem(category_id="battery", option_id="two-run-times", qty=1,
                        rationale="120 hours is Dell's figure at this setting."),
            UseCaseItem(category_id="link", option_id="dongle", qty=1,
                        rationale="The dongle travels in the mouse's recess."),
        ],
        outcomes=[
            Stat(label="Average wait for the next report", value="0.5 ms (the twin's arithmetic)"),
            Stat(label="Run time", value="Up to 120 hours (Dell)"),
            Stat(label="Given up against 4 kHz", value="0.375 ms of average wait"),
        ],
    ),
    UseCase(
        id="desk-cable",
        title="A fixed desk, on the cable",
        summary=(
            "Someone at a desktop who never unplugs the mouse and wants the "
            "highest rate it has."
        ),
        narrative=[
            L(
                novice=(
                    "With the cable in, the mouse can send 8,000 reports a "
                    "second. A click waits one sixteenth of a millisecond "
                    "on average, half of the 0.125 milliseconds Dell "
                    "quotes. The cable powers the mouse, so battery life "
                    "does not come into it."
                ),
                standard=(
                    "On the cable at 8 kHz the average wait is 0.0625 ms, "
                    "half of Dell's 0.125 ms interval, and the cable "
                    "powers the mouse."
                ),
                expert="8 kHz wired: 0.0625 ms mean wait; cable-powered.",
            ),
            L(
                novice=(
                    "Dell does not offer this setting over the radio and "
                    "does not say why. This twin's straight-line estimate "
                    f"is that the battery would last about {_H8} hours at "
                    "this rate, so the mouse would need charging after two "
                    "long sessions. That may be the reason. It is a guess."
                ),
                standard=(
                    "Dell gives no reason for wired only. The line through "
                    f"its two run times gives about {_H8} hours at 8 kHz "
                    "on the cell, which fits; that is an inference."
                ),
                expert=f"About {_H8} h on the cell at 8 kHz (inference from the line).",
            ),
            (
                "Against 4 kHz wireless the cable saves a further 0.0625 ms "
                "on average. Whether a game and a computer can use 8,000 "
                "reports a second is outside this twin."
            ),
        ],
        config=[
            UseCaseItem(category_id="report-rate", option_id="rate-8khz-wired", qty=1,
                        rationale="The highest rate, offered on the cable only."),
            UseCaseItem(category_id="link", option_id="cable", qty=1,
                        rationale="Powers the mouse and carries 8 kHz."),
        ],
        outcomes=[
            Stat(label="Average wait for the next report", value="0.0625 ms (the twin's arithmetic)"),
            Stat(label="Longest wait", value="0.125 ms (the figure Dell quotes)"),
            Stat(label="Run time", value="Not applicable on the cable"),
            Stat(label="On the cell, if it were offered", value=f"About {_H8} hours (estimate)"),
        ],
    ),
]
