"""The R740xd from AC to a running system, then its three drive locations are filled.

The ledger counts bays and always adds up to what is fitted. Every drive adds the same
eight watts wherever it sits; what differs is the fans. The mid tray stands in the air
the processors need, so four drives there raise the fans more than twelve at the front
or two at the rear. The fan percentages are typical values, chosen in that order.
"""

from __future__ import annotations

from twinkit.poweredge import act_step, ledger, poweron, stamp

from .leveling import L
from .machine import DRIVE_W, FRONT_BAYS, MID_BAYS, REAR_BAYS, C
from .models import PowerOnState

ACT_PHASE = "fill"
ACT_TITLE = "Fill all three places"
INTRO = L(
    novice="Watch the server start with no big drives in it. Then fill it: twelve at the front, four in the middle, two at the back. Keep "
           "an eye on the fans, because the middle four are the ones they notice.",
    standard="The R740xd starts empty of data drives. Then its three locations are filled in turn: twelve front, four above the processors, "
             "two at the rear. The ledger counts bays, and the fan line shows which place costs the most air.",
    expert="AC to OS, then 12 + 4 + 2 LFF drives. Watch fan speed per location.")

IDLE_W = C.watts[-1]
FAN = {"none": 30, "front": 38, "mid": 58, "rear": 60}


def _bays(front: int, mid: int = 0, rear: int = 0):
    return ledger("3.5-inch drives fitted", "drives", [("Front bay", front), ("Tray over the processors", mid), ("Rear cage", rear)],
                  "Drives in the machine", "arithmetic")


def _w(drives: int) -> int:
    return IDLE_W + DRIVE_W * drives


def _act() -> list:
    f, m, r = FRONT_BAYS, MID_BAYS, REAR_BAYS
    return [
        act_step(L, ACT_PHASE, "Twelve at the front", 90, ["bay", "backplane", "expander", "perc"], _w(f), FAN["front"], dict(
            novice=f"Twelve large drives slide in at the front and spin up a few at a time. They are the first thing the cool air meets, so "
                   f"they are easy to cool. Each uses about {DRIVE_W} watts.",
            standard=f"The twelve front bays are filled and the controller spins the drives up in turn. They stand in the coolest air. At about "
                     f"{DRIVE_W} W each they add {f * DRIVE_W} W, and the fans rise a little.",
            expert=f"12 LFF at the intake: +{f * DRIVE_W} W, small fan rise."), _bays(f)),
        act_step(L, ACT_PHASE, "Four over the processors", 60, ["mid-tray", "mid-backplane", "fan-0", "fan-1", "fan-2", "fan-3", "fan-4", "fan-5"],
                 _w(f + m), FAN["mid"], dict(
            novice="Four more go on the tray that folds down over the processors. Only four, but listen to the fans: they speed up more than they "
                   "did for all twelve at the front. The tray is standing in the wind the processors need.",
            standard=f"Four drives go on the tray above the processors. They add only {m * DRIVE_W} W, yet the fans rise more than they did for "
                     "twelve: the tray narrows the path to the heat sinks and warms the air on its way. Dell answers with lower heat sinks and a "
                     "wattage limit for the processors.",
            expert=f"4 LFF mid: +{m * DRIVE_W} W but the largest fan step; low-profile heat sinks, CPU cap."), _bays(f, m)),
        act_step(L, ACT_PHASE, "Two at the back", 45, ["rear-drives", "rear-backplane"], _w(f + m + r), FAN["rear"], dict(
            novice="The last two go in the cage at the back. The air has already passed the processors by then, so the fans barely change. What "
                   "this place costs is room: the cage sits where add-in cards would go.",
            standard="The rear cage takes the last two. It is downstream of the processors, so the fans hardly move. Its price is the riser space "
                     f"it occupies. The machine now holds {f + m + r} large drives in two rack units.",
            expert="2 LFF rear: negligible thermal cost, loses risers."), _bays(f, m, r)),
        act_step(L, ACT_PHASE, "Every bay at work", 120, ["bay", "mid-tray", "rear-drives", "perc"], _w(f + m + r) + 60, FAN["rear"] + 5, dict(
            novice="All eighteen drives work together as one large store. If one breaks at the front or back it is pulled out while the server runs. "
                   "To reach one in the middle, the server is slid out and its lid is opened.",
            standard="Eighteen drives serve one volume. Front and rear drives are replaced from outside. A drive in the middle means sliding the "
                     "server out and opening the lid, which is one more reason to fill that place last.",
            expert="18 LFF in one volume. Mid drives need the lid off to service."), _bays(f, m, r)),
    ]


def simulate() -> list[PowerOnState]:
    return stamp([*poweron(L, C), *_act()])
