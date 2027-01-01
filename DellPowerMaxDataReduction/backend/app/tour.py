"""The data reduction tour: up to the ten terabytes spent on speed, and the day the bet is lost."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "ten-terabytes-for-speed"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A storage cabinet packs data the way one packs a wardrobe. Follow a hundred terabytes through one year.", standard="Seven stops with 100 TB, to see where an array saves room and where it gives some away.",
            expert="PowerMax: raw, inline and extended compression over a year."),
    beats=[
        beat("a-hundred-terabytes", "What the servers see", "A hundred terabytes for many servers", ["data"], dict(
            novice="The upper field is all the data that many servers have stored in one cabinet of drives. Each little square is half a terabyte, about as much as a small laptop holds. The servers always see this amount.",
            standard="The upper field is the data as the servers see it: 100 TB, half a terabyte to a square. It stays the same for the whole tour.", expert="Host view: 100 TB, constant."), ms=20_000),
        beat("three-ways", "Three ways to keep it", "Three ways to keep it", ["open", "once", "twice"], dict(
            novice="The array has three ways to put data away, like a wardrobe. On a hanger, in a flat bag, or pressed as thin as a board. The thinner it is packed, the more fits in, and the more work it is to get it out.",
            standard="Not packed, packed once, packed twice. In this story they take the full room, half and a quarter. Every read of packed data means unpacking.", expert="Raw, inline, extended: 1, 1/2, 1/4 here."), whole=True, ms=21_000),
        beat("all-packed", "On the first day everything is packed", "Everything is packed as it comes in", ["data", "once", "drives", "room"], dict(
            novice="All the data arrives and is packed at once. In the lower field you can see it on the drives. It takes fifty terabytes, half of what the servers see. In the next days the array watches what is asked for.",
            standard="New data is packed as it is written: 100 TB take 50. From now on the array watches which data the servers ask for.", expert="All inline: 50 TB. Statistics start."), whole=True, ms=24_000,
             question=question(L, dict(novice="Soon the array will treat busy and forgotten data differently. Which will then take up the most room for each terabyte?",
                                       standard="Once the array knows what is asked for, which data will take the most room for each terabyte?", expert="Which data ends up with the largest physical footprint per TB?"),
                               [(dict(novice="The oldest, because it has been lying there longest", standard="The oldest", expert="Cold"), False),
                                (dict(novice="The busiest, because it is left unpacked", standard="The busiest", expert="Hot"), True),
                                (dict(novice="All the same, because the same rules hold for all of it", standard="All the same", expert="Equal"), False)],
                               dict(novice="The array leaves the busiest data unpacked, so that nobody has to wait for it to be unpacked again and again.", standard="Up to 20% stays unpacked, and that is the busiest part.",
                                    expert="ABR keeps the hottest 20% raw."))),
        beat(SIGNATURE_STEP_ID, "Ten terabytes for speed", "The busiest fifth stays open", ["open", "drives", "room", "asked"], dict(
            novice="Now there is yellow in the lower field. Today's orders are wanted all day long, so the array takes them out of their bags and leaves them open. They take twice the room, and the drives go from fifty to sixty terabytes. A machine whose job is to "
                   "save room has given some away, on purpose, where it is needed most.",
            standard="The busiest 20 TB are stored unpacked. They take 20 TB where 10 would do, and the total rises from 50 to 60. Look at the two fields: a fifth of the data, in yellow, is a third of what lies on the drives. The array pays ten terabytes "
                     "so that the data most in demand never has to be unpacked.",
            expert="20% of the data, 33% of the footprint. +10 TB bought to avoid decompression on the hot set."), whole=True, ms=36_000),
        beat("the-quiet-pay", "The forgotten data pays", "What nobody has touched for a month", ["twice", "untouched", "room"], dict(
            novice="After a month the array finds forty terabytes that nobody has opened. It packs them again, much tighter, in green. That saves ten terabytes, just as many as were given away.",
            standard="40 TB without a visit for 30 days are packed a second time. They shrink from 20 to 10 TB, and the total is back at 50.", expert="EDC on 40 TB returns the 10 TB."), whole=True, ms=22_000),
        beat("the-old-books", "The day the bet is lost", "The old books are opened", ["twice", "once", "asked", "room"], dict(
            novice="At the year's end everybody wants the old books. They are packed the tightest, and every page has to be unpacked. Today's orders lie open, and nobody wants them. The array looked at yesterday and got today wrong.",
            standard="At the year's end the most wanted data is the one packed the tightest, and the open fifth lies idle. 30 TB are written anew, and the room grows to 57.5 TB. How long the unpacking takes, Dell doesn't say.",
            expert="Hot set flips onto EDC data; 57.5 TB. Dell publishes no latency for it."), whole=True, ms=26_000),
        beat("the-rest-of-the-year", "Right for most of the year", "The books are closed again", ["data", "drives", "room"], dict(
            novice="A month later all is as before. For a company whose days are alike, this way of packing is a good bet. If yours has one great day a year, try that day beforehand. And if your data arrives already encrypted, none of this helps, because it can't be packed.",
            standard="A month later the array is back at 50 TB. The bet suits data whose busy part stays the same. Whoever has a year's end should test it in advance, and whoever encrypts on the servers should plan without any saving.",
            expert="Back to 50 TB. Test period-end runs; expect 1:1 on host-encrypted data."), whole=True, ms=27_000),
    ],
)
