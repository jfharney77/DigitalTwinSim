"""What there is to choose around an R260 in a shallow cabinet, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("bays", "Disks", "Decided at the order, because the front of the case differs.", "Small drives slide out; large disks do not", ["drives", "join"],
             option("small-six", "Up to six small drives", "Changed from the front while the server runs.", "46 TB at most. If two of the six are fast NVMe drives, ask Dell how those two are changed."),
             option("large-two", "Two large disks", "More room for the money.", "32 TB at most. They hang on cables inside, so changing one means switching the server off.")),
    category("supply", "Power supply", "There is one place for one supply.", "No second one, in either build", ["supply", "last-34"],
             option("fixed-450", "450 W, fixed inside", "Ends at the back of the case.", "427 mm in all. It works on any outlet from 100 to 240 V."),
             option("sliding-700", "700 W, slides in", "Can be taken out from the back.", "461 mm in all, and it needs 200 to 240 V.")),
    category("mounting", "What carries it", "How the server is held in the cabinet.", "Dell's rails are longer than many wall cabinets are deep", ["rail", "door"],
             option("shelf", "A fixed shelf", "The way into a cabinet of less than 622 mm.", "Check the weight it may carry. Dell gives 9.61 kg at most for the server."),
             option("dell-rails", "Dell's fixed rails", "For full racks.", "622 mm deep, with 594 mm or more between the posts. The server cannot be pulled out on them to be opened.")),
    category("cover", "Front cover", "A lockable plate over the drives.", "It stands out in front of the rail", ["door", "rail"],
             option("with-cover", "With the cover", "Keeps hands off the drives.", "35.6 mm in front of the rail. Check that the door clears it."),
             option("no-cover", "Without", "The cabinet's own lock does the job.", "22 mm in front of the rail.")),
    category("cards", "Cards", "Two slots at the back.", "Their plugs need room behind the server too", ["riser", "boot"],
             option("boot-card", "Boot card", "Two small drives for the operating system.", "Leaves the front bays to the data."),
             option("network-card", "Faster network card", "For a quicker link to the office.", "Its cables also have to turn in the room behind.")),
    category("compute", "Processor and memory", "One of each kind.", "One processor, up to eight cores and 128 GB", ["processor", "memory"],
             option("small-chip", "Two or four cores", "For files, printing and a till.", "Cooler and quieter."),
             option("full-chip", "Eight cores and 128 GB", "For several programs side by side.", "This is as far as the server goes.")),
]
