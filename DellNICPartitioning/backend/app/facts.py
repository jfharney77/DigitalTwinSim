"""What the NIC partitioning twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The port in the story, and the four kinds of traffic on it. Illustrative.
PORT_GBPS = 10
PARTITIONS = 4
#: What each of the three smaller kinds wants, in Gb/s. Illustrative.
SMALL_WANT = 1
#: On an undivided port: how many streams the move opens for each single one of the others. Illustrative.
MOVE_STREAMS = 27
#: Four guaranteed shares have to add to this, in percent.
SHARES_ADD_TO = 100
#: The upper limit that the older card sets by itself, and the one that the story sets at the switch (illustrative).
TIGHT_LIMIT = 25
SWITCH_LIMIT = 50

_X710 = ("Dell article 000202342, Intel X710 NIC partitioning, bandwidth configuration", "https://www.dell.com/support/kbdoc/en-py/000202342/intel-x710?lang=en")
_FAQ = ("Dell, NIC partitioning on the Broadcom 57712-k, frequently asked questions", "https://i.dell.com/sites/csdocuments/Shared-Content_data-Sheets_Documents/en/Broadcom-57712-k-FAQ.pdf")
_VMWARE = ("Dell paper, NIC partitioning and VMware switches on the QLogic BCM57800 family", "https://dl.dell.com/manuals/common/dell-emc-npar-vmware-switch-qlogic-bcm-57800.pdf")
_TEAM = ("Dell article 000179202, a common partition and teaming mistake",
         "https://www.dell.com/support/kbdoc/en-id/000179202/what-is-a-common-network-partition-and-teaming-mode-mistake-that-may-result-in-unexpected-network-issues")
_MX = ("Dell Info Hub, PowerEdge MX platform NPAR", "https://www.dell.com/en-us/infohub/articles/dell-technologies-poweredge-mx-platform-npar")
_ADVANCED = ("Dell Info Hub, Advanced NPAR questions and answers", "https://www.dell.com/en-us/infohub/articles/advanced-npar-faqs")

FACTS = [
    from_dell("One port of the card is divided into several functions, which Dell calls partitions, and the operating system sees each as a network card of its own.", *_X710, "2026-12-30"),
    from_dell("On the Intel X710 each partition has a guaranteed share, the \"guaranteed minimum data transmission bandwidth\". With four partitions each can be 1 to 97%, and together they have to make 100.",
              *_X710, "2027-01-01"),
    from_dell("Its upper limit is \"the maximum transmit bandwidth allocated to the partition\". The upper limits don't have to add to anything. The article was last changed on May 20, 2025.", *_X710, "2027-01-01"),
    from_dell("\"A partition's Relative Bandwidth Weight and Maximum Bandwidth values affect only its send/transmit/outgoing traffic.\" What comes in is left to the switch port at the other end.", *_FAQ, "2027-01-01"),
    from_dell("On that older card the upper limit is 25% for each partition unless somebody changes it. A share that nobody uses goes to the others, as far as their upper limits allow.", *_FAQ, "2027-01-01"),
    from_dell("A second Dell paper, on another family of cards, says it in its table: \"Bandwidth allocation for TX traffic only\". TX is short for what is sent.", *_VMWARE, "2027-01-01"),
    from_dell("Two partitions of one port must not be joined into a team, since both hang on the same cable. Dell doesn't support it.", *_TEAM, "2026-12-30"),
    from_dell("Cables can't be bundled with the switch by LACP while the card is partitioned. The Intel XXV710 and the ConnectX-4 Lx can't be partitioned.", *_MX, "2026-12-30"),
    from_dell("Dell also sells a newer kind, Advanced NPAR, with up to four partitions on a port, on one Broadcom 57504 card for its MX chassis. The page doesn't say which direction is limited.",
              *_ADVANCED, "2027-01-01"),
    worked_out("Four shares of 25% are 2.5 Gb/s each. Three kinds that want 1 Gb/s each leave 7 of the 10 to the move, or 4.5 unused if the move may not pass 2.5. A move at 2.5 Gb/s takes 3.6 times as long as one at 9."),
    illustrative("A port of 10 Gb/s, the three small kinds wanting 1 Gb/s each, and a move that takes whatever it gets. On an undivided port the line is shared by streams, and the move has 27 of them for each single stream "
                 "of the others. That is how it comes to nine tenths."),
    illustrative("The limit of 50% at the switch, and the two customers on the use-case page. How a switch is told which traffic belongs to a move differs from switch to switch and isn't shown."),
]

#: What was built differently from product_specs/DellNICPartitioning.md, and why.
CHANGES = [
    "A sixth step was added, a limit at the switch. The spec names it as the way out, and without it the story would end with a fault and no remedy.",
    "The sentence on receiving rests on two Dell papers about older cards, one on the Broadcom 57712-k and one on the QLogic BCM57800 family. For the Intel X710 Dell's article describes both settings as settings for sending "
    "and says nothing about receiving. No page about a card in a current PowerEdge server was found that says more.",
    "Nine tenths for the move on an undivided port is worked out from a number of streams, which is an assumption. So steps 1 and 5 use the same rule.",
    "A limit at the sending server would help too, as the spec says. It is named in the text and the tour and isn't a step of its own.",
]
