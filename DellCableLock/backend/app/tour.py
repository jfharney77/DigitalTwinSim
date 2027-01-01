"""The tour: three things on a desk, two holes that look alike, and 300 locks that hold 200 things."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "as-many-locks-as-things"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk round an office desk, to look into three small holes that nobody ever looks into.", standard="Seven stops from a loose desk to one that is held, by way of 100 locks that hold nothing.", expert="Wedge and K-Slot across one office."),
    beats=[
        beat("three-things", "Three things on a desk", "A desk with three things on it", ["laptop", "dock", "monitor"], dict(
            novice="At the top is one desk with a laptop, a dock and a monitor. Below are all 100 desks of the office, one square for each thing. Every thing can be tied to the desk by a cable with a lock, so that nobody walks off with it.",
            standard="One desk with a laptop, a dock and a monitor at the top, and the whole office below it. Each thing has a slot for a cable lock.", expert="One desk above, 100 below: laptop, dock, monitor."), ms=20_000),
        beat("look-into-the-holes", "Look into the holes", "Two holes that look the same", ["laptop-slot", "dock-wedge", "dock-standard", "monitor-slot"], dict(
            novice="Here the holes are drawn large. The yellow ones are a little shorter than the blue ones, by less than two millimetres. On a real desk nobody sees that.",
            standard="The slots, to scale with each other: the wedge in yellow, 4.8 mm wide, and the standard one in blue, 6.4 mm wide.", expert="Wedge 4.8 mm, K-Slot 6.4 mm."), whole=True),
        beat("nothing-is-held", "Nothing is held", "The office is new", ["passer-by", "all-laptops", "all-docks", "all-monitors"], dict(
            novice="The office is new, and not one thing is tied down. Somebody who walks past could take any of the 300.",
            standard="On the first day nothing is held. Anyone in passing could take any of 300 things.", expert="0 of 300."), whole=True, ms=20_000),
        beat("good-locks", "The laptops first", "100 wedge locks for the laptops", ["wedge-locks", "laptop-slot", "all-laptops"], dict(
            novice="The office buys 100 locks for the laptops, and they all click in. Everybody is pleased. So the office orders 200 more of the same, one for each thing that is left.",
            standard="100 wedge locks hold all 100 laptops. The office is pleased and orders 200 more of the same.", expert="100 N17 on 100 laptops. Reorder: 200 N17."), whole=True, ms=26_000,
             question=question(L, dict(novice="Now there are 300 locks for 300 things. How many things will they hold?", standard="300 equal locks for 300 things: how many things do they hold?", expert="300 N17 for 300 devices: secured?"),
                               [(dict(novice="All 300, one lock for each", standard="300", expert="All 300"), False),
                                (dict(novice="200, because the monitors have the other hole", standard="200", expert="200, no wedge on monitors"), True),
                                (dict(novice="100, because these locks are made for laptops", standard="100", expert="100, laptops only"), False)],
                               dict(novice="The dock has both kinds of hole, so it takes them too. The monitor has only the long one.", standard="Laptops and docks have a wedge slot. Monitors have only the standard one.", expert="Laptop and dock take N17; monitors are K-Slot only."))),
        beat(SIGNATURE_STEP_ID, "As many locks as things", "As many locks as things", ["wedge-locks", "spare-locks", "monitor-slot", "all-monitors"], dict(
            novice="There is a lock for every thing in the office, and it says so on the bill. Now look at the right. Every square of the monitors is orange. Each has its lock lying beside it, and none of them fits. Pushing harder leaves a scratch and holds nothing. Somebody "
                   "who walks past can still take a hundred things. The number was right, and the kind was wrong.",
            standard="300 locks for 300 things, and 100 of them lie beside loose monitors. The laptops and the docks are held. The monitors have the other slot, and force only scratches the case. The number on the order was right, and the kind was wrong.",
            expert="Count matches, type doesn't: 200 secured, 100 N17 beside 100 K-Slots."), whole=True, ms=36_000),
        beat("four-hundred-locks", "What it takes now", "100 of the other kind", ["standard-locks", "monitor-slot", "spare-locks", "bill"], dict(
            novice="A hundred of the other kind hold the monitors. It took 400 locks and almost $10,800. If somebody had looked into the holes first, 300 locks for about $8,300 would have done the same.",
            standard="100 standard locks for the monitors close the gap. 400 locks and $10,796, where 300 for $8,297 would have been enough.", expert="400 locks, $10,796, against 300 for $8,297."), whole=True),
        beat("it-does-not-stay-settled", "It doesn't stay settled", "20 tablets without a slot", ["laptop-slot", "all-laptops", "dock"], dict(
            novice="Then twenty laptops become tablets with no hole at all. Those belong in a drawer that can be locked. One thing to take along: if you have a lock and don't know which kind it is, try it on the dock, which has both holes. And look before you order, in the panel "
                   "under the map on the first page.",
            standard="Twenty tablets without a slot are loose again, and no lock helps them. Of the three things on a desk only the dock takes either kind. Try your own order in the panel under the map.",
            expert="Slotless tablets reopen the gap. Only the dock takes either lock."), whole=True, ms=26_000),
    ],
)
