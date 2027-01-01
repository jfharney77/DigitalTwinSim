"""A branch office for which sharing is right, and a hall for which it isn't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("branch-office", "Two servers behind a shop", "A shop has two servers in a back room and a small switch with every socket taken.",
         ["Two more cables would mean a larger switch. With sharing, both iDRACs are reachable without buying anything, and on most days that is all anyone wants from them.",
          "The shop should know what it gives up. If the switch or the cable fails, head office sees neither the servers nor their iDRACs. But there is a person in the shop who can walk to the back room and look, so the loss is small.",
          "Each server has a second network socket anyway. If a cable is ever free, it should go to the shop's other network box, and the iDRAC should be told to change over to it."],
         [item("socket", "shared", 2, "No free sockets on the switch."), item("switches", "same-switch", 1, "There is only one."), item("stepping-in", "none-named", 2, "Until there is a second cable."),
          item("vlan", "own-lan", 2, "Dell recommends it."), item("energy", "slow-ports", 1, "An ordinary copper switch can do that.")],
         [("Switch ports saved", "2"), ("When the switch fails", "somebody walks to the back room")]),
    case("unstaffed-hall", "A hall without people", "A hosting firm has racks of twenty servers in a hall two hours away.",
         ["Nobody is there. An iDRAC that doesn't answer means a drive of two hours, and that costs more than cables do. So each iDRAC gets its own cable, and all of these end in a second switch with a line of its own.",
          "It takes 40 ports a rack and not 20, and a small switch. In return, a wrong setting on the large switch can be put right from the desk, because the iDRACs still answer.",
          "Their own cables in the large switch would look just as tidy and would not help on that morning. The firm should test it once: switch the large switch off on a quiet day, and see whether the iDRACs answer."],
         [item("socket", "own", 20, "One cable for each."), item("switches", "second", 1, "24 ports are enough for a rack."), item("switches", "other-road", 1, "Otherwise the next box is the shared door."),
          item("vlan", "own-lan", 20, "Kept apart from the customers."), item("energy", "own-again", 20, "Servers here are often switched off.")],
         [("Ports for each rack", "40, on two switches"), ("When the large switch fails", "20 of 20 iDRACs answer")]),
]
