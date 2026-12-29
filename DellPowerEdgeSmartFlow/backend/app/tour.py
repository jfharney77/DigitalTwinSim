"""The tour: why two drives had to go, and why leaving them out was not enough."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-gap-is-the-part"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short look into a flat server, to find out why its most useful place is an empty one.",
            standard="Seven stops through an R660, from ten drives and too much heat to a front with a hole in it.", expert="R660: inlet area against bays."),
    beats=[
        beat("from-above", "A server with its lid off", "A flat server, seen from above", ["fans", "cpu-1", "cpu-2"], dict(
            novice="You are looking down on a server without its lid. Its front is at the bottom. Fans in the middle pull cold air in from there and push it over two processors, the hottest parts in the box. "
                   "The warm air leaves at the top.",
            standard="An R660 from above, front at the bottom. Four sets of fans move air from the front, over two processors, to the back.",
            expert="R660, front at the bottom, front-to-back air."), ms=20_000),
        beat("shared-front", "Drives sit where the air comes in", "Drives and air share the front", ["drives-left", "middle", "drives-right", "fans"], dict(
            novice="The drives are at the front too, ten in a row. The blue lines are the air that gets past them. For ordinary processors that is enough.",
            standard="Ten drives fill the front, and the air comes in around them. With processors of modest power that is all right.",
            expert="Ten bays across the inlet."), whole=True, ms=18_000),
        beat("too-hot", "Two processors too hot for this air", "Ten drives and two hot processors", ["cpu-1", "cpu-2", "limit", "liquid"], dict(
            novice="This buyer wants two processors of 350 watts. With this front, air can take care of 300. The bar on the right shows it. Without a change, this server needs pipes with liquid.",
            standard="Each processor draws 350 W. Behind the ordinary front Dell allows 300 W on air at 30 °C, so this order would need liquid cooling.",
            expert="350 W wanted, 300 W allowed on air."), whole=True),
        beat("covers", "Two drives fewer, and two covers", "Two drives left out, the holes covered", ["middle", "limit"], dict(
            novice="So the buyer gives up two drives, the ones in the middle. Covers close the holes, as they do on any server with empty places. Now look at the limit on the right before you answer.",
            standard="The two middle drives are left out and their places are closed with covers, the usual thing to do with empty places. Something is still in the way.",
            expert="Middle bays blanked."), whole=True, ms=24_000,
             question=question(L, dict(novice="The two middle drives are gone and their holes are covered. Is that enough to cool the hot processors?",
                                       standard="Is it enough to leave out the two middle drives and cover their places?", expert="Do blanks in the middle bays suffice?"),
                               [(dict(novice="Yes, two drives fewer leave more room for air", standard="Yes, there is more room for air", expert="Yes"), False),
                                (dict(novice="No, because a covered hole lets no air in", standard="No, a covered place lets no air in", expert="No, blanks block the inlet"), True),
                                (dict(novice="Yes, because two drives fewer make less heat", standard="Yes, there is less heat from drives", expert="Yes, less drive load"), False)],
                               dict(novice="The place has to be open. A cover is as much in the way of the air as a drive.",
                                    standard="A cover blocks the air as a drive does, and Dell's limit goes by the kind of front, not by the number of drives in it.",
                                    expert="The limit follows the chassis, not the drive count."))),
        beat(SIGNATURE_STEP_ID, "The gap is the part", "A grille where the covers were", ["middle", "fans", "cpu-1", "cpu-2", "limit"], dict(
            novice="Here the server has another front. In the middle there is a grille, and behind the grille there is nothing at all. A broad stream of cold air goes straight to the processors. Now 350 watts are allowed, "
                   "and the pipes are not needed. It looks as if something is missing. What is missing is what makes it work.",
            standard="The Smart Flow front puts a grille in the middle and keeps the way behind it clear. The limit rises to 350 W a processor, on air. The part of this front that does the most is the "
                     "one that holds nothing.",
            expert="Central inlet, clear path: 350 W on air at 30 °C. The void is the feature."), whole=True, ms=34_000),
        beat("summer", "The room still counts", "The room gets warmer", ["room", "limit", "cpu-1", "cpu-2"], dict(
            novice="In a warm summer the room reaches 35 degrees. The same grille now cools 300 watts and not 350. If you buy these processors, you also have to keep the room cool.",
            standard="At 35 °C the limit behind the grille is 300 W, and behind the ordinary front 270. The grille buys watts, and a warm room takes them back.",
            expert="35 °C: 300 against 270 W."), whole=True, ms=20_000),
        beat("no-place", "Two drives that cannot come back", "Two more drives, and no place for them", ["middle", "table", "order", "cards"], dict(
            novice="Later the owner needs two more drives, and they stay on the table. The front was chosen when the server was ordered, and by the order system. If you need many drives and your processors are "
                   "modest, make sure you get the ordinary front.",
            standard="Two more drives find no place at the front, only at the back and at the cost of card slots. Whoever needs drives more than watts should check which front the order system has picked. Try "
                     "other rooms and processors under the map on the first page.",
            expert="Front bays are gone for good; rear cage costs risers. Check the configurator's pick."), whole=True, ms=26_000),
    ],
)
