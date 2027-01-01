"""What the uplink-failure-detection twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story's row of servers, half of them sending by each switch while both are well. Illustrative.
SERVERS = 40
#: Cables from each switch up to the rest of the network, as in Dell's own example.
WAYS_UP = 2

_READ = "2026-12-30"
_ADVICE = ("Dell, leaf and spine deployment and best practices with OS10, published 20 October 2026",
           "https://www.dell.com/en-us/infohub/articles/dell-networking-layer-3-leaf-spine-deployment-and-best-practices-with-os10-release-10-5-3-0-44")
_GUIDE = ("Dell OS10 User Guide 10.4.3, page 1071 (copy at manualowl.com)",
          "https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591955?page=1071")
_PAIR = ("Dell OS10 User Guide 10.4.3, page 1075 (copy at manualowl.com)",
         "https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591955?page=1075")
_OLD = ("Dell article HOW10716, uplink failure detection on Force10 switches",
        "https://www.dell.com/support/article/how10716")
_TEAM = ("Dell S4820T configuration guide, page 1017 (copy at manualslib.com)",
         "https://www.manualslib.com/manual/1190661/Dell-S4820t.html?page=1017")
_SONIC = ("Dell Enterprise SONiC spec sheet, version 4.4.1",
          "https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/dell-networking-spec-sheet-sonic.pdf")
_BOND = ("Linux kernel documentation, bonding driver", "https://docs.kernel.org/networking/bonding.html")

FACTS = [
    from_dell("\"Dell Technologies recommends enabling UFD, which detects the loss of upstream connectivity.\" UFD is short for Uplink Failure Detection.", *_ADVICE, _READ),
    from_dell("Without it, \"by default the attached hosts continue to send traffic to that leaf without a direct path to the destination\". A leaf is a switch that servers plug into.",
              *_ADVICE, _READ),
    from_dell("Dell's example puts two ways up and the ports to the servers into one group, on each of two switches.", *_ADVICE, _READ),
    from_dell("The two switches can also be joined by cables of their own, and traffic can cross there when one loses its ways up. Dell writes that \"this is not considered a best practice\".",
              *_ADVICE, _READ),
    from_other("By default, when all the ways up in a group are down, all the ways down in it are turned off. When only some are down, a set number of ports can be turned off.", *_GUIDE, _READ),
    from_other("\"You can configure automatic recovery of downstream ports\", so that they come on again when a way up returns.", *_GUIDE, _READ),
    from_other("It also works for two switches that act as a pair, called VLT. There the group holds the links that both switches share.", *_PAIR, _READ),
    from_dell("Dell's older switch system had up to 16 such groups, and none existed as delivered.", *_OLD, _READ),
    from_other("It is meant to go with servers whose two network ports work as a team.", *_TEAM, "2026-12-30"),
    from_dell("The sheet for Dell's other switch system, Enterprise SONiC, doesn't name this function.", *_SONIC, _READ),
    from_other("How a team of two network ports behaves, as Linux does it: \"Only one slave in the bond is active. A different slave becomes active if, and only if, the active slave fails.\" It looks at the state of the link to find out.", *_BOND, "2026-12-31"),
    worked_out("Without the function, a switch with a dead way up cuts off the 20 servers that use it. With it, 40 working ports are turned off and all 40 servers go by the other switch."),
    illustrative("Forty servers, half of them sending by each switch, and the two customers. The two switches here have no cable between them."),
]

#: What was built differently from product_specs/DellUplinkFailureDetection.md, and why.
CHANGES = [
    "Each switch has two ways up and not one, as in Dell's own example. That lets the reader see that losing one of the two turns nothing off.",
    "The sources differ on a partial loss. The twin follows the newer system, OS10, as delivered: nothing is turned off until all the ways up in the group are gone.",
    "The spec says that without the function the servers could at least still reach each other in the fourth step. With two switches that share no cable that is only true within each switch, "
    "so the map shows how many other servers each one can reach: 19 and not 39.",
    "The spec asks whether a joined pair of switches still needs the function. Dell's article from October 2026 recommends it and calls the cable between the two switches not a best practice for this.",
    "How long the switch waits before it turns the ports off was not found, so the twin says nothing about a way up that comes and goes.",
]
