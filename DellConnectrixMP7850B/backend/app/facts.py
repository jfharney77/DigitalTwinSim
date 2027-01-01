"""What the MP-7850B twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The switch's published counts.
FC_PORTS = 24
IP_PORTS = 18
MAX_ROUND_TRIP_MS = 250
#: Light in glass, rounded.
US_PER_KM = 5
#: Invented for the story.
DISTANCE_KM = 1000
STORE_MS = 0.5
WRITE_KB = 8


def round_trip_ms(km: float) -> float:
    """There and back in glass fibre."""
    return 2 * km * US_PER_KM / 1000


def sending_ms(kilobytes: float, gbps: float) -> float:
    """How long a line of this speed needs to put a write of this size on the glass."""
    return kilobytes * 8 / gbps / 1000


_SWITCHES = ("Dell, Connectrix SAN switches", "https://www.dell.com/en-us/lp/dt/storage-connectrix-switches")
_SUPPORT = ("Dell support, Connectrix MP-7850B", "https://www.dell.com/support/product-details/en-us/product/connectrix-mp-7850b/overview")
_SHEET = ("Dell, Connectrix MP-7800B series specification sheet",
          "https://www.delltechnologies.com/asset/en-hk/products/networking/technical-support/h16568-mp-7800b-switches-ss.pdf")
_BRIEF = ("Broadcom, Brocade 7850 Extension Switch product brief", "https://docs.broadcom.com/doc/7850-Extension-PB")
_DESIGN = ("Broadcom, Brocade Extension Design Guide", "https://docs.broadcom.com/doc/Extension-Design-DG")
_PAPER = ("Dell learning site, Holbrook, Fibre Channel over IP, 2008",
          "https://learning.dell.com/content/dam/dell-emc/documents/en-us/KS2008_Holbrook-fibre_channel_fcip_holbrook.pdf")
_FORUM = ("Dell Community, single roundtrip for remote transfers",
          "https://www.dell.com/community/en/conversations/vplex/single-roundtrip-for-remote-transfers/647f2991f4ccf8a8dee4f37d")
_CISCO = ("Cisco Community, write acceleration and how it works",
          "https://community.cisco.com/t5/storage-networking/write-accelaration-and-how-it-works/td-p/487567")

FACTS = [
    from_dell("One rack unit, up to 24 Fibre Channel ports and 18 network ports, up to 64 Gb/s and 100 GbE. The smaller MP-7810B has up to 12 and 6, and up to 2.5 Gb/s over the line.", *_SWITCHES, "2026-12-30"),
    from_dell("The 18 network ports are sixteen of 1, 10 or 25 GbE and two of 100 GbE. Two power supplies and six fans. 366 W typical, 585 W at most.", *_SHEET, "2026-12-30"),
    from_dell("Dell lists it as the successor of the MP-7840.", *_SUPPORT, "2026-12-27"),
    from_other("FastWrite \"accelerates SCSI write processing\". The switch works up to 250 ms there and back, and gives \"recovery of data lost in-flight when a link "
               "goes offline\". Dell's MP-7850B is Broadcom's Brocade 7850.", *_BRIEF, "2026-12-30"),
    from_dell("\"Fast Write (also known as Write Acceleration) removes one of the two round-trips on a write-request.\" A paper from 2008.", *_PAPER, "2026-12-30"),
    from_other("How the trick is done, told for another maker's switch: the near switch answers the ready signal itself and holds the data on its way across.", *_CISCO, "2026-12-30"),
    from_other("One tunnel can use several circuits, and FastWrite needs all its traffic to stay inside one tunnel. SRDF/S gets nothing from FastWrite because it saves the "
               "journey itself. \"SRDF/A and SRDF/Adaptive Copy do benefit.\" Each pass through a switch adds about 0.075 ms.", *_DESIGN, "2026-12-30"),
    from_dell("SRDF/S answers the ready signal locally by itself on links over 12 km, for writes of up to 32 KB. \"Both should not be enabled simultaneously.\" "
              "One old answer on Dell's forum.", *_FORUM, "2026-12-30"),
    from_other("Light takes about 5 microseconds for a kilometre of glass fibre.",
               "CommScope, latency in optical fiber systems",
               "https://www.commscope.com/globalassets/digizuite/2799-latency-in-optical-fiber-systems-wp-111432-en.pdf", "2026-12-31"),
    illustrative("The story copies synchronously: a write counts as finished only when the far array that stores it has reported back."),
    worked_out("1,000 km there and back is 2,000 km, or 10 ms. Two journeys and the array make 20.5 ms, one journey and the array 10.5 ms. A program that waits for each "
               "write before the next does 48 a second in the first case and 95 in the second."),
    worked_out("An 8 KB write needs 0.0064 ms to get onto a line of 10 Gb/s and 0.00064 ms at 100 Gb/s. The ledger leaves both out, and the 0.3 ms that four passes "
               "through the switches add."),
    illustrative("1,000 km, writes of 8 KB, 0.5 ms for the array to store one, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellConnectrixMP7850B.md, and why.
CHANGES = [
    "The spec's first step has a plain line with no switches. The twin has the switches there from the start with FastWrite off, so that the same map serves every step.",
    "The spec leaned on a paper of 2008 which says that FastWrite gets in the way of SRDF as a whole. Broadcom's design guide is newer and splits it: SRDF/S gains nothing, "
    "SRDF/A and Adaptive Copy do gain. The twin follows the guide, and only SRDF/S is shown as needing no help.",
    "The spec asked whether FastWrite may run over several circuits. The design guide allows it as long as they belong to one tunnel.",
    "How long the switch takes to notice a cut circuit is on no page read. The third step says that the interrupted write is late by that time and leaves it out of the sum.",
    "No picture is compared: the spec saw no address for Dell's picture of the switch.",
]
