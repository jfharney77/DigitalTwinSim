"""What the storm-control twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story: ten ports with ten honest questions a second each, and a storm at one of them. Illustrative.
PORTS = 10
QUESTIONS = 10
STORM = 1_000_000
#: The number in Dell's own example.
EXAMPLE_LIMIT = 1000
#: How many calls a second the devices can listen to before an answer gets lost. Illustrative.
BEARABLE = 50_000

_READ = "2026-12-30"
_GUIDE = ("Dell OS10 User Guide 10.4.3, page 983 (copy at manualowl.com)",
          "https://www.manualowl.com/m/Dell/PowerSwitch-S5212F-ON/Manual/592172?page=983")
_NSERIES = ("Dell article 000136869, storm control on N series switches, changed 30 April 2025",
            "https://www.dell.com/support/kbdoc/ro-md/000136869/how-to-configure-storm-control-on-dell-emc-networking-n-series-switch?lang=en")
_RULE = ("Security rule for Dell OS10 switches, from the DISA guide, at tenable.com",
         "https://www.tenable.com/audits/items/DISA_STIG_Dell_OS10_Switch_Layer_2_Switch_v1r1.audit:4b7732185de24bf15ce43b6c83bce7e0")
_LOOP = ("Wikipedia, Switching loop", "https://en.wikipedia.org/wiki/Bridge_loop")
_SMALL = ("Cisco community, Will spanning tree function with unmanaged switches",
          "https://community.cisco.com/t5/switching/will-spanning-tree-funcion-with-unmanaged-switches/m-p/2198371")

FACTS = [
    from_other("On Dell's OS10 it is made to \"control unknown unicast, multicast, and broadcast traffic\", each by a number of packets a second at a port.", *_GUIDE, _READ),
    from_other("At fixed intervals the switch compares the rate with the number that was set, and drops what is above it.", *_GUIDE, _READ),
    from_other("\"By default, storm control is disabled on all interfaces.\"", *_GUIDE, _READ),
    from_other("The guide's own example is 1,000 broadcasts a second at one port. It gives no advice on the right number.", *_GUIDE, _READ),
    from_other("An American government security rule for OS10 switches wants it on every port that leads to a device. It says that the switch counts over one second, and its example is 1,000 as well.", *_RULE, _READ),
    from_dell("On Dell's N series the number can also be a share of the port's speed. The switch can turn the port off altogether, or send a report. It looks once a second.", *_NSERIES, _READ),
    from_other("A loop comes about when two ports of the same switch are joined to each other, among other ways. The switch then sends the same call out again and again, and nothing in the call ever makes it stop.", *_LOOP, "2026-12-31"),
    from_other("Another function, spanning tree, lets switches agree on a network without loops, though the cables form one.", *_LOOP, "2026-12-31"),
    from_other("In Cisco's forum a network engineer writes that a simple switch may know no spanning tree, and that a loop can form with one that doesn't.", *_SMALL, "2026-12-31"),
    illustrative("The small switch on the desk takes no part in spanning tree, and the large one doesn't see the loop."),
    worked_out("At the port with the storm, 1,000 out of 1,000,010 calls come through, one in a thousand. Of its ten honest ones, that leaves a hundredth of one, so none. The 90 at the other nine ports aren't touched."),
    illustrative("Ten ports with ten honest questions a second each, a storm of a million, and the two customers. Also that devices lose track above 50,000 calls a second. Real ones differ very much, and a small "
                 "one may have trouble with far fewer."),
]

#: What was built differently from product_specs/DellStormControl.md, and why.
CHANGES = [
    "The wrong cable is in a small switch on a desk, with both ends plugged into it. That is how a storm comes in at a single port, as the spec has it. A cable between two ports of the big switch would storm at both.",
    "The spec asks whether the storm keeps itself alive at the level of the limit. With the loop in the desk switch it goes on there at full speed, whatever the big switch drops, until the cable is out. The twin says so.",
    "The spec asks whether a thousand a second is small enough for a small device. No page was found that says so. The panel for your own numbers uses 50,000 as a stand-in and calls it illustrative.",
    "The security rule for OS10 was not in the spec. It settles how long the switch counts, one second, and that the example of 1,000 is a common one.",
]
