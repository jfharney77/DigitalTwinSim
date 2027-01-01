"""What the cable lock twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The office in the story. Illustrative.
DESKS = 100
THINGS = 3
TABLETS = 20
#: The two slots, in millimetres: width and height.
WEDGE_MM = (4.8, 3.2)
STANDARD_MM = (6.4, 3.2)
#: One lock of each kind from Dell's list, in cents.
WEDGE_CENTS, STANDARD_CENTS, UNIVERSAL_CENTS = 2499, 3299, 3899

_READ = "2027-01-01"
_SLOTS = ("Dell article 000179489, security slots and locks, changed 18 November 2026", "https://www.dell.com/support/kbdoc/en-au/000179489/&")
_SHOP = ("Dell's shop, list of locks", "https://www.dell.com/en-us/shop/locks/ar/7670")
_UNIVERSAL = ("Dell's shop, Kensington Universal 3-in-1 Combination Laptop Lock",
              "https://dell.com/en-us/shop/kensington-universal-3-in-1-combination-laptop-lock-resettable-security-cable-lock-6-ft/apd/ab564492/pc-accessories")
_THREAD = ("Dell community, Latitude wedge shape security lock", "https://www.dell.com/community/en/conversations/latitude/dell-latitude-wedge-shape-security-lock/6655cf76ad28f65cc4f9d56d")

FACTS = [
    from_dell("The wedge slot is \"3/16 in x 1/8 in (about 4.8 mm x 3.2 mm)\". The Kensington slot, called standard here, is \"1/4 in x 1/8 in (about 6.4 mm x 3.2 mm)\".", *_SLOTS, _READ),
    from_dell("Most laptops of today have the wedge slot, and some older ones a Kensington slot. Monitors have a slot of the Kensington kind, and so do most desktops.", *_SLOTS, _READ),
    from_dell("Many docks have both, for example the WD19 series, WD22TB4, WD25 and SD25. \"You can use either slot.\"", *_SLOTS, _READ),
    from_dell("\"A standard lock does not fit a wedge slot, and a wedge lock does not fit a standard slot.\" Locks for the wedge are marked Wedge, Noble Wedge or N17.", *_SLOTS, _READ),
    from_dell("\"Forcing a lock that does not match can scratch or damage the chassis, and it does not secure the device.\"", *_SLOTS, _READ),
    from_dell("\"Some ultra-thin devices and tablets do not include a security slot.\" \"You cannot add one.\" Dell names a locked cabinet, drawer or room, or a locking case made for the device.", *_SLOTS, _READ),
    from_dell("\"Some universal locks include interchangeable heads for several slot types.\"", *_SLOTS, _READ),
    from_dell("Dell sells one that fits \"standard, nano, or wedge-shaped laptop security slots, regardless of brand or generation.\"", *_UNIVERSAL, _READ),
    from_dell("Prices in Dell's list in the United States, all for locks with a number to dial: ACCO Slim N17 for wedge slots $24.99, Kensington T-Bar $32.99, Kensington Universal 3-in-1 2.0 $38.99. The T-Bar is taken to be the one for the "
              "standard slot; the list doesn't say so.", *_SHOP, _READ),
    from_dell("The same list has locks with a key, some of which also open with a master key, from $32.99 to $57.99.", *_SHOP, _READ),
    from_dell("An owner of a Latitude 7340 scratched it with a wedge lock because the manual left a step out. Put in the right way it held, and was \"a little wobbly, even with the provided shims.\"", *_THREAD, _READ),
    worked_out("100 desks with three things each are 300 things. Wedge locks can hold 200 of them, the laptops and the docks. For all 300 it takes 200 wedge locks and 100 standard ones: $8,297. 300 universal ones are $11,697, and the 400 "
               "locks that the story ends up with are $10,796, about $2,500 more than the count needed. Universal ones cost about $3,400 more than counting."),
    illustrative("100 desks, each with a laptop, a monitor and a dock that has both slots, and the 20 tablets that come later. Every desk can be locked by one cable for each thing."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellCableLock.md, and why.
CHANGES = [
    "The spec asks whether Dell sells a lock with several heads, and at what price. It does, and its price was read, together with one lock of each kind. So the map also shows what has been spent.",
    "The spec's question, which thing to lock with an unknown lock, would have asked about the dock and not about the idea. The tour now asks how many things 300 equal locks hold. The dock with its two slots is in the last beat.",
    "Forcing a lock is told and isn't a step or a count of scratches, since Dell says what it does and nobody says how often.",
    "The owner in the forum had the right lock and scratched the laptop because the manual lacked a step. The spec's short version sounded as if the lock itself was at fault.",
    "Whether one cable can go through a dock and a laptop together was not found, so each thing gets a cable of its own.",
    "The two slots are drawn to scale with each other, 4.8 and 6.4 mm wide.",
]
