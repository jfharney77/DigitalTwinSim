"""What the breakout cable twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: One thick end, four thin ones.
ENDS = 4
PORT_GBPS = 100
END_GBPS = PORT_GBPS // ENDS
SWITCHES = 2
POSSIBLE = ENDS * SWITCHES

#: Dell's US prices, in dollars.
COPPER_PRICE = 459.00
OPTICAL_PRICE = 1407.60

_COPPER = ("Dell US shop, 470-ABQF, 2 m copper breakout cable", "https://www.dell.com/en-us/shop/p/APD/470-ABQF/")
_OPTICAL = ("Dell US shop, 470-ACIJ, 10 m optical breakout cable", "https://www.dell.com/en-us/shop/p/APD/470-ACIJ/")
_THREE = ("Dell Ireland shop, 470-ABQB, 3 m copper breakout cable",
          "https://www.dell.com/en-ie/shop/dell-networking-cable-100gbe-qsfp28-to-4xsfp28-passive-direct-attach-breakout-cable-3-meter/apd/470-abqb/wifi-and-networking")
_SPLIT = ("Dell support article 000218535, breakout ports in SONiC", "https://www.dell.com/support/kbdoc/en-in/000218535/c&")
_BOND = ("Linux kernel documentation, bonding driver", "https://docs.kernel.org/networking/bonding.html")

FACTS = [
    from_dell("\"100GbE QSFP28 to 4xSFP28 Passive Direct Attach Breakout Cable - 2 Meter\", $459.00. QSFP28 is the thick plug, SFP28 the thin ones.", *_COPPER, "2026-12-30"),
    from_dell("It is listed for the S5212F-ON, S5224F-ON, S5448F-ON, Z9264F-ON, Z9432F-ON and Z9864F-ON switches, among others.", *_COPPER, "2026-12-30"),
    from_dell("With optics built in it is 10 metres long and costs $1,407.60.", *_OPTICAL, "2026-12-30"),
    from_dell("The copper cable is also sold with 3 metres.", *_THREE, "2026-12-30"),
    from_dell("The switch must be told to split the port, for example as 4x25G. \"All breakout interfaces must have the same speed.\" Each part gets a name of its own, such as "
              "Eth1/2/1.", *_SPLIT, "2026-12-30"),
    from_dell("Not every switch can split a port. The article names eight, among them the S5212F-ON, S5224F-ON and S5248F-ON.", *_SPLIT, "2026-12-30"),
    worked_out("Four times 25 is 100, so no speed is lost or shared. The copper cable comes to $114.75 for each server, the optical one to $351.90."),
    worked_out("The plugs are fixed to the wires at both ends, so one damaged wire means a new cable, and the thick plug has to come out for that: four links. It follows from "
               "how the cable is made; no Dell page says it."),
    from_other("Linux, for one, can join two network sockets into one. In the simplest way one is in use, and the other takes over if it fails.", *_BOND, "2026-12-31"),
    illustrative("Four servers, two switches, the damaged wire at server 2, and the two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellBreakoutCable100To25.md, and why.
CHANGES = [
    "The servers stand in the middle of the map with a switch on either side, and not below one switch, so that both cables can be followed without crossing.",
    "The hands over the plugs became a count of servers that are off although nothing was wrong with them.",
    "The spec's 128 links from a switch with 32 ports were left out. Whether every port of a switch may be split depends on the model and wasn't found on a page.",
    "A copper cable of 5 metres was left out, because only its title had been seen. The one of 3 metres was read in Dell's Irish shop.",
    "Whether splitting a port interrupts what runs on it, and whether longer copper needs error correction switched on, stay open. Dell's pages don't say.",
]
