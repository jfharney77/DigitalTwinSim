"""The R650 from AC to a running system, then its three card slots are spent.

The ledger always adds to three. The RAID row stays at zero in the machine as built; the
last step shows the same cards with an ordinary RAID card in a slot, and one of them no
longer fits.
"""

from __future__ import annotations

from twinkit.poweredge import act_step, ledger, poweron, stamp

from .leveling import L
from .machine import SLOTS, C
from .models import PowerOnState

ACT_PHASE = "slots"
ACT_TITLE = "Spend three card slots"
INTRO = L(
    novice="Watch the server start. Then spend its three places for add-in cards, one at a time, and see which part of the server does not need one.",
    standard="The R650 starts, and then its three PCIe slots are spent one card at a time. The ledger always adds to three; the row to watch is the RAID "
             "controller's.",
    expert="AC to OS, then a three-slot budget. The RAID row stays at zero.")

RUNNING_W = C.watts[-1]
WANTED = 3                      # the cards this buyer has: two network, one Fibre Channel


def _slots(raid: int = 0, network: int = 0, fc: int = 0):
    return ledger("The three card slots", "slots", [
        ("RAID controller", raid), ("100 GbE network cards", network), ("Fibre Channel card", fc), ("Free", SLOTS - raid - network - fc)],
        "Slots in the server", "arithmetic")


def _act() -> list:
    return [
        act_step(L, ACT_PHASE, "Three slots, all free", 45, ["riser2", "riser3"], RUNNING_W, 30, dict(
            novice="At the back of the server are three places for add-in cards. That is all a server this thin has room for. The owner has three cards to put "
                   "in: two for the network and one for the storage network.",
            standard=f"The risers offer {SLOTS} Gen4 slots. This buyer has {WANTED} cards: two 100 GbE adapters and a Fibre Channel adapter. There is no room "
                     "for a fourth.",
            expert=f"{SLOTS} Gen4 slots, {WANTED} cards wanted."), _slots()),
        act_step(L, ACT_PHASE, "RAID takes none of them", 60, ["perc", "backplane"], RUNNING_W, 30, dict(
            novice="The drives still need looking after, and the card that does that would normally be the fourth. But here it is at the front, bolted next to the "
                   "drives and plugged straight into their board. The count of free places does not change.",
            standard="The RAID controller is mounted at the front and plugs into the backplane. A cable carries it to the processor. It protects every front "
                     "drive and the count of free slots stays at three.",
            expert="fPERC on the backplane, cabled PCIe: free count unchanged."), _slots()),
        act_step(L, ACT_PHASE, "Two network cards go in", 60, ["riser2", "ocp"], RUNNING_W + 40, 34, dict(
            novice="The two fast network cards go in, each connected to a different switch, so one switch can fail. One place is left.",
            standard="Two 100 GbE adapters take two slots, each cabled to its own switch. One slot is left.",
            expert="2 × 100 GbE, two fabrics. One slot left."), _slots(network=2)),
        act_step(L, ACT_PHASE, "The last slot is used", 45, ["riser3"], RUNNING_W + 52, 36, dict(
            novice="The storage network card takes the last place. Everything the owner wanted is in, and the drives are protected too.",
            standard="The Fibre Channel adapter takes the third slot. All three wanted cards are in and the front drives have hardware RAID.",
            expert="FC HBA in slot 3. Three cards plus RAID."), _slots(network=2, fc=1)),
        act_step(L, ACT_PHASE, "If RAID had needed a slot", 45, ["riser2", "riser3", "perc"], RUNNING_W + 40, 34, dict(
            novice="Now imagine the old way, with the drive card at the back like any other. It takes one place, the network cards take two, and the storage "
                   "network card has nowhere to go. The count is still three. It is just that one of them would have been spent on something that did not have "
                   "to be there.",
            standard="The same cards with a conventional RAID card in a riser: RAID takes one slot, the network takes two, and the Fibre Channel adapter stays in "
                     "its box. The total never changes. Only what it was spent on does.",
            expert="Counterfactual: slot-mounted RAID displaces the HBA."), _slots(raid=1, network=2)),
    ]


def simulate() -> list[PowerOnState]:
    return stamp([*poweron(L, C), *_act()])
