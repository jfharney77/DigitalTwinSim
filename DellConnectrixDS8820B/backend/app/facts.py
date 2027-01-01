"""What the Connectrix DS-8820B twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The four generations met here, in gigabits a second as the trade names them.
GENERATIONS = (128, 64, 32, 16)
#: The switch.
PORTS, FIRST_PORTS, PORT_STEP = 56, 24, 8
#: The story's cables: storage ports at 128, and servers of three ages.
STORAGE, SERVERS_64, SERVERS_32, SERVERS_16 = 8, 16, 16, 8
CABLES = STORAGE + SERVERS_64 + SERVERS_32 + SERVERS_16

_SHEET = ("Connectrix B-Series DS-8820B spec sheet",
          "https://www.delltechnologies.com/asset/en-my/products/storage/technical-support/connectrix-b-series-ds-8820b-spec-sheet.pdf")
_LIST = ("Dell, Connectrix switches", "https://www.dell.com/en-us/lp/dt/storage-connectrix-switches")
_G820 = ("Broadcom TechDocs, Brocade G820 device overview",
         "https://techdocs.broadcom.com/us/en/fibre-channel-networking/switches/g820-switch/1-0/device-overview-g820.html")
_BRIEF = ("Broadcom, Brocade G820 Switch Product Brief", "https://docs.broadcom.com/doc/G820-Switch-PB")
_NOSYNC = ("NetApp Knowledge Base, Brocade Switch reports No_Sync due to mismatch speeds",
           "https://kb.netapp.com/on-prem/Switches/Broadcom-KBs/Brocade_Switch_reports_No_Sync_due_to_mismatch_speeds")

FACTS = [
    from_dell("56 ports in one rack unit. It starts with 24, and four steps of 8 can be added. Ports sense 128G, 64G, 32G and 16G by themselves, depending on the "
              "optic installed.", *_SHEET, "2026-12-30"),
    from_dell("Dell lists two optics: 128G for short distances, and 64G for short, long and extra long ones.", *_SHEET, "2026-12-30"),
    from_dell("262 W with 28 of the 128G optics and 336 W with 56, both at half traffic. At most 478 W. Two supplies that back each other up.", *_SHEET, "2026-12-30"),
    from_dell("One rack unit, 24 ports and up to 56, up to 128 Gb/s.", *_LIST, "2026-12-30"),
    from_other("\"A 128G optical transceiver can autonegotiate to 128G, 64G, or 32G.\" \"A 64G optical transceiver can autonegotiate to 64G, 32G, or 16G.\" "
               "The link runs at the highest speed that the optics at both ends can agree on.", *_G820, "2026-12-30"),
    from_other("The Brocade G820 has the same 56 ports, the same steps of 8 and the same power figures as Dell's sheet gives for the DS-8820B.", *_BRIEF, "2026-12-30"),
    from_other("When the speeds don't match, \"Switch shows no_sync for the port\" and \"replacing SFP does not resolve the problem\". The rest of the article needs a "
               "sign-in.", *_NOSYNC, "2026-12-30"),
    worked_out("The DS-8820B is taken to be Dell's name for the Brocade G820, because size, ports, steps and power are the same. Dell's sheet does not say it."),
    worked_out("8 + 16 + 16 + 8 is 48 cables: the first 24 ports and three of the four steps of 8. Every speed is the highest one found in both lists."),
    from_other("64G Fibre Channel cards, switches and optics also work with 32G and 16G equipment: their own speed and the two before it.",
               "Marvell, the tasting notes for 64G Fibre Channel", "https://www.marvell.com/blogs/the-tasting-notes-for-64g-fibre-channel.html", "2026-12-31"),
    illustrative("The 48 cables and what hangs on them, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellConnectrixDS8820B.md, and why.
CHANGES = [
    "The spec asked whether Dell sells the 64G optic for this switch. Dell's spec sheet lists it, in three reaches, and lists the 128G one for short distances only. "
    "The options say so.",
    "The spec asked whether a dark port says why. A NetApp article says that the port shows \"no_sync\" and that a new optic doesn't help, so the step names that message. "
    "It was not seen on a DS-8820B itself.",
    "Still open: Dell's support list, which says whether a server with a 16G card is allowed on this switch. The spec sheet names 16G only as a speed the ports sense.",
]
