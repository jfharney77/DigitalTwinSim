"""What the LACP fallback twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Seconds of silence before the switch opens one port, unless something else is set.
WAIT_SECONDS = 15
#: The room in the story.
SERVERS = 40
SWAPPED = 3
CABLES_EACH = 2

_ARTICLE = ("Dell, OS10: How to Use LACP PortChannel for a PXE Boot Client",
            "https://www.dell.com/support/kbdoc/en-ai/000184053/dell-emc-networking-os10-lacp-link-aggregation-pxe-boot-servers")
_INDIVIDUAL = ("Dell, OS10: How to configure LACP Individual", "https://www.dell.com/support/kbdoc/en-qa/000238082/dell-networking-os10-how-to-configure-lacp-individual")
_CABLING = ("Dell, PowerFlex: ESXi deployments with OS10 switches may fail depending on the switch cabling",
            "https://www.dell.com/support/kbdoc/ar-qa/000189241/powerflex-manager-esx-pna-deployments-with-os10-switches-may-fail-depending-on-the-switch-cabling")
_MANUAL = ("OS10 Enterprise Edition User Guide 10.4.1.0, page 171, at a manuals site", "https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591960?page=171")

FACTS = [
    from_dell("With fallback turned on the switch starts a timer, 15 seconds unless something else is set. If no LACP message has come by then, it makes one port of the group "
              "work by itself.", *_ARTICLE, "2026-12-30"),
    from_dell("The port with the lowest priority number is taken, and between equals the one with the lowest name. With the same name on both switches of a pair, it is the port on "
              "the switch with the lower system MAC address.", *_ARTICLE, "2026-12-30"),
    from_dell("The port is chosen only once. The timer doesn't start again until all the cables of the group have gone down and come up, usually through a cold start of the server.",
              *_ARTICLE, "2026-12-30"),
    from_dell("When LACP messages begin to arrive, the switch goes back to the ordinary rule by itself.", *_ARTICLE, "2026-12-30"),
    from_dell("From OS10 10.5.3.0 there is another function, LACP individual. A port that hears no LACP message works by itself, and this can be more than one port of the group. It "
              "can't be used together with fallback on the same group.", *_INDIVIDUAL, "2026-12-30"),
    from_dell("Dell describes installations that fail for exactly this reason: the server's first network port is on the cable that the switch didn't open. Its advice is to swap the "
              "two cables. The article was last changed on January 9, 2026.", *_CABLING, "2026-12-30"),
    from_other("In a pair of switches fallback has to be set on both. It should be used on an untagged VLAN, because a server starting from the network sends no tag. Adding a port with "
               "a lower priority number to the group makes the switch choose again.", *_MANUAL, "2026-12-30"),
    worked_out("40 servers with two cables each are 80 cables. After 15 seconds 40 ports are open, one for each server, and for 37 servers it is the right one."),
    from_dell("LACP is short for Link Aggregation Control Protocol and PXE for Preboot execution environment, the way a server starts from the network. \"When clients boot in PXE mode, they cannot send LACP PDUs and the switch does not enable the LACP PortChannel.\"",
               "Dell, OS10: How to Use LACP PortChannel for a PXE Boot Client", "https://www.dell.com/support/kbdoc/en-ai/000184053/dell-emc-networking-os10-lacp-link-aggregation-pxe-boot-servers", "2026-12-31"),
    illustrative("40 new servers, three of them with swapped cables, and that a new server goes on asking for 60 seconds. For LACP individual the panel uses the same waiting time, since Dell's "
                 "article names none. The two customers on the use-case page are made up."),
]

#: What was built differently from product_specs/DellLACPFallback.md, and why.
CHANGES = [
    "Dell's own article on failed installations was found. It confirms the wrong cable as a real cause and advises swapping the cables. The twin keeps the spec's way, a better number for the other "
    "port, and names Dell's way beside it.",
    "Whether a new number on a port that is already in the group makes the switch choose again is still not stated on the pages read. The step therefore includes a cold start, which does.",
    "How long a server keeps asking wasn't found for any Dell server. It is a knob in the panel, so the reader can see that less than 15 seconds of patience is too little.",
    "The spec asked whether the older function still has a use. Dell's articles call the newer one an alternative and don't say which to prefer. The twin offers both, and in its panel the newer "
    "one also lets in the servers with swapped cables.",
]
