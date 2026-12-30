"""What there is to choose around a rack of XE7100s, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("filling", "Where the rack is filled", "The choice this twin is about.", "From the seventh server on, the place is final", ["rack", "wheels", "place"],
             option("in-place", "Where it will stand", "Roll it empty, then fill it.", "Each server has to be brought to the rack, 143 kg at a time."),
             option("unpacking-room", "Where the boxes are", "Shorter ways on the day.", "Stop at six servers, move the rack, then add the others.")),
    category("count", "Servers in the rack", "Eight fit by height.", "Six may be rolled, eight may stand", ["rolling", "standing"],
             option("six", "Six", "600 disks, and the rack can still be moved.", "Leaves ten units empty, or for lighter things."),
             option("eight", "Eight", "800 disks in the space of a wardrobe.", "64 kg are left for rails and cables. It stays where it is.")),
    category("sleds", "What computes inside", "The case holds one wide server or two half ones.", "They share the hundred disks", ["opened"],
             option("one-wide", "One wide server", "One machine sees all 100 disks.", "Room for more cards."),
             option("two-half", "Two half servers", "Two machines with 50 disks each.", "If one stops, half the disks go on.")),
    category("disks", "Disks", "They are nearly half of the weight.", "100 places of 3.5 inches", ["opened", "crates"],
             option("full", "All 100 fitted", "The full 143 kg.", "Dell's table gives this weight for a server with every part in it."),
             option("half", "50 now, 50 later", "About 34 kg less for each server.", "Eight such servers may be rolled. The weight comes back with the second fifty.")),
    category("floor", "The floor", "It carries what the rack carries.", "Ask the building, not Dell", ["wheels", "standing"],
             option("solid", "Concrete", "Usually no question.", "The way to the place has to be level and smooth as well."),
             option("raised", "A raised floor", "Tiles on small posts, common in data halls.", "1,296 kg on four feet need tiles that are rated for it. Its own limits count too.")),
    category("delivery", "How the rack arrives", "Empty, or filled at the factory.", "Shipping has a limit of its own", ["rack", "gear"],
             option("empty-rack", "Rack and servers apart", "The usual way for a load like this.", "Someone has to do the lifting on site."),
             option("filled-rack", "Filled before it is shipped", "Little work on site.", "Needs a rack that is rated for shipping and rolling with the full load. This one is not.")),
]
