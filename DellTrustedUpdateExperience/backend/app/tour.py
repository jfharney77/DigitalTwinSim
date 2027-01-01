"""The tour: twelve makers, one date, and a repair that is finished too early."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "twelve-parcels-one-restart"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk with one repair, from the workshop where it is made to the laptop that needs it.",
            standard="Six stops on the way of one repair through Dell's monthly calendar.", expert="Dell's monthly release train: reboots against exposure."),
    beats=[
        beat("twelve-makers", "Twelve makers and one laptop", "Twelve parts, twelve makers", ["makers", "pc", "restarts"], dict(
            novice="On the left are the makers of a laptop's parts, one square for each. On the right is the laptop. If every maker sent its repair on the day it was finished, the laptop "
                   "would ask for a restart up to twelve times this month, and many people would press \"later\".",
            standard="Twelve makers on the left, each with a repair this month and a day of its own. Sent one by one, they ask for up to twelve restarts.",
            expert="Twelve vendors, twelve potential reboots."), ms=22_000),
        beat("one-date", "One date that everybody knows", "One date a month", ["calendar", "site", "program"], dict(
            novice="So there is one date. New versions go on Dell's website on the second Tuesday of the month, and the update program on the laptop generally brings them that Friday. The calendar "
                   "at the bottom begins on such a Tuesday.",
            standard="The support site gets everything on the second Tuesday, the update programs generally that Friday. The calendar at the bottom starts on January 12, 2027, a second Tuesday.",
            expert="Second Tuesday on site, that Friday in the tools."), whole=True, ms=22_000),
        beat("the-hole", "Day 10: a hole", "A hole becomes known", ["makers", "calendar", "pc"], dict(
            novice="Ten quiet days, in blue. Then somebody finds a hole in the wireless card's program. The card's maker starts to work, and the laptop is open to strangers.",
            standard="On day 10 a hole in the wireless driver becomes known. Its maker, in orange, starts on a repair.", expert="Day 10: disclosure."), whole=True, ms=18_000),
        beat("finished-early", "Day 14: finished", "The repair is finished, and waits", ["makers", "test", "drawer", "calendar"], dict(
            novice="The maker needs only four days. The repair has been tried on this laptop's model, and it works. It is put with the others that are finished. The day is a Tuesday, though not "
                   "the second one.",
            standard="Four days later the repair is finished and checked. Six others are ready as well.", expert="Day 14: fix ready and validated."), whole=True, ms=24_000,
             question=question(L, dict(novice="The repair was finished on day 14. When does the laptop normally get it?", standard="The repair is ready on day 14. When does a PC normally get it?",
                                       expert="Ready on day 14. Delivered when, in band?"),
                               [(dict(novice="The next day, since it is finished", standard="The next day", expert="Day 15"), False),
                                (dict(novice="On the Friday of the same week", standard="That Friday", expert="Day 17"), False),
                                (dict(novice="On the Friday after the next second Tuesday, more than two weeks later", standard="On day 31, the Friday after the next date",
                                      expert="Day 31, with the next batch"), True)],
                               dict(novice="It waits for the next date, day 28, and the update program brings it three days after that.",
                                    standard="The next date is day 28. The update program follows on the Friday, day 31.", expert="Day 28 on site, plus three for the tools."))),
        beat(SIGNATURE_STEP_ID, "Twelve parcels, one restart", "Twelve parcels, one restart", ["site", "program", "pc", "restarts", "calendar"], dict(
            novice="On day 31 all twelve arrive together, and the laptop asks once: restart now? That is what the calendar is for. Now look at the orange days. The hole was open for "
                   "three weeks, and for 17 of those days the repair was finished. One restart and a long wait come from the same rule. You can't have the first without the second.",
            standard="Twelve repairs, tested and installed together, and one restart. The same calendar kept the hole open for 21 days, 17 of them with a finished repair. That is the bargain, "
                     "and for most holes it is a good one.",
            expert="12 fixes, 1 reboot, 21 days exposed. Batching buys the first two with the third."), whole=True, ms=38_000),
        beat("the-side-door", "The side door", "The same hole, judged dangerous", ["side-door", "calendar", "pc", "restarts"], dict(
            novice="For the worst holes Dell breaks its own rule. The same repair goes out on day 14, and the hole is open for four days. It costs a second restart, on a day that nobody planned. "
                   "Try under the map on the first page what happens when a hole appears on another day.",
            standard="For a serious risk Dell releases at once. The hole is then open for 4 days, and the month has two restarts. The panel on the first page moves the hole to other days, up to the "
                     "one that just misses the date.",
            expert="Out-of-band: 4 days exposed, one extra reboot."), whole=True, ms=28_000),
    ],
)
