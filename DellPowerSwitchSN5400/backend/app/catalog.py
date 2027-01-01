"""What there is to choose around an SN5400, and when its second number matters."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("model", "Which switch", "Three of Dell's switches and their two numbers.", "The smaller of the two limits decides", ["sn", "z", "sn-chip", "z-chip"],
             option("sn5400", "SN5400", "25.6 Tb/s and 33.3 billion packets a second.", "Full from 76 bytes a packet."),
             option("z9664f", "Z9664F-ON", "25.6 Tb/s and 10.2 billion.", "Full from about 294 bytes a packet."),
             option("sn5610", "SN5610", "51.2 Tb/s and 33.3 billion.", "Twice the cables and the same reader, so it is full only from about 172 bytes.")),
    category("sizes", "What the traffic is made of", "The choice this twin is about.", "Ask for the average size, and for the size in the worst minute", ["packet", "needed"],
             option("tiny", "Short messages", "Prices, voice, measurements, many small questions to a database.", "Around 64 to 200 bytes. Here the second number counts."),
             option("ordinary", "A mixture", "Offices, websites and the like.", "Around 360 bytes on average. Both switches are full."),
             option("bulk", "Files, backups and models", "1,500 to 9,000 bytes.", "A few billion packets a second at most.")),
    category("ports", "How the ports are used", "Each can be split for slower devices.", "64 at 400, 128 at 200, 256 at 100 Gb/s", ["sn-ports"],
             option("whole-400", "Whole, 400G", "64 cables.", "Between switches, or for the fastest servers."),
             option("split-100", "In four, 100G each", "256 cables.", "The number of packets is shared by all of them.")),
    category("buffer", "Room for bursts", "What happens when many send to one.", "It doesn't raise either limit", ["sn-buffer", "z-buffer"],
             option("buffer-160", "160 MB", "In the SN5400.", "Shared by all ports."),
             option("buffer-114", "114 MB", "In the Z9664F-ON.", "For storage networks this can matter more than packets a second.")),
    category("software", "Network software", "The switch is sold open; the software is chosen.", "Rates are the hardware's; features differ", ["sn-chip"],
             option("sonic", "SONiC", "Open, and the usual choice at Dell.", "Ask which release Dell supports on this model."),
             option("cumulus", "Cumulus Linux", "NVIDIA's own.", "For houses that already run NVIDIA switches.")),
    category("power", "Power and air", "Two supplies and four fans.", "200 V or more", ["sn-power"],
             option("copper-cables", "Short copper cables", "About 670 W.", "For servers in the same rack."),
             option("optics", "Optical modules", "For anything further away.", "They come on top of the 670 W and can add a great deal.")),
]
