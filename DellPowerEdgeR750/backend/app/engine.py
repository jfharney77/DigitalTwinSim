"""The R750 from AC to a running system, then a boot drive fails.

The act is the machine's one idea: the BOSS-S2 card is reached from the rear and
is hot-plug, so the whole repair happens with the host up. The ledger counts the
seconds the host was off, stage by stage, in the same four rows the R740 twin
uses for the same repair. Here every row is zero, and the test says why: the
trace's power never falls below the running level.
"""

from __future__ import annotations

from twinkit.poweredge import act_step, ledger, poweron, stamp

from .leveling import L
from .machine import C
from .models import PowerOnState

ACT_PHASE = "service"
ACT_TITLE = "A boot drive fails"

INTRO = L(
    novice="First, watch the server start: a small helper computer wakes, then the fans, the processors and the memory. Then one "
           "of the two small drives that hold the operating system breaks. See how long the server is switched off while it is "
           "repaired.",
    standard="The R750 starts the way every PowerEdge does: standby power, iDRAC, main power, memory training, operating system. "
             "Then one of its two boot drives fails, and the ledger counts how long the server is off while it is replaced.",
    expert="AC to OS, then a failed M.2 in the BOSS-S2 mirror. The ledger counts host-off seconds.",
)

#: The host's power with the operating system up and a light load.
RUNNING_W = C.watts[-1]


def _off(shut_down: int = 0, lid: int = 0, swap: int = 0, power_on: int = 0):
    return ledger("Time the server was switched off", "s", [
        ("Shutting down", shut_down), ("Lid off, card out", lid), ("New drive in, lid on", swap), ("Powering on again", power_on)],
        "Server off for", "illustrative")


def _act() -> list:
    return [
        act_step(L, ACT_PHASE, "One boot drive fails", 30, ["boss", "idrac"], RUNNING_W, 30, dict(
            novice="One of the two small start-up drives stops working. Nobody using the server notices. The other drive holds the "
                   "same copy of everything, so it simply carries on alone, and the helper computer sends a warning.",
            standard="One M.2 drive in the boot mirror fails. The controller on the card serves the operating system from the "
                     "other copy, and iDRAC raises an alert. The host does not stop, but there is now only one copy.",
            expert="M.2 fault in the BOSS-S2 mirror; served from the survivor; alert raised."), _off()),
        act_step(L, ACT_PHASE, "Out through the back", 120, ["boss"], RUNNING_W, 30, dict(
            novice="A technician walks to the back of the rack and pulls the broken drive out of its slot. The lid stays on. The "
                   "server stays in the rack, and stays on. The counter of time switched off still reads zero.",
            standard="The technician goes to the rear, releases the card's cover and slides out the failed drive's carrier. The lid "
                     "is never opened and the server never leaves its rails. The host is up throughout.",
            expert="Rear-access removal of the failed M.2 carrier, host up, lid on."), _off()),
        act_step(L, ACT_PHASE, "New drive in", 60, ["boss"], RUNNING_W, 30, dict(
            novice="A new drive goes in the same slot. The card notices it straight away.",
            standard="The replacement drive goes into the same carrier and the card detects it without a restart.",
            expert="Replacement hot-added and detected."), _off()),
        act_step(L, ACT_PHASE, "Mirror copied again", 900, ["boss"], RUNNING_W + 5, 30, dict(
            novice="In the background the good drive copies itself onto the new one. After a while there are two copies again, and "
                   "the repair is over. The server was never off.",
            standard="The card copies the surviving drive onto the new one in the background. When it finishes there are two copies "
                     "again. Time switched off, from first alert to last block: zero seconds.",
            expert="Background resync to a full mirror. Host-off time: 0 s."), _off()),
    ]


def simulate() -> list[PowerOnState]:
    """The shared power-on and then the repair, on one clock."""
    return stamp([*poweron(L, C), *_act()])
