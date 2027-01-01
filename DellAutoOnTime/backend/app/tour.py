"""The tour: a clock that wakes a computer, and a Monday on which nobody comes."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "it-only-knows-how-to-wake"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through the week of a classroom computer, to see what an alarm clock inside it can do and what it can't.", standard="Eight stops in a computer's week, with a clock that only knows how to wake.",
            expert="Auto On Time against idle hours."),
    beats=[
        beat("a-week-in-cells", "A week in 168 cells", "One week, hour by hour", ["week"], dict(
            novice="Each row is a day, and each cell is an hour. Yellow is when there are lessons. It is surprising how small the yellow part is.",
            standard="One row for each day, one cell for each hour. The lessons, in yellow, fill 40 of the 168.", expert="168 h, 40 in use."), ms=16_000),
        beat("never-off", "Left on, so that nobody waits", "It is never turned off", ["week", "idle"], dict(
            novice="Many rooms look like this. The computers stay on, so that nobody has to wait. All the orange is a computer that runs in an empty room.",
            standard="Left on, the computer runs for nobody in every orange hour, 128 of them each week.", expert="24/7: 128 h idle."), whole=True, ms=18_000),
        beat("by-hand", "Off at night, and a slow morning", "Somebody turns it on by hand", ["hand", "button", "waiting"], dict(
            novice="Turned off at night, it costs nothing. But every morning a whole class waits for six minutes, and that is half an hour a week.",
            standard="Turned off after the lessons and on by hand, nothing is wasted except half an hour of lessons a week.", expert="Manual: 30 min of cold starts."), whole=True, ms=18_000),
        beat("the-clock", "The clock presses at seven", "The clock presses at seven", ["clock", "button", "hand", "week"], dict(
            novice="Now the small clock presses the button at seven, and by eight all is ready. One orange cell before each day of lessons is the whole price. In the evening the last child turns the computer off, over there on the right.",
            standard="The clock turns the computer on at 7. One orange hour before each school day, and nobody waits. The last person in the room turns it off.", expert="Weekdays 07:00: 5 h idle, 0 min waiting."), whole=True, ms=26_000,
             question=question(L, dict(novice="Next Monday is a holiday, and the school is closed. When does the computer turn off again?", standard="The clock is set to 7 on weekdays, and Monday is a holiday. When does the computer turn off again?",
                                       expert="Weekday schedule, holiday Monday. When does it power off?"),
                               [(dict(novice="At four, when the lessons would be over", standard="At 16, as on other days", expert="16:00"), False),
                                (dict(novice="Not by itself. It runs until somebody comes", standard="Not by itself", expert="Not until a user shuts it down"), True),
                                (dict(novice="It doesn't start at all on a holiday", standard="It doesn't start on a holiday", expert="Never starts"), False)],
                               dict(novice="The clock doesn't know about holidays, and it can only turn on. The one who turns off is a child, and no child came.",
                                    standard="The clock knows the day of the week and no holidays, and it has no time for turning off.", expert="No holiday list, no off event."))),
        beat(SIGNATURE_STEP_ID, "It only knows how to wake", "A holiday on Monday", ["clock", "calendar", "hand", "week"], dict(
            novice="Look at the top two rows. The computer started at seven on Monday, as it was told. Nobody sat down, and nobody turned it off. So it ran all day, and all night, until the lessons on Tuesday. The calendar on the left knew it, "
                   "but no line leads from there to the clock. It is like a rooster that crows on Sunday too. It can wake you, and it can't send you back to bed.",
            standard="The top two rows show it: started on Monday at 7, and on until Tuesday at 8, 25 hours for nobody. The calendar knows about the holiday and isn't connected. And the clock has no second time for turning off. That part of the "
                     "plan was the child with the last lesson.",
            expert="25 h run-on over a holiday Monday. No calendar input, no off event, no user."), whole=True, ms=36_000),
        beat("weekend", "And when the clock is wrong", "A faulty BIOS starts it on Saturday too", ["week", "clock"], dict(
            novice="On some computers a mistake made the clock ring every day. Then the whole weekend is orange, and nobody is there to see it. Dell has corrected it, but one has to install the correction.",
            standard="On some desktops a faulty BIOS started them every day, and the weekend was lost too. Dell corrected it with a new version.", expert="Select Days defect, fixed in BIOS 1.9.0."), whole=True, ms=20_000),
        beat("a-second-rule", "Somebody has to turn it off", "Something else has to turn it off", ["rule", "button", "week"], dict(
            novice="So the school adds a rule in Windows, which shuts down a computer that nobody touches for an hour. Now the holiday costs one hour. Try a free Friday under the map on the first page, with the rule and without it.",
            standard="A rule in Windows shuts an idle computer down after an hour, and the holiday costs one hour and not 25. Try a free Friday under the map on the first page, with the rule and without it.",
            expert="Idle shutdown closes the gap. Try Friday in the planner."), whole=True, ms=24_000),
    ],
)
