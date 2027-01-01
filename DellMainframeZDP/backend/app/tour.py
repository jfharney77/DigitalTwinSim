"""zDP's tour: a fault that is found at once, a shorter gap, and a fault that isn't found at once."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "half-the-gap-half-the-past"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along a strip of 1,024 pictures, to see what they are for and when the oldest one is thrown away.",
            standard="Seven stops with zDP, from the first picture to a fault that is older than all of them.", expert="zDP: interval, count, reach."),
    beats=[
        beat("one-group", "Disks that belong together", "Disks that belong together", ["disks", "strip"], dict(
            novice="At the top left are the disks of a bank's big computer. zDP takes a picture of all of them at the same moment, again and again. The pictures go into the long strip beside them.",
            standard="The disks of a bank's mainframe, and beside them the strip for the pictures that zDP takes of them.", expert="VDG on the left, its snapsets on the right."), ms=20_000),
        beat("strip-and-calendar", "A strip and a calendar", "A strip for the pictures", ["strip", "calendar"], dict(
            novice="The strip has room for 1,024 pictures. The calendar below is only drawn here to help: every row is a day, every square an hour, and now is at the bottom right.",
            standard="The strip holds 1,024 pictures at most. The calendar shows the last eight days by the hour, with now at the bottom right.", expert="1,024 slots; reach shown as 8 × 24 h."),
             whole=True, ms=20_000),
        beat("a-full-week", "A week of pictures", "The strip is full", ["strip", "calendar", "gap"], dict(
            novice="With a picture every ten minutes the strip is full after a week. Each new picture now pushes out the oldest one. In the calendar seven days are lit.",
            standard="At ten minutes the strip is full after 7 days and 2 hours. From then on the oldest picture goes with each new one.", expert="10 min × 1,024: 170.7 h."), whole=True),
        beat("found-at-once", "Back to half past nine", "Wrong amounts at 9:40", ["fault", "old-picture", "strip"], dict(
            novice="A faulty program writes wrong amounts from 9:40. The picture of 9:30 puts it right, and ten minutes of payments are booked again. The bank would like to lose less, and asks "
                   "for a picture every five minutes.",
            standard="The wrong amounts began at 9:40, and the picture of 9:30 puts them right. Ten minutes of work are done again. The bank wants that to be five.",
            expert="09:40 corruption, 09:30 snapset linked. RPO 10 min; the bank asks for 5."), whole=True, ms=28_000,
             question=question(L, dict(novice="The strip is full, and the dial goes from ten minutes to five. How far back do the pictures go in a week's time?",
                                       standard="The strip is full, and the gap goes from 10 to 5 minutes. What happens to the time it reaches back?", expert="At 1,024: 10 to 5 min. Reach?"),
                               [(dict(novice="Twice as far, because there are twice as many pictures", standard="It doubles", expert="Doubles"), False),
                                (dict(novice="As far as before, because the strip is as long as before", standard="It stays the same", expert="Unchanged"), False),
                                (dict(novice="Half as far, because the strip fills up in half the time", standard="It is halved", expert="Halved"), True)],
                               dict(novice="There are twice as many pictures an hour, and still only 1,024 fields. So they are used up in half the time.",
                                    standard="1,024 pictures five minutes apart cover 85 hours. Ten minutes apart they covered 171.", expert="5 × 1,024 / 60 = 85.3 h."))),
        beat(SIGNATURE_STEP_ID, "Half the gap, half the past", "Every five minutes", ["gap", "strip", "calendar"], dict(
            novice="The dial says five. The strip looks as it did before: every field is taken. Now look at the calendar below it. The upper half has gone dark. The pictures sit closer together, "
                   "and there are no more of them than before, so they cover three and a half days and not seven. The bank loses half as much work, and has half as long to notice a fault.",
            standard="The strip is as full as before, and nothing on it shows a loss. The calendar does: it reaches back 3 days and 13 hours and no longer 7 days. The most work a fault can cost "
                     "has halved, and so has the time to notice it.",
            expert="Same 1,024 snapsets, 85.3 h instead of 170.7. RPO and detection window halve together."), whole=True, ms=36_000),
        beat("found-too-late", "A fault from last Friday", "A fault that began on Friday", ["fault", "calendar", "old-picture"], dict(
            novice="Here is what that can cost. A fault began on Friday, the orange square, and somebody finds it on Wednesday. It lies in the dark part. All the pictures were taken after it, and "
                   "none of them helps.",
            standard="A fault from Friday is found on Wednesday, five days later. The orange hour lies in the dark part, so no picture is from before it. At ten minutes there would have been one.",
            expert="120 h detection against 85.3 h reach: no clean snapset."), whole=True),
        beat("which-gap", "Which gap is right", "A fault that began on Friday", ["gap", "locks", "calendar"], dict(
            novice="So the right gap depends on how soon the bank notices a fault. Whoever checks every night can take five minutes. Whoever checks once a week can't. Under the map on the first "
                   "page you can turn the dial yourself.",
            standard="The right gap depends on how soon faults are noticed. While fewer than 1,024 pictures are kept, more fields can pay for a shorter gap. Try it under the map on the first page.",
            expert="Set interval from detection time. Below the cap, raise the count first."), whole=True),
    ],
)
