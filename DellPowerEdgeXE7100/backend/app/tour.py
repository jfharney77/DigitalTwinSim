"""The XE7100's tour: up to the server that ends the rolling, and what it costs to notice late."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-seventh-one-stays-for-good"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short story about a very heavy cabinet, and the moment from which it can't be moved any more.",
            standard="Seven stops through a rack that is filled with XE7100 servers, up to the one that pins it to the floor.", expert="XE7100 rack: static against dynamic rating."),
    beats=[
        beat("hundred-disks", "A drawer with a hundred disks", "A server with a hundred disks", ["opened"], dict(
            novice="At the right you see a server from above, without its lid. Every small field is a disk. There are a hundred of them, and together with the case they weigh 143 kilograms. Two grown people weigh about as much.",
            standard="One XE7100 with its lid open: 100 disks in a case five units high. Full, it weighs up to 143 kg.",
            expert="XE7100: 100 disks, 5U, 143 kg."), ms=20_000),
        beat("two-limits", "One rack, two limits", "A rack with two limits", ["rack", "wheels", "scale", "rolling", "standing"], dict(
            novice="The tall cabinet is a rack. Eight of these servers fit in. At the left its weight is stacked up, with two white lines for its limits. The upper line holds while it stands on its feet, the lower one while it is "
                   "pushed on its wheels.",
            standard="The rack has eight places for these servers. It may carry 1,360 kg standing on its feet and 1,020 kg while it is rolled.",
            expert="42U: static 1,360, dynamic 1,020 kg."), whole=True),
        beat("before-servers", "Not in its place yet", "The rack with everything but servers", ["gear", "wheels", "place"], dict(
            novice="The rack stands where the boxes were unpacked. It belongs in the room next door. Two switches and two power strips are in it, and it could be rolled over now. But someone starts filling it.",
            standard="The rack is still in the unpacking room, with 30 kg of switches and power strips in it. Its place is next door.",
            expert="Staging area, 30 kg of gear."), whole=True, ms=18_000),
        beat("six-in", "Six servers, and it still rolls", "Six servers", ["rack", "scale", "rolling", "standing", "wheels"], dict(
            novice="Six servers are in now. The stack is just under the lower line, the green line still leads next door, and two places are free. The seventh server is already on the lifting table.",
            standard="Six servers and the small equipment make 887 kg. The rack may still be rolled. It has two free places, and the seventh server is ready.",
            expert="6: 887 of 1,020 dynamic."), whole=True, ms=24_000,
             question=question(L, dict(novice="The seventh server goes in, and one place is still free. What must nobody do from now on?",
                                       standard="Seven servers are in the rack and one place is free. What is no longer allowed?", expert="At seven: what is ruled out?"),
                               [(dict(novice="Switch it on, because it would draw too much power", standard="To switch it on", expert="Power-on"), False),
                                (dict(novice="Roll it, because it is too heavy for its wheels", standard="To roll it", expert="Moving it"), True),
                                (dict(novice="Put in the eighth, because the rack would break", standard="To put in the eighth", expert="Unit eight"), False)],
                               dict(novice="Standing still it can carry the seventh and the eighth. On its wheels it can't carry even the seventh.",
                                    standard="1,030 kg of equipment is over the 1,020 for rolling. Standing, there is still room for the eighth.", expert="1,030 > 1,020 dynamic; static has room."))),
        beat(SIGNATURE_STEP_ID, "The seventh one stays for good", "The seventh server", ["rack", "scale", "rolling", "standing", "wheels"], dict(
            novice="The seventh slides in like the six before it. No light, no sound. But the stack has crossed the lower line and its top is orange. The upper line is still far off, so the rack may stand here for years with all seven. It just can't go anywhere. Whoever "
                   "pushed this server in has decided where the rack will live.",
            standard="Seven servers and the small equipment make 1,030 kg, and the limit for rolling is 1,020. Standing, the rack is well within its limit and has a free place. It is far from full, and it can no longer be moved. "
                     "Nothing on it says so.",
            expert="1,030 against 1,020 dynamic, 1,154 against 1,360 static. Position is now fixed."), whole=True, ms=34_000),
        beat("eight-in", "Full, and only just allowed to stand", "The eighth server", ["rack", "scale", "standing"], dict(
            novice="The eighth fits too. Now the stack is close to the upper line as well. Only 64 kilograms are left for the rails and cables.",
            standard="With the eighth server the rack stands at 1,296 of 1,360 kg. Rails and cables have to find room in the last 64.",
            expert="8: 1,296 of 1,360 static."), whole=True, ms=18_000),
        beat("three-hundred-by-hand", "Finding out too late", "It has to go next door after all", ["opened", "crates", "rack", "place"], dict(
            novice="The rack does have to go next door. So three hundred disks are pulled out by hand, labelled and carried in crates. The three blue servers are the ones without disks. Then it rolls. If you "
                   "expect to move your machines often, put only six in a rack. If not, fill the rack where it will stand.",
            standard="To get under the limit, three servers give up all their disks: 300, each with a label for its slot. Rolling the rack first and filling it afterwards would have cost nothing. A buyer who moves often "
                     "should stop at six to a rack.",
            expert="Pull 300 disks, roll at 971 kg, repopulate. Or fill in place, or cap at six."), whole=True, ms=28_000),
    ],
)
