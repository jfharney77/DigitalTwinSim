"""What there is to choose around an SN5610, and what each choice does to the shared buffer."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("speeds", "Cages and split cables", "How the 64 cages are used.", "At most 256 ports, so a cage splits in two or in four", ["cages"],
             option("whole-800", "Whole, 800G", "64 ports.", "For links between switches and the fastest network cards."),
             option("two-400", "In two, 400G each", "128 ports.", "The common choice for GPU servers. Twice as many ports that can jam."),
             option("four-200", "In four, 200G each", "256 ports.", "The most ports, and the most that can want the buffer at once.")),
    category("cables", "Cables and their heat", "What goes into a cage.", "The room limit is 35 °C on NVIDIA's page and 40 °C on Dell's sheet", ["cages", "fans"],
             option("copper", "Copper cables", "For the same rack.", "About 900 W for the whole switch."),
             option("optics", "Optical modules", "For anything further away.", "About 2.08 kW with 64 of them, more than twice as much.")),
    category("sharing", "How generous the buffer is", "A number called alpha: how much of the free space one port may take.", "What Dell sets it to was not found; ask before relying on it",
             ["buffer", "control-board"],
             option("alpha-low", "Careful, half of what is free", "One jammed port gets 53 MB.", "More is kept back for whoever jams next."),
             option("alpha-one", "Even, as much as is free", "One jammed port gets 80 MB.", "What this twin counts with."),
             option("alpha-high", "Generous, eight times what is free", "One jammed port gets 142 MB.", "Hardly anything is left for the next one until the first gives way.")),
    category("lossless", "Slowing the senders", "What to do before the buffer is full.", "Needs the same settings on servers and switches", ["sender-1", "sender-2", "time-left"],
             option("marking", "Marking", "The switch marks data that had to wait, and the senders ease off.", "Has to act within the time on the clock."),
             option("pause", "Pausing", "The switch tells the port before it to stop.", "Nothing is lost, and the jam moves back towards the senders."),
             option("drop", "Neither", "What does not fit is thrown away and sent again.", "Fine for ordinary traffic, bad for storage and GPUs.")),
    category("software", "Network software", "Dell's sheet names two.", "Buffer settings are written differently in each", ["control-board"],
             option("sonic", "Enterprise SONiC by Dell", "Has a dynamic threshold for each buffer profile.", "Dell's own. Ask what it is set to at the factory."),
             option("cumulus", "NVIDIA Cumulus Linux", "From the maker of the chip.", "Puts all of the buffer in one pool by default.")),
    category("model", "The model beside it", "Three switches with the same 160 MB.", "Only the SN5610 has four supplies", ["supplies", "fans"],
             option("sn5610", "SN5610", "64 cages of 800G, four supplies.", "The one drawn here."),
             option("sn5600d", "SN5600D", "64 cages of 800G, can run from a DC busbar.", "Two supplies, and a room of up to 35 °C."),
             option("sn5400", "SN5400", "64 cages of 400G.", "The same buffer for half the speed, so a pile-up of the same shape lasts twice as long.")),
]
