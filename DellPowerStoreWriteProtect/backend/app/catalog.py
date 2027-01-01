"""What there is to decide before and after an appliance is full."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("level", "How full it may get", "The space is shared, so this is one number for everybody.", "Dell advises less than 85%", ["tank"],
             option("below-85", "Below 85%", "What Dell advises.", "In this story it leaves 15 TB for a surprise."),
             option("above-95", "Up to 95% and more", "Uses what was paid for.", "One server with a busy week can stop all the others.")),
    category("alerts", "Who hears the alerts", "The appliance tells somebody, and that is all it does.", "At 70, 80, 90 and 95 to 99 percent", ["bell"],
             option("person", "A person whose job it is", "Acts at 70 or 80%.", "There is time to order drives."),
             option("mailbox", "A mailbox nobody reads", "The alerts arrive.", "The first thing that anybody notices is that nothing can be stored.")),
    category("way-out", "Making room", "What to do once it is full.", "At least 16 GB have to be won back, then down to 85%", ["drives", "collector", "tank"],
             option("add-drives", "Add drives", "Dell's first recommendation.", "Nothing has to be thrown away. The drives have to be there."),
             option("delete-volumes", "Delete old volumes", "One at a time, with the servers stopped.", "Takes hours to count. Only data that no other volume shares gives space."),
             option("delete-snapshots", "Delete old snapshots", "Earlier states of a volume, kept in case of a mistake.", "The space comes back only as far as no other snapshot needs the same data.")),
    category("system-data", "The space for the system itself", "Collecting needs some of it.", "If it has run out, don't delete anything", ["system-space"],
             option("enough", "Enough left", "Deleting works.", "It still needs hours."),
             option("run-out", "Run out as well", "Deleting would make it worse.", "Add drives, or call Dell.")),
    category("promise", "How much is promised", "Volumes are usually larger on paper than in use.", "The appliance can give only what it has", ["others", "hungry"],
             option("more-than-there-is", "More than there is", "The usual way, and cheap.", "Needs somebody who watches the level."),
             option("no-more-than-there-is", "No more than there is", "Nobody can take another's share.", "Much of the space lies idle.")),
    category("servers", "The servers at the moment of refusal", "They had data on the way.", "Every write fails until the appliance lets go", ["write-doors", "read-door"],
             option("stop-first", "Stop them, then make room", "What Dell asks for before deleting.", "The work of 25 servers stands still for hours."),
             option("read-on", "Let them read", "Reading still works.", "Many programs stop anyway once they can't write.")),
]
