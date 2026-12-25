"""The R640 from AC to a running system, then a rack is planned with it.

Two sums, both arithmetic from published counts: rack units and card slots for forty
processors. The 1U server wins the first by half and loses the second by five eighths.
"""

from __future__ import annotations

from twinkit.poweredge import act_step, ledger, poweron, stamp

from .leveling import L
from .machine import PROCESSORS, SLOTS_1U, SLOTS_2U, C
from .models import PowerOnState

ACT_PHASE = "rack"
ACT_TITLE = "House forty processors"
INTRO = L(
    novice="Watch one R640 start. Then plan a rack: forty processors have to go somewhere. Count the shelves this thin server saves, and then count what "
           "had to be left out to make it thin.",
    standard="One R640 starts. Then a rack is planned for forty processors, in 1U and in 2U servers, and the ledger keeps two sums: rack units, then "
             "card slots.",
    expert="AC to OS, then 40 sockets in 1U against 2U: rack units and slots.")

SERVERS = PROCESSORS // C.sockets
RUNNING_W = C.watts[-1]


def rack_units():
    return ledger("Rack space for 40 processors", "U", [(f"{SERVERS} × R640, 1U each", SERVERS * C.units), ("Left empty", SERVERS * (2 - C.units))],
                  f"What {SERVERS} 2U servers would take", "arithmetic")


def card_slots():
    return ledger("Card slots for 40 processors", "slots", [
        (f"{SERVERS} × R640, {SLOTS_1U} each", SERVERS * SLOTS_1U), ("Given up for the height", SERVERS * (SLOTS_2U - SLOTS_1U))],
        f"What {SERVERS} R740s would offer", "arithmetic")


def _act() -> list:
    rack, slots = rack_units(), card_slots()
    return [
        act_step(L, ACT_PHASE, "Half the rack stays empty", 60, ["cpu1", "cpu2", "dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"], RUNNING_W, 30, dict(
            novice=f"Forty processors, two in each server, makes {SERVERS} servers. Each is one shelf tall, so they fill {SERVERS} shelves. The taller R740 "
                   f"holds the same two processors and would need {SERVERS * 2}. Half the space is still free.",
            standard=f"{SERVERS} servers hold the forty processors in {SERVERS}U. The 2U R740 has the same two sockets and the same 24 memory slots, and "
                     f"would need {SERVERS * 2}U. For work that is only processors and memory, the height bought nothing.",
            expert=f"{SERVERS}U against {SERVERS * 2}U for the same sockets and DIMMs."), rack),
        act_step(L, ACT_PHASE, "Count the card slots", 60, ["riser1", "rear-drives", "ndc"], RUNNING_W, 30, dict(
            novice=f"Now count the places for add-in cards. This thin server has {SLOTS_1U} at most; the taller one has {SLOTS_2U}. Over the whole rack "
                   f"that is {SERVERS * SLOTS_1U} places instead of {SERVERS * SLOTS_2U}. A hundred places for cards are what the empty shelves cost.",
            standard=f"The R640 takes up to {SLOTS_1U} cards and the R740 up to {SLOTS_2U}. Across the rack that is {SERVERS * SLOTS_1U} slots against "
                     f"{SERVERS * SLOTS_2U}. The rear of a 1U chassis has to hold the supplies, the network and the slots in one layer.",
            expert=f"{SERVERS * SLOTS_1U} slots against {SERVERS * SLOTS_2U}; a single-layer rear."), slots),
        act_step(L, ACT_PHASE, "Full load through a thin box", 180, [f"fan-{i}" for i in range(8)] + ["shroud", "cpu1", "cpu2"], 560, 72, dict(
            novice="Give one of them real work. The fans in a thin server are small, and a small fan has to spin much faster to move the same air. That is why "
                   "there are eight of them and why a room of thin servers is so loud.",
            standard="Under load the eight fans have to push the air for two processors through half the opening. Small fans do that by spinning faster, which "
                     "costs more power and much more noise than the R740's six larger ones.",
            expert="Smaller rotors, higher rpm: worse fan power and acoustics per CFM than 2U."), rack),
    ]


def simulate() -> list[PowerOnState]:
    return stamp([*poweron(L, C), *_act()])
