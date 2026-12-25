"""The R740 from AC to a running system, then a boot drive fails under the lid.

The ledger has the same four rows as the R750 twin's. Here all four have a number,
and the last is not typed: it is this machine's own power-on, taken from the trace.
"""

from __future__ import annotations

from twinkit.poweredge import act_step, ledger, poweron, poweron_seconds, stamp

from .leveling import L
from .machine import C
from .models import PowerOnState

ACT_PHASE = "service"
ACT_TITLE = "A boot drive fails"
INTRO = L(
    novice="Watch the server start. Then one of the two small drives that hold the operating system breaks. The server keeps going, "
           "but the broken drive is under the lid, so somebody has to switch it off to change it. The ledger counts the minutes.",
    standard="The R740 starts the way every PowerEdge does. Then one of its two boot drives fails, and because the card is under the "
             "lid, the ledger fills with the time the server has to be off.",
    expert="AC to OS, then a failed M.2 on an internal BOSS card. The ledger counts host-off seconds.")

RUNNING_W = C.watts[-1]
SHUT_DOWN_S, LID_S, SWAP_S = 240, 360, 240      # typical times for one technician


def _off(shut_down: int = 0, lid: int = 0, swap: int = 0, power_on: int = 0):
    return ledger("Time the server was switched off", "s", [
        ("Shutting down", shut_down), ("Lid off, card out", lid), ("New drive in, lid on", swap), ("Powering on again", power_on)],
        "Server off for", "illustrative")


def _act() -> list:
    again = poweron_seconds(C)
    return [
        act_step(L, ACT_PHASE, "One boot drive fails", 30, ["boss", "idrac"], RUNNING_W, 30, dict(
            novice="One of the two small start-up drives stops working. The other holds the same copy, so the server carries on and "
                   "the helper computer sends a warning. So far nobody has lost anything.",
            standard="One M.2 drive in the boot mirror fails. The card serves the operating system from the other copy and iDRAC "
                     "raises an alert. The host is still up, with one copy left.",
            expert="M.2 fault in the BOSS mirror; served from the survivor."), _off()),
        act_step(L, ACT_PHASE, "Shut down to reach it", SHUT_DOWN_S, ["cpu1", "cpu2", "psu-outer", "psu-inner"], 15, 0, dict(
            novice="The broken part is inside, on a card, and it cannot be pulled out while the power is on. So the work on this "
                   "server has to be moved or stopped, and the server is switched off. The clock of lost time starts.",
            standard="The card's drives are not hot-plug, so the workloads are moved off and the operating system is shut down. From "
                     "here the server is doing nothing for anybody.",
            expert="Cold-swap part: drain, clean shutdown, standby only."), _off(SHUT_DOWN_S)),
        act_step(L, ACT_PHASE, "Lid off, card out", LID_S, ["boss", "riser2"], 0, 0, dict(
            novice="The cords come out, the server slides forward on its rails, the lid comes off, and the card is lifted out from "
                   "among the others. This is the longest part, and it is all hands.",
            standard="Cords out, server forward on its rails, lid off, riser out, card out. Dell's own procedure starts with "
                     "disconnecting the power. This is the largest line in the ledger.",
            expert="AC removed, chassis racked out, lid and riser off, card out."), _off(SHUT_DOWN_S, LID_S)),
        act_step(L, ACT_PHASE, "New drive in, lid on", SWAP_S, ["boss", "riser2"], 0, 0, dict(
            novice="A new small drive is screwed onto the card, and everything goes back in the opposite order.",
            standard="The new M.2 drive goes on the card, the card into its riser, and the lid, rails and cords go back.",
            expert="M.2 replaced; reassembly in reverse."), _off(SHUT_DOWN_S, LID_S, SWAP_S)),
        act_step(L, ACT_PHASE, "The whole power-on again", again, ["cpu1", "cpu2", "dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"], 235, 45, dict(
            novice=f"The server has to do everything it did the first time: wake the helper, spin the fans, tune the memory, load the "
                   f"system. That is another {again} seconds, just because a small part was changed.",
            standard=f"The full start runs again, memory training included: {again} seconds, the same as the first time, because nothing "
                     "about a boot-drive swap lets the server skip it.",
            expert=f"Full POST and boot again, {again} s."), _off(SHUT_DOWN_S, LID_S, SWAP_S, again)),
        act_step(L, ACT_PHASE, "Mirror copied again", 900, ["boss"], RUNNING_W + 5, 30, dict(
            novice="The server is working again. In the background the good drive copies itself onto the new one, and there are two "
                   "copies once more. The total stays on the ledger.",
            standard="The host is up and the card copies the surviving drive onto the new one in the background. The time already lost "
                     "stays on the ledger.",
            expert="Host up; background resync."), _off(SHUT_DOWN_S, LID_S, SWAP_S, again)),
    ]


def simulate() -> list[PowerOnState]:
    return stamp([*poweron(L, C), *_act()])
