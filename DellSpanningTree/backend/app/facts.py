"""What the spanning tree twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The example: three switches, each joined to both of the others.
CABLE_GBPS = 100
CABLES = {"AB": ("A", "B"), "BC": ("B", "C"), "AC": ("A", "C")}
TOTAL_GBPS = CABLE_GBPS * len(CABLES)
#: Stand-ins for the addresses printed on the switches at the factory. All priorities are alike, so the lowest of these wins.
NUMBERS = {"A": 20, "B": 40, "C": 30, "old": 10}
DEFAULT_PRIORITY = 32768

_GUIDE = ("Dell EMC spanning tree interoperability reference guide",
          "https://www.dell.com/en-us/infohub/articles/dell-emc-spanning-tree-interoperability-reference-guide-1")
_VLT = ("Dell article 000317735, SmartFabric OS10 spanning tree protocol with VLT",
        "https://www.dell.com/support/kbdoc/en-us/000317735/smartfabric-os10-spanning-tree-protocol-mit-vlt?lang=en")
_ROOT = ("Dell MX9116n SmartFabric OS10 User Guide 10.5.1, page 504, on ManualOwl", "https://www.manualowl.com/m/Dell/MX9116n/Manual/591707?page=504")
_STIG = ("STIG Viewer, Dell OS10 Switch, finding V-269955", "https://stigviewer.com/stigs/dell_os10_switch_layer_2_switch/2024-12-11/finding/V-269955")
_EDGE = ("Dell S6100 Configuration Guide for OS9, page 820, on ManualsLib", "https://www.manualslib.com/manual/1289224/Dell-S6100.html?page=820")

FACTS = [
    from_dell("On OS10 a spanning tree runs unless somebody changes it, in the kind called RPVST+, which builds a tree of its own for each VLAN.", *_VLT, "2027-01-01"),
    from_dell("\"The switch with the lowest bridge ID becomes the root bridge in the network.\" The bridge ID is a priority, 32768 unless set otherwise, followed by the switch's own address.", *_GUIDE, "2027-01-01"),
    from_dell("Every other switch keeps its best path to that head. The ports that are on nobody's path are put in a blocking state.", *_GUIDE, "2027-01-01"),
    from_dell("Spanning tree \"prevents bridge loops and the broadcast storms that result from these loops\".", *_GUIDE, "2027-01-01"),
    from_dell("The first version needs 30 to 50 seconds to answer a change. The rapid one answers within 6 seconds, or in milliseconds when a cable plainly fails.", *_GUIDE, "2027-01-01"),
    from_dell("In Dell's test the switch kept the blocked port ready to take over, and a tree for each VLAN let one port carry VLAN 10 and another VLAN 20.", *_GUIDE, "2027-01-01"),
    from_dell("The command \"show spanning-tree active\" on OS10 prints the head's ID, the switch's own ID and the role and state of each port.", *_GUIDE, "2027-01-01"),
    from_dell("Two switches joined by VLT have no loop between them. Dell still advises a spanning tree for ports outside the pair.", *_VLT, "2027-01-01"),
    from_other("Root guard, set on a port, keeps a switch with a lower number from becoming the head through that port.", *_ROOT, "2027-01-01"),
    from_other("The command is \"spanning-tree guard root\". A guarded port that hears a better number carries no traffic while it lasts. The page doesn't say whether it is on by default.", *_STIG, "2027-01-01"),
    from_other("A port for a computer can be excused from the wait and then starts about 30 seconds sooner. Read for the older OS9.", *_EDGE, "2027-01-01"),
    illustrative("Three switches A, B and C, three cables of 100 Gb/s, and a fourth, old switch. Their addresses are shortened to 20, 40, 30 and 10. The cable to the old switch isn't counted in the 300."),
    worked_out("Three cables are 300 Gb/s. One tree joins three switches with two cables, so 200 are in use and 100 wait. Two trees with different heads use all three, and for each single VLAN it is still two of three."),
    worked_out("In this triangle a question to everybody runs round both ways, and neither copy ever ends. Each new question adds two more, until the cables are full."),
]

#: What was built differently from product_specs/DellSpanningTree.md, and why.
CHANGES = [
    "The steps form one story in time: storm, tree, torn cable, old switch, head chosen by hand, two trees. The spec put the old switch last, after a head had been chosen by hand, and then it could not have won with an ordinary priority.",
    "A step was added in which A gets a lower priority by hand, because that is the remedy for the old switch.",
    "The spec let a single message become two, then four. In a triangle it doesn't multiply: two copies circle for ever, and each new question adds two. The page says that.",
    "That switches with a lower address are often the older ones was from memory, so the page says only that the factory's number decides, whatever the switch's age or speed.",
    "Whether root guard is on by default was not stated on the pages that could be read.",
]
