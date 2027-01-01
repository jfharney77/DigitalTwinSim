"""What the DHCP snooping twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story: computers that ask for an address in the morning, and how many of them the box from home answers.
COMPUTERS = 40
FIRST = 26

_SONIC = ("Dell, PowerSwitch SONiC: Dynamic Host Configuration Protocol Snooping",
          "https://www.dell.com/support/kbdoc/en-us/000218723/dell-networking-sonic-dynamic-host-configuration-protocol-dhcp-snooping")
_FORUM = ("Dell community, DHCP Snooping on OS10", "https://www.dell.com/community/Networking-General/DHCP-Snooping-on-OS10/td-p/8399499")
_GUIDE = ("OS10 User Guide, Release 10.5.0, page 206, at a manuals site", "https://www.manualowl.com/m/Dell/PowerSwitch-S4112F-ON/Manual/591950?page=206")

FACTS = [
    from_dell("\"The system drops any DHCP-server-to-client messages that it receives on untrusted interfaces.\" Computers go on untrusted ports and DHCP servers on trusted ones.", *_SONIC, "2027-01-01"),
    from_dell("\"By default, all ports are untrusted.\" The port that leads to the real server has to be marked by hand. The function is turned on for the switch and for each virtual network (VLAN).",
              *_SONIC, "2027-01-01"),
    from_dell("It also compares the sender of a request with the address written inside it. That check is on from the start and can be turned off, for example where a router passes requests on.",
              *_SONIC, "2027-01-01"),
    from_dell("The switch keeps a list of which address belongs to which computer on which port. Entries can also be made by hand.", *_SONIC, "2027-01-01"),
    from_other("In Dell's guide for OS10 the same function is off until somebody turns it on. A DHCP server on an untrusted port is called a rogue server, and its packets are dropped. The list holds at most "
               "4,000 entries, and the management network is left out.", *_GUIDE, "2027-01-01"),
    from_dell("The owner of a pair of S5232F-ON switches turned the function on, and no computer got an address any more. With it off, all was well. The thread ended without a cause.", *_FORUM, "2027-01-01"),
    worked_out("Without the function 26 of 40 computers believe the wrong server, 65%. With it those 26 answers are dropped. If the real server moves to an unmarked port, its 40 answers are dropped "
               "as well, which makes 66."),
    illustrative("40 computers that all ask on the same morning, a small router from home that answers 26 of them and is always the first, and the port numbers 17, 47 and 48. In reality a computer keeps an address "
                 "for a while, so a mistake like the one in the fourth step would show bit by bit. The two customers on the use-case page are made up."),
]

#: What was built differently from product_specs/DellDHCPSnooping.md, and why.
CHANGES = [
    "The spec's question, what was forgotten when nobody gets an address, gives away the step after the signature step and not the signature step itself. The tour asks what the switch can go by instead. "
    "The forgotten port is shown in the next step and in the second use case.",
    "The switch drops answers by their port. Whether it also keeps the requests away from unmarked ports isn't said on the pages read, so the twin lets the box from home hear them and answer.",
    "The cause of the trouble in the forum was still not found, and the chapter for pairs of switches couldn't be read. The twin shows one switch and names the pair as an open point in the options.",
    "Whether the list survives a restart of the switch isn't said on the pages read. The twin says nothing about it.",
]
