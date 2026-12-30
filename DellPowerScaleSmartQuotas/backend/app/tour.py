"""The SmartQuotas tour: up to the day the cluster is full and no rule is broken."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "full-with-nobody-over"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a shared disk on which more has been promised than there is, to see what happens when people take the promise at its word.",
            standard="Seven stops through a PowerScale cluster that promises 500 TB out of 200.", expert="SmartQuotas: overcommit, and the failure no quota reports."),
    beats=[
        beat("a-shared-disk", "One big disk for everybody", "One big disk made of many boxes", ["tank"], dict(
            novice="At the bottom left is the real thing: disks in the basement that act as one, 200 terabytes in all. Every small square is a terabyte. "
                   "The wide row at the top is the people who share it, with a folder for each.",
            standard="Bottom left, the cluster: 200 TB, one square for each. Across the top, the folders of the 1,000 people who share it.",
            expert="200 TB cluster below, 1,000 user directories above."), ms=20_000),
        beat("room-for-files", "Not all of it is for files", "Some of it is spoken for", ["tank"], dict(
            novice="Every file is kept with some extra data, drawn in blue, so that a broken disk loses nothing. After that there is room for 160 terabytes of files.",
            standard="With a quarter on top for protection, the 200 TB hold 160 TB of files. The quarter is this twin's assumption.",
            expert="25% FEC assumed: 160 TB of data."), ms=18_000),
        beat("the-promise", "A promise two and a half times too large", "Five hundred terabytes are promised", ["team", "others", "tank"], dict(
            novice="Each person may use up to 500 gigabytes. A thousand times that is 500 terabytes. The row on top is drawn that much larger than the disks below. "
                   "It saves a great deal of money, because most people will use very little.",
            standard="1,000 limits of 500 GB add up to 500 TB. Dell's own paper gives this example. It works because most people leave most of their share alone.",
            expert="500 TB of hard quotas on 200 TB."), whole=True),
        beat("the-alarm", "Three quarters full", "The alarm rings at three quarters", ["tank", "bell", "administrator"], dict(
            novice="After a year and a half the disks are three quarters full and an alarm goes off. More disks are ordered. They will take eight weeks, and at the "
                   "usual pace the free part would last half a year. Then one team starts saving a lot.",
            standard="At 75 percent the alarm rings and nodes are ordered, eight weeks away. At the usual pace 50 TB last six months. Then one team starts to "
                     "save in earnest.",
            expert="75% alert, eight-week lead, six months of runway at trend. Then the trend breaks."), whole=True, ms=26_000,
             question=question(L, dict(novice="Three weeks later the disks are completely full, and nobody can save. How many people must have gone over their limit?",
                                       standard="Three weeks later the cluster is full. How many people must have gone over their limit?",
                                       expert="Pool at zero. Minimum number of quota violations?"),
                               [(dict(novice="At least one, or it could not be full", standard="At least one", expert="≥ 1"), False),
                                (dict(novice="About a hundred, the whole team", standard="About a hundred", expert="~100"), False),
                                (dict(novice="None at all", standard="None", expert="0"), True)],
                               dict(novice="The limits add up to 500 terabytes and the disks hold 200. People can fill the disks long before all of them reach their limits.",
                                    standard="The limits add up to 500 TB, so 200 TB can be used up with every folder under its own line.",
                                    expert="Σ quotas exceeds the pool, so zero suffices."))),
        beat(SIGNATURE_STEP_ID, "Full, and nobody did anything wrong", "Full, and nobody over the limit", ["team", "tank", "over-limit", "folder-says"], dict(
            novice="The narrow glass at the top left is a team of a hundred. Each of them filled their folder exactly to the line, as they were allowed to. That "
                   "took the last free space on the disks. Look at the right: zero people over their limit, and a colleague's folder still says that 378 "
                   "gigabytes are left. That colleague can't save a single page.",
            standard="A hundred people took all of what they were promised, and the disks are full for all thousand. The counter of broken limits stands at 0, and "
                     "the other folders still report 378 GB left. Every rule was kept. No rule was about the sum.",
            expert="100 users at quota exhaust the pool. Violations 0; clients still see 378 GB of quota headroom."), whole=True, ms=36_000),
        beat("the-price", "What it costs", "Cleared out in a hurry", ["team", "tank", "on-order", "bay"], dict(
            novice="The team deletes what it can, and after two days people can save again. Two lost days are the price of the disks that were not bought. The new "
                   "ones are still five weeks away, and until then it can happen again.",
            standard="The team clears 48 TB and work goes on, after two days without a save. The nodes are still five weeks away. The alarm rang in time for the usual "
                     "growth and too late for a hundred people at once.",
            expert="48 TB freed; exposure remains until nodes land. Size the alert to lead time at worst-case growth."), whole=True, ms=26_000),
        beat("your-own-promise", "How much is safe to promise", "Cleared out in a hurry", ["others", "tank"], dict(
            novice="With 160 gigabytes each, this could never happen, and most of the disks would stand empty. Under the map on the first page you can choose the limit "
                   "and see how many people it takes to fill the disks.",
            standard="At 160 GB a person the promises are covered, and most of the cluster stays unused. Try other limits under the map on the first page.",
            expert="Fully backed at 160 GB per user. The rest is a bet on behaviour."), whole=True, ms=20_000),
    ],
)
