"""What the iDRAC shared network port twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The rack in the story, its switches, and the servers that are switched off at night.
SERVERS = 20
SWITCH_PORTS = 48
SECOND_SWITCH_PORTS = 24
OFF_AT_NIGHT = 5

_NINE = ("Dell support, How to configure iDRAC9 and Lifecycle Controller network settings", "https://www.dell.com/support/kbdoc/en-us/000177212/idrac-user-guide")
_TEN = ("Dell support, Set up the iDRAC10 IP address and login to iDRAC10", "https://www.dell.com/support/kbdoc/en-us/000374138")
_SAME_LAN = ("Dell support, host operating system can't reach the iDRAC over a shared LOM", "https://www.dell.com/support/kbdoc/en-us/000139059")
_ASLEEP = ("Dell support, PowerEdge C6520 and C6620, iDRAC9 connectivity lost to shared LOM after server powered off",
           "https://www.dell.com/support/kbdoc/en-za/000215514/poweredge-c6520-c6620-&")
_LICENCE = ("Dell EMC iDRAC8 and iDRAC9 feature comparison", "https://dl.dell.com/manuals/common/dell-emc-idrac8-9-feature-comparison.pdf")
_STEP_IN = ("Dell support, XR4510C, iDRAC failed path does not fail over to remaining available LOM ports",
            "https://www.dell.com/support/kbdoc/ro-ro/000208220/dell-apex-cloud-platform-for-microsoft-azure")

FACTS = [
    from_dell("The setting is called NIC Selection. \"Dedicated\" is the iDRAC's own socket, which \"is not shared with the host operating system\". LOM1 to LOM4 are the server's own.", *_NINE, "2026-12-30"),
    from_dell("On the newest servers with iDRAC10, Dedicated is the default. A shared socket is still there, if one was ordered. If it isn't connected, the iDRAC uses its own.", *_TEN, "2026-12-30"),
    from_dell("Another of the server's sockets can be named to step in: \"If a network fails, the traffic is routed through the failover network.\" With Dedicated this can't be set.", *_NINE, "2026-12-30"),
    from_dell("Stepping in should be tried out. On the XR4510C it once failed until a newer firmware came.", *_STEP_IN, "2026-12-30"),
    from_dell("Over a shared socket a server can't reach its own iDRAC if both are in the same VLAN, a VLAN being a separate network on the same cable. The switch sends nothing back out of the socket it came in by. "
              "Dell recommends a VLAN for each.", *_SAME_LAN, "2026-12-30"),
    from_dell("On the C6520 and C6620 a shared socket slows down to 10 or 100 megabits when the server is switched off. If the switch can't go that slow, \"the iDRAC drops network connectivity\". Dell calls this "
              "\"Working as Designed\" and names the iDRAC's own socket as a way out.", *_ASLEEP, "2026-12-30"),
    from_dell("On iDRAC8 and iDRAC9 neither way needs a dearer licence. Dell's table ticks the iDRAC's own socket, the shared one and VLANs from the Basic licence up, except that blade servers have no shared one.", *_LICENCE, "2026-12-30"),
    worked_out("20 servers with two cables each take 40 ports, and with one cable each 20. That is 20 ports and 20 cables less, and 20 of a switch's 48 ports are nearly half of it."),
    worked_out("With one cable for both, whatever cuts the server off cuts its iDRAC off too. With a cable of its own in the same switch, a fault of the cable no longer does that, but a fault of the switch still does."),
    illustrative("The rack of 20 servers with one network cable each, the switches with 48 and 24 ports, the five servers off at night, the wrong setting, and the two customers."),
]

#: What was built differently from product_specs/DellIDRACSharedPort.md, and why.
CHANGES = [
    "The spec said without a source that the iDRAC's own socket is the usual setting. Dell's page on iDRAC10 says that it is the default, and that sharing is still possible with a socket ordered for it.",
    "The houses with one or two doors became two rows of squares, servers above and their iDRACs below, so that all twenty can be followed.",
    "In the first step both cables of a server end in the same switch. The try-it panel shows that this alone doesn't help against a fault of the switch, which the spec left open.",
    "The tour's question asks about a fault of the switch, not of the cable, so that the next step answers it.",
    "Whether step in also helps when the server is off, and whether other models than the C6520 and C6620 fall silent at night, wasn't found. The page names only those two.",
    "Dell's licence table came from a stored copy of 26 December 2026, and covers iDRAC8 and iDRAC9 only.",
]
