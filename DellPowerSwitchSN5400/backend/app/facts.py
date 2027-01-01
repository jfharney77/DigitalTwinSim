"""What the SN5400 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Both switches: ports, their speed, and so what the cables hold.
PORTS, PORT_GBPS = 64, 400
CABLES_GBPS = PORTS * PORT_GBPS
#: Billions of packets each can look at in a second.
SN_BPPS, Z_BPPS = 33.3, 10.2
#: Bytes on the cable besides the packet itself, and the smallest packet.
GAP = 20
SMALLEST = 64
#: A common mixture: how many of each size in twelve packets.
MIXTURE = ((64, 7), (594, 4), (1518, 1))

_DELL = ("Dell shop, AI switches", "https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/ai-switches")
_NVIDIA = ("NVIDIA SN5000 hardware manual, specifications", "https://networking-docs.nvidia.com/sn5000hw/specifications")
_SHEET = ("NVIDIA SN5000 datasheet, at aivres.com", "https://aivres.com/wp-content/uploads/SN5000-series-datasheet.pdf")
_ARISTA = ("Arista 7060X5 datasheet", "https://www.arista.com/assets/data/pdf/Datasheets/7060X5-Datasheet.pdf")
_OLDER = ("NVIDIA SN2700 product brief", "https://network.nvidia.com/files/doc-2020/pb-sn2700.pdf")
_LINE = ("Ostinato, Data Rate vs Line Rate", "https://ostinato.org/guides/data-rate-vs-line-rate")
_MIX = ("Ostinato, Testing IMIX traffic", "https://ostinato.org/guides/imix")

FACTS = [
    from_dell("SN5400: 64 ports of 400 Gb/s, 25.6 Tb/s, 33.3 billion packets a second, 160 MB of buffer, 620 ns.", *_DELL, "2026-12-30"),
    from_dell("Z9664F-ON: 64 ports of 400 Gb/s, 25.6 Tb/s, 10.2 billion packets a second, 114 MB of buffer, under 850 ns.", *_DELL, "2026-12-30"),
    from_dell("SN5610: twice the capacity, 51.2 Tb/s, with the same 33.3 billion packets a second.", *_DELL, "2026-12-30"),
    from_other("SN5400: 2U, about 670 W with passive cables, 200 to 264 V.", *_NVIDIA, "2026-12-30"),
    from_other("SN5400: four fans of which one may fail, two supplies that cover for each other. Runs Cumulus Linux or SONiC. NVIDIA's Spectrum-X set for AI leaves this model out.", *_SHEET, "2026-12-30"),
    from_other("Arista sells a switch with 64 ports of 400 Gb/s and 114 MB of buffer, rated at 10.6 billion packets a second. Its sheet says \"rated over operation with average packets larger than 295 bytes\".", *_ARISTA, "2026-12-30"),
    from_other("NVIDIA's older SN2700, with 32 ports of 100 Gb/s, is rated at 4.76 billion packets a second and \"line rate performance on all ports at all packet sizes\".", *_OLDER, "2026-12-30"),
    from_other("On an Ethernet cable each packet takes 20 bytes more than its own size, whatever its size: 8 for a start signal and 12 for a gap. Packets run from 64 to 1,518 bytes.", *_LINE, "2026-12-31"),
    worked_out("25,600 Gb/s shared by 33.3 billion packets is 96 bytes each on the cable, so packets of 76. Shared by 10.2 billion it is 314, so packets of 294."),
    worked_out("Both makers count a packet once. 3,200 Gb/s of the smallest packets are 4.76 billion a second, which is the SN2700's figure. And 294 bytes for the Z9664F-ON fits the 295 on Arista's sheet."),
    from_other("The most common test mixture is, of twelve packets, seven of 64 bytes, four of 594 and one of 1,518.", *_MIX, "2026-12-31"),
    worked_out("Seven times 64, four times 594 and once 1,518 are 4,342 bytes in twelve packets, or 362 on average."),
    illustrative("Every port busy, and all packets of one size except in the last step. It is harder than any real day."),
]

#: What was built differently from product_specs/DellPowerSwitchSN5400.md, and why.
CHANGES = [
    "The spec said not to publish the comparison before it is known that both makers count a packet the same way. Two sheets settle it: NVIDIA's figure for an older switch is one count for each packet, and Arista's "
    "for a switch with the same ports and buffer as the Z9664F-ON holds from 295 bytes up, which is what the 10.2 billion give.",
    "A sixth step was added, an ordinary mixture of sizes. It averages 362 bytes and fills both switches, which is the honest price of the number.",
    "The question on the tour asks how full the second switch stays with small packets. The spec's question, about large backups, is answered by the last step in place of the signature step.",
    "Whether adaptive routing changes the count was not found.",
]
