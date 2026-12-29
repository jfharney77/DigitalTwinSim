"""Live Optics' tour: a careful-looking sum, a better one, and the day that wasn't watched."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-same-minute-everywhere"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through one question: how large does a storage box have to be if many servers share it?",
            standard="Seven stops on the way to one number: how many operations a second a shared array has to do.", expert="Array sizing: summed peaks against the aligned aggregate."),
    beats=[
        beat("one-box-for-all", "One storage box for all of them", "Six groups that share one storage box", ["groups", "quick", "plan"], dict(
            novice="On the left are a company's machines, in six groups. They all keep their data in one storage box, and it has to be replaced. On the right are two boxes that might be bought. "
                   "The question is how large.",
            standard="344 virtual machines in six groups on the left, and on the right the array to be bought, sized in two ways.", expert="344 VMs, one array to size."), ms=20_000),
        beat("own-hours", "Each group has its own hour", "Each group is busy at its own hour", ["groups", "strips"], dict(
            novice="Every row shows a group's day, starting at midnight. The yellow square is its worst hour. For the mail it is nine in the morning. For the backup it is the middle of the night.",
            standard="Each row is a group's day in 24 squares, with its worst hour in yellow.", expert="Peak hour per group."), whole=True),
        beat("the-quick-way", "The quick way to a number", "The quick way", ["strips", "quick"], dict(
            novice="The quick way takes the number in every yellow square and adds them up. That makes four thousand four hundred and fifty-four operations a second, and the upper box on the right is as large "
                   "as that.",
            standard="Adding the six worst hours gives 4,454 operations a second.", expert="Σ peaks: 4,454 IOPS."), whole=True, ms=20_000),
        beat("a-short-look", "A program that watches", "Four hours on a Tuesday", ["collector", "sum", "days"], dict(
            novice="Now a small program watches all the servers together. It has run for four hours, on one morning. Everything that is dark on the chart is time that nobody has seen, and the calendar shows how little "
                   "of the month that is.",
            standard="The collector looks at every server every two minutes. So far it has seen four hours of one morning.", expert="4 h window, 2-minute samples."), whole=True, ms=26_000,
             question=question(L, dict(novice="Three servers have worst moments of 100, 200 and 300. How much must a box for all three be able to do?",
                                       standard="Three servers peak at 100, 200 and 300 operations a second. What do they need together?", expert="Peaks of 100, 200 and 300: aggregate requirement?"),
                               [(dict(novice="600, because each of them has to be served in its worst moment", standard="600, the sum", expert="600"), False),
                                (dict(novice="300, because the box only has to manage the largest one", standard="300, the largest", expert="300"), False),
                                (dict(novice="Nobody can say, because we don't know when those moments were", standard="These numbers don't say", expert="Underdetermined without timestamps"), True)],
                               dict(novice="If the three moments come together it is 600. If they never meet it can be little more than 300. The numbers alone don't tell you. Somebody has to watch the clock.",
                                    standard="It lies anywhere from 300 to 600, depending on when the three moments fall.", expert="Bounded by max and sum; needs time alignment."))),
        beat(SIGNATURE_STEP_ID, "The same minute, everywhere", "A whole day, the same moment on all of them", ["strips", "sum", "plan"], dict(
            novice="After a whole day the program adds straight down each column: this moment on the mail, on the shop, on the backup and on all the rest. The highest column stands at two in the morning, "
                   "and it is far lower than the quick sum, because the other groups are asleep. The program also leaves out the busiest seventy-two minutes, in orange. What stays is one thousand two hundred and nineteen, "
                   "about a quarter of the quick answer.",
            standard="Now each column is added at the same moment. The highest is 1,640, and with the busiest 72 minutes left out it is 1,219. The quick way said 4,454. Most of the difference "
                     "is made of worst hours that never meet.",
            expert="Aligned max 1,640, p95 1,219, against Σ peaks 4,454."), whole=True, ms=38_000),
        beat("the-day-nobody-watched", "The day nobody watched", "The last day of the month", ["sum", "plan", "days"], dict(
            novice="The box was bought for that number. Then comes the last day of the month, orange in the calendar, and all afternoon the servers want more than it can give. The sum was right. "
                   "The day it was taken from was the wrong one.",
            standard="On day 30 the groups are busy together and want 2,000. The array was bought for 1,219. The adding was right and the time was too short.",
            expert="Month end: 2,000 on a 1,219 array. Window error."), whole=True, ms=26_000),
        beat("which-week", "Which week did you watch?", "Seven days with the month's end in them", ["sum", "plan", "collector", "days"], dict(
            novice="The second run covers the last seven days of the month and counts every minute. It says two thousand. When somebody shows you such a number, ask which week it comes from. Under the map on the first page "
                   "you can choose the week yourself.",
            standard="Seven days with the month's end give 2,000. Seven days is the limit, so the week has to be chosen on purpose. Try other runs under the map on the first page.",
            expert="7-day run over month end: 2,000 IOPS. Ask for the window with every figure."), ms=26_000),
    ],
)
