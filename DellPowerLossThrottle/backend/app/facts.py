"""What the power-loss throttle twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The example: a server that wants more than one of its two supplies can give.
WANTS_W = 1000
SUPPLY_W = 800
#: The firmware of Dell's iDRAC10 that takes the alarm back.
FIXED = "1.10.17.00"

_BUG = ("Dell article 000247062, 17Gen performance throttle post PSU cable removal in iDRAC10",
        "https://www.dell.com/support/kbdoc/en-pr/000247062/observed-performance-degraded-post-psu-cable-removal-in-idrac10")
_PAPER = ("Dell, Full Redundancy vs. Fault Tolerance Redundancy for PowerEdge Server PSUs",
          "https://www.delltechnologies.com/asset/en-us/products/servers/industry-market/direct-from-development-full-redundancy-vs-fault-tolerance-redundancy-for-poweredge-server-psus.pdf")
_POLICY = ("Dell article 000202926, PowerEdge power settings", "https://www.dell.com/support/kbdoc/en-us/000202926/poweredge-power-settings")
_AMD = ("Dell article 000204424, AMD platforms do not support Fault Tolerant Redundancy", "https://www.dell.com/support/kbdoc/000204424/amd-platform-not-support-fault-tolerant-r")

FACTS = [
    from_dell("On PowerEdge servers of the 17th generation, removing a power supply raises an alert that slows the processors. Dell calls that expected.", *_BUG, "2027-01-01"),
    from_dell("With earlier firmware the alert stayed after the supply was back, and the processors stayed slow. The stated cause: \"iDRAC10 firmware is not clearing the SMB alert.\"", *_BUG, "2027-01-01"),
    from_dell("It happens with two supplies and the policy A/B Grid Redundant. Fixed in iDRAC10 1.10.17.00. Until then, take the server off the mains once, or do the same by command, a virtual AC cycle.", *_BUG, "2027-01-01"),
    from_dell("Named servers: R570, R670, R770, R6715, R6725, R7715, R7725 and R7725xd. Article last changed on May 22, 2026.", *_BUG, "2027-01-01"),
    from_dell("With smaller supplies a server runs at full speed on both. After one is lost, it \"may dynamically reduce system performance\" to stay within what the healthy one can give.", *_PAPER, "2027-01-01"),
    from_dell("Supplies so large that one is enough keep full speed after a loss. Dell's planning tool marks them green, and the smaller ones white.", *_PAPER, "2027-01-01"),
    from_dell("With the policy A/B Grid Redundant the supplies form two groups, and the server stays up if one group fails.", *_POLICY, "2027-01-01"),
    from_dell("For servers with AMD processors Dell advises the green size, because they don't support the other way.", *_AMD, "2027-01-01"),
    illustrative("A server that wants 1,000 W, with two supplies of 800 W. The brake takes exactly what is missing, and the work done falls by the same share. How hard the real brake grips was not stated."),
    illustrative("The two lights on the supplies are taken to show only whether each supply has power. What iDRAC shows about the brake was not stated on the pages read."),
    worked_out("One supply of 800 W is 200 short of 1,000, so a fifth is held back. A month of that is 144 kWh that the server would have turned into work."),
    worked_out("That supplies large enough for everything need no brake follows from Dell's paper. Whether the earlier firmware also left such a server slow isn't said, and the menu assumes that it didn't."),
]

#: What was built differently from product_specs/DellPowerLossThrottle.md, and why.
CHANGES = [
    "The cord that is pulled is B, where the spec pulled A, so that the alarm stands directly below the supply that raises it. The figures are the same.",
    "The page doesn't say that iDRAC reports the server as redundant and well. Dell's article doesn't say what iDRAC shows, so the page speaks of the two lights only, as an assumption.",
    "Whether the brake also comes on with supplies that are large enough is answered by Dell's paper: full speed is kept. Whether the bug shows there is still open.",
    "Dell's article names AMD servers among those affected, while another article says AMD servers don't support supplies that are too small alone. The example is meant to be an Intel server such as the R770.",
]
