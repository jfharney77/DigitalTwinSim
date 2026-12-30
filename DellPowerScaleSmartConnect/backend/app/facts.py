"""What the SmartConnect twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's own example: four nodes with 150 callers each.
NODES = 4
CALLERS_EACH = 150
CALLERS = NODES * CALLERS_EACH

#: Dell's rule of thumb for that example: nodes times one less, shared out over the nodes.
ADDRESSES_EACH = NODES - 1

#: Invented for the story: one caller in ten is writing to a file from Windows.
WINDOWS_ONE_IN = 10

_PAPER = ("Dell Info Hub, PowerScale network design considerations", "https://www.dell.com/en-us/infohub/articles/dell-powerscale-network-design-considerations")
_POLICY = ("Dell support article 000008416, SmartConnect connection policies",
           "https://www.dell.com/support/kbdoc/en-lt/000008416/onefs-how-smartconnect-connection-policies-distribute-client-connections?lang=en")
_HOME = ("Dell support article 000242347, SmartConnect with a manual rebalance policy",
         "https://www.dell.com/support/kbdoc/en-au/000242347/node-aggregate-link-down-with-smart-connect-manual-environment")

FACTS = [
    from_dell("SmartConnect answers the question for the cluster's name itself and returns the address of one of the nodes. (This page was read in a stored copy from 28 December.)", *_PAPER, "2026-12-29"),
    from_dell("Addresses can be fixed or movable. A fixed one stays with its node, and if the node fails its callers have to ask again. A movable one goes to a node that still works.",
              *_PAPER, "2026-12-29"),
    from_dell("Dell's example: four nodes with 150 callers each. With one address to a node, a failure leaves one node with 300 callers and the other two with 150. With three to a node, each of the three "
              "that are left has about 200.", *_PAPER, "2026-12-29"),
    from_dell("The number in the example is the number of nodes times one less, so 12. Dell says that it illustrates the point and is not a rule for every cluster.", *_PAPER, "2026-12-29"),
    from_dell("When an address moves, a Windows file session (SMB) ends and a new one starts. Reading is mostly unharmed, writing can be. Dell's SMB3 Continuous Availability works only with fixed "
              "addresses.", *_PAPER, "2026-12-29"),
    from_dell("For fixed pools Dell advises that a computer should not keep the answer to a name at all (a time to live of zero). Some programs ask once and keep the address anyway.", *_PAPER, "2026-12-29"),
    from_dell("Four ways to choose a node for the next caller: in turn, by number of connections, by network traffic, by processor use. In turn is the default. It does not move anyone who is already "
              "connected.", *_POLICY, "2026-12-29"),
    from_dell("Whether movable addresses go home is a setting. If it is \"manual\", they stay where they went until someone gives the command.", *_HOME, "2026-12-29"),
    worked_out("600 callers over 12 addresses are 50 each. If a node fails, three groups of 50 move, and 150 and 50 make 200. With one address to a node it is 150 and 150, so 300."),
    illustrative("One caller in ten is writing to a file from Windows, so 15 of the 150 on a node. The callers are taken to be spread perfectly evenly, and the pool is set to send addresses home by itself."),
    illustrative("The three customers on the use-case page. How many seconds pass before an address has moved was not found, so no time is given."),
]

#: What was built differently from product_specs/DellPowerScaleSmartConnect.md, and why.
CHANGES = [
    "The spec's house with doors is drawn as four nodes, and the numbers of the addresses are written on each. Blocks can't slide across this map, so an address that has moved shows up as a yellow "
    "square on its new node.",
    "The second, smaller house for comparison is left out. The first two steps of the act and the panel under the map do that job.",
    "The spec did not know whether addresses go home by themselves. A support article of Dell's shows that this is a setting. The last step now says that this pool is set to do it.",
    "The panel under the map also lets a second node fail and lets the addresses be fixed. In that case a fifth row counts the callers who are left waiting.",
    "No picture is shown. This is software, and no picture of it was found.",
]
