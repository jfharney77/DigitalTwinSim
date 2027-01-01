"""What there is to choose around a server's flash drives, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("kind", "Kind of drive", "The choice this twin is about.", "The sizes come in pairs, from 1.92 and 1.6 TB up to 15.36 and 12.8", ["read", "mixed"],
             option("read-intensive", "Read Intensive", "3.84 TB on the label, one full write a day.", "The maker allows 7,008 TB."),
             option("mixed-use", "Mixed Use", "3.2 TB on the label, three full writes a day.", "The maker allows 17,520 TB, and typically asks more money.")),
    category("work", "What is stored", "The work decides, and not the size.", "Measure the writing before you order", ["database", "archive"],
             option("busy-database", "A database that changes all day", "8 TB a day in this story.", "More than twice its own size, every day."),
             option("archive-work", "An archive or a web site", "0.1 TB a day in this story.", "Read often, hardly ever written."),
             option("unknown", "Nobody knows yet", "The usual case.", "The drives in the old server count what is written to them. Read that number twice, a week apart.")),
    category("pace", "Writing a day", "What the limit is divided by.", "For a server that is kept five years", ["read-years", "mixed-years"],
             option("up-to-3-84", "Up to 3.84 TB", "Read Intensive lasts for the five years.", "Mixed Use would be money for nothing."),
             option("up-to-9-6", "From there to 9.6 TB", "Mixed Use lasts and Read Intensive doesn't.", "This is what it is for."),
             option("above", "More than that", "Neither of these sizes lasts.", "Take a larger drive, since the limit grows with the size, or spread the writing over several.")),
    category("spare", "Leaving room empty yourself", "Buy the larger drive and use only 3,200 GB of it.", "Not a replacement for the limit in the contract", ["read-hidden"],
             option("fill-it", "Use the whole label", "3,840 GB for data.", "The drive has only its own few empty places."),
             option("leave-empty", "Leave 640 GB empty", "It should wear more slowly.", "The writing that the maker allows stays at 7,008 TB. How much it helps wasn't found.")),
    category("warranty", "Warranty", "Two promises with different ends.", "Whichever is reached first", ["server-life"],
             option("three", "Dell's three years", "The usual warranty of such drives in a server.", "Longer with a support contract, up to the server's own."),
             option("writes", "The maker's writes", "Counted as full writes a day for five years.", "A drive that is written too fast may slow itself down, says Dell of an older kind.")),
]
