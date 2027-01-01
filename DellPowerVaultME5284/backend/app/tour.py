"""The ME5284's tour: up to the moment the drawer is out, and then the clock."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "forty-two-move-and-none-stop"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a box full of disks, on the day one of them has to be changed.",
            standard="Seven stops through the ME5284, on the day one of its 84 disks has to be changed.", expert="ME5284: a drive swap in a drawer enclosure."),
    beats=[
        beat("two-drawers", "A filing cabinet for disks", "Eighty-four disks in two drawers", ["top-drawer", "bottom-drawer"], dict(
            novice="This box stores a company's data on 84 disks. They stand upright in two drawers, as files do in a cabinet. You are looking down on them. On the left is the space in front of the rack, and it is still empty.",
            standard="The PowerVault ME5284 from above: two drawers with 42 disks each, in a box 22 cm high. On the left is the space in front of the rack.", expert="ME5284, top view: 2 × 42 drives."), ms=20_000),
        beat("the-back", "Two computers at the back", "Two controllers, wired to both drawers", ["controllers", "servers", "fans"], dict(
            novice="At the back sit two small computers that manage the disks, and one can stand in for the other. Below them are the servers that need the data. Fans draw cool air from the front over all the disks.",
            standard="Two controllers manage the disks for the servers below. Fans pull air from the front over both drawers to the back.", expert="Dual controllers, attached hosts, front-to-back air."), whole=True, ms=20_000),
        beat("a-disk-dies", "One disk dies", "One disk fails", ["top-drawer", "old-disk", "data"], dict(
            novice="A disk in the upper drawer breaks. The others start at once to write its data again, on room they have kept free. So there is no panic. But the dead disk has to come out, and it stands in the middle of 41 "
                   "healthy ones. The whole drawer must be pulled.",
            standard="One disk fails. The others write its data again on their free room, without waiting for a new one. To get at the dead disk, somebody has to pull out the drawer with all 42.",
            expert="Drive fault, ADAPT rebuild under way. The swap needs the drawer out."), whole=True, ms=26_000,
             question=question(L, dict(novice="The drawer slides out so that one disk can be changed. What do the other disks in it do?", standard="The drawer slides out to change one disk. What do the other 41 in it do?",
                                       expert="Drawer extended: state of the other 41 drives?"),
                               [(dict(novice="They stop, because they are pulled away from the back of the box", standard="They stop until the drawer is shut", expert="Offline until closed"), False),
                                (dict(novice="They keep working, because their cables come along", standard="They keep working", expert="Online"), True),
                                (dict(novice="They hand their work to the lower drawer first", standard="Their work moves to the lower drawer first", expert="Evacuated to the other drawer"), False)],
                               dict(novice="The cables are long enough to move with the drawer, so nothing is unplugged.", standard="Nothing is unplugged. The cables between the drawer and the back of the box move along.",
                                    expert="Moving cables keep the drawer powered and connected."))),
        beat(SIGNATURE_STEP_ID, "Forty-two move, and none stops", "The drawer comes out, and nothing stops", ["drawer-out", "servers", "clock"], dict(
            novice="The drawer is out. Its disks are now on the left, in front of the rack, about 35 kg of them. The yellow ones go on turning and working while they stand there in the open. Only the orange one is dead, and it was "
                   "dead before. The servers notice nothing at all. But look at the bottom left. A clock has started to run.",
            standard="All 42 disks of the upper drawer now stand in front of the rack. 41 of them go on working in the open, in yellow. Opening the drawer has stopped none. The servers don't notice. What has started is a clock.",
            expert="Drawer extended, 41 of 42 online as before, zero drives lost to the move. The timer is running."), whole=True, ms=36_000),
        beat("half-a-minute", "Half of it is waiting", "Wait half a minute, then swap", ["drawer-out", "old-disk", "new-disk", "clock"], dict(
            novice="A disk that has just been let loose may still be turning. It gets half a minute to stop. Then it comes out, and the new one goes into the same place. Whoever has to go and look for the new disk now is in trouble.",
            standard="The old disk gets 30 seconds to stop turning, then the new one takes its slot. One minute is gone. The new disk had to lie ready beforehand.",
            expert="30 s spin-down, then swap. Pre-stage the replacement."), whole=True),
        beat("shut-in-time", "Shut after a minute and ten", "Shut again, with time to spare", ["top-drawer", "clock", "fans"], dict(
            novice="The drawer is back in after one minute and ten seconds. Two minutes are allowed. All 84 disks work, and the box has taken the new one in without being told.",
            standard="Shut after 1:10 of the 2:00 that Dell allows. The new disk is taken in without a command.", expert="Closed at 70 s of 120. Auto-join."), whole=True, ms=18_000),
        beat("left-open", "The price is a clock", "Another day the drawer stays open", ["drawer-out", "clock", "fans"], dict(
            novice="Here is what the idea costs. Another day the drawer stays open for five minutes. Everything still works, so nobody worries. But the air goes the wrong way, and a box that gets too hot may switch itself off, with all 84 "
                   "disks. On the first page you can try how many disks you could change in two minutes.",
            standard="An open drawer spoils the airflow. After five minutes all 84 disks still work, but a box that overheats may shut itself down, and then none does. Try under the map on the first page how much "
                     "fits into two minutes.",
            expert="Past 120 s the risk is a thermal shutdown of all 84. Try the timer on the first page."), ms=28_000),
    ],
)
