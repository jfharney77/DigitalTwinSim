"""The Mixed Use drive's tour: less on the label, more years, and what the hidden room can't do."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "less-on-the-label"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short look into two drives, to find out why the one with less room can cost more.",
            standard="Seven stops through two flash drives that differ in what they show.", expert="Over-provisioning, 1 against 3 DWPD."),
    beats=[
        beat("two-on-the-list", "Two lines on the price list", "Two lines on one price list", ["read", "mixed"], dict(
            novice="Two drives for a server. The left one shows 3,840 gigabytes and the right one 3,200. Usually the right one costs more. At first sight nobody would buy it.",
            standard="Read Intensive with 3,840 GB on the left, Mixed Use with 3,200 on the right. The right one is typically the dearer of the two.", expert="RI 3.84 TB, MU 3.2 TB, MU dearer."), ms=20_000),
        beat("the-same-inside", "As much flash in one as in the other", "The lids come off", ["read-flash", "mixed-flash"], dict(
            novice="With the lids off, each drive has 64 squares of flash, 64 gigabytes to a square. That makes 4,096 gigabytes in both. The maker doesn't say so. It is worked out from the sizes.",
            standard="Each holds 4,096 GB of flash, as far as can be worked out from the sizes. Neither label shows all of it.", expert="4,096 GB raw in each, inferred."), whole=True, ms=20_000),
        beat("a-few-empty-places", "A few places that aren't on the label", "Read Intensive, new", ["read-flash", "read-hidden"], dict(
            novice="On the left four squares are blue. They aren't on the label. Before flash can be written again, a large piece of it has to be wiped, and what is still good in it has to be moved first. For "
                   "that the drive needs a few empty places.",
            standard="256 GB of the left drive are kept back. Flash is wiped in large blocks, and the drive needs empty ones to move data into. All flash drives keep some.", expert="256 GB spare for garbage collection.")),
        beat("a-busy-database", "Worn out before the server", "The database moves in", ["database", "read-flash", "read-years"], dict(
            novice="A busy database writes 8 terabytes a day to the left drive. Look at the orange bar below it. After 2.4 years the drive has had as much writing as its maker allows. The server is to run for five.",
            standard="At 8 TB a day, the 7,008 TB that the maker allows last 2.4 years. The server is meant to run for five.", expert="8 TB a day: 2.4 years to 7,008 TBW."), whole=True, ms=26_000,
             question=question(L, dict(novice="The right drive has just as much flash inside and shows 640 gigabytes less. What has become of them?",
                                       standard="Both have the same flash. The right one shows 640 GB less. What became of the rest?", expert="Where are Mixed Use's missing 640 GB?"),
                               [(dict(novice="They are faulty, and the maker has switched them off", standard="It is faulty and switched off", expert="Failed dies, binned down"), False),
                                (dict(novice="The drive keeps them for itself, so that it wears more slowly", standard="The drive keeps it to wear more slowly", expert="Spare area for endurance"), True),
                                (dict(novice="They can be opened later, if you pay for a licence", standard="It can be unlocked with a licence", expert="Licensed capacity"), False)],
                               dict(novice="They work perfectly. The drive needs empty places to tidy up, and here it has kept more of them.", standard="It is empty working room. The more a drive has, the less it has to move.",
                                    expert="More over-provisioning, lower write amplification, higher TBW."))),
        beat(SIGNATURE_STEP_ID, "Less on the label", "The same database on Mixed Use", ["mixed-flash", "mixed-hidden", "mixed-years"], dict(
            novice="Here is the same database on the right drive. Count the blue squares: fourteen, against four. With so much empty room there is far less to push about, and the same work wears the drive less. The bar "
                   "below is full now, for six years. You see less room on the label because the rest has been turned into time.",
            standard="The same data and the same writing. 896 GB are hidden here and 256 there. The drive moves less, and its maker allows 17,520 TB in place of 7,008. That is six years and not 2.4. The room that is "
                     "missing on the label has been turned into years.",
            expert="896 against 256 GB spare, 17,520 against 7,008 TBW, 6 against 2.4 years at 8 TB a day."), whole=True, ms=36_000),
        beat("no-way-in", "Room that nobody can reach", "It grows, and it no longer fits", ["database", "mixed-flash", "mixed-label"], dict(
            novice="Two years later the database has grown by a tenth, and the drive is full. The blue squares hold none of your data and can't be used for it. A hundred gigabytes stay outside.",
            standard="The database now needs 3,300 GB, and the label ends at 3,200. The 896 hidden gigabytes don't help. That is the price.", expert="3,300 against 3,200 GB: over-provisioning isn't addressable."), whole=True),
        beat("a-quiet-archive", "For whom it is wasted", "A photo archive takes the first drive", ["archive", "read-flash", "read-years"], dict(
            novice="A photo archive hardly ever changes. On the plain left drive it has more room and will never wear anything out. For this one the dearer drive would be a mistake. So first ask how much is written in a "
                   "day.",
            standard="An archive that writes 0.1 TB a day needs room and no endurance. Read Intensive is the better drive for it. Under the map on the first page you can find the amount of writing at which that "
                     "changes.",
            expert="0.1 TB a day: buy capacity. Break-even for five years is 3.84 TB a day."), whole=True, ms=24_000),
    ],
)
