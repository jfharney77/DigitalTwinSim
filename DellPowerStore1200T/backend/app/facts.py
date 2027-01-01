"""What the PowerStore 1200T twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Invented for the story: 100 virtual machines, half at each site, 50 km of cable between the sites.
MACHINES = 100
KM_BETWEEN = 50

#: The longest round trip Dell allows between the two arrays.
MAX_ROUND_TRIP_MS = 5

#: Light in glass covers about 200 km in a millisecond.
GLASS_KM_PER_MS = 200

_PAPER = ("Dell Info Hub, PowerStore Metro Volume", "https://www.dell.com/en-us/infohub/articles/dell-powerstore-metro-volume-1")
_REPL = ("Dell Info Hub, PowerStore replication technologies", "https://www.dell.com/en-us/infohub/articles/dell-powerstore-replication-technologies")
_SHOP = ("Dell, PowerStore 1200T product page", "https://www.dell.com/en-us/shop/ipovw/powerstore-1200t")
_BLOG = ("Itzik Reich's blog, PowerStoreOS 3.6 and the witness", "https://itzikr.wordpress.com/2023/10/05/dell-powerstore-3-6-is-here-winning-with-the-witness/")

FACTS = [
    from_dell("Both sides of a Metro Volume can be written to. A server gets its answer only after the data is stored on both arrays.", *_PAPER, "2026-12-29"),
    from_dell("When a side stops answering, the preferred one goes on. The other stops, and its paths become unavailable to the servers. Dell calls this polarization.", *_PAPER, "2026-12-29"),
    from_dell("Without a witness, if the preferred array is lost, the volumes on the other one stay out of reach until a person promotes them. Doing that while the other side still works \"can result in "
              "data corruption\".", *_PAPER, "2026-12-29"),
    from_dell("The two arrays may be at most 5 ms apart, there and back. No distance is given. Copies that lag behind have no such limit and are \"primarily used to replicate data over long "
              "distances\".", *_REPL, "2026-12-29"),
    from_other("With a witness the other side stays online when the preferred one is lost, so long as the witness was \"Engaged\" at that moment. Once the two sides have parted, \"the "
               "witness can't be used for any decision\". If only the line breaks, the preferred side goes on. (A Dell engineer's blog.)", *_BLOG, "2026-12-29"),
    from_dell("The 1200T has \"Native Metro Volume\" with a \"3rd-site Witness\", two active nodes in 2U and 21 drive slots. No price is on the page.", *_SHOP, "2026-12-29"),
    worked_out("50 km there and back is 100 km of glass, which light crosses in half a millisecond. Every write waits at least that long. 800 km makes 8 ms, more than Dell allows. 5 ms is 500 km "
               "at the very best, and real lines are slower."),
    from_other("In glass fibre, light travels at about two thirds of its speed in empty space, or roughly 200,000 km a second.",
               "Dissecting latency in the internet's fiber infrastructure, arXiv",
               "https://arxiv.org/pdf/1811.10737", "2026-12-30"),
    illustrative("100 virtual machines, half at each site, 50 km between the sites, and room at either site to run all 100. Servers use the array in their own building only."),
    illustrative("The two customers on the use-case page. How long it takes to start the machines again was not found, so no time is given."),
]

#: What was built differently from product_specs/DellPowerStore1200T.md, and why.
CHANGES = [
    "The spec had found no limit for the distance. A paper of Dell's gives one in time, 5 ms there and back, so the second customer's 800 km is now ruled out by Dell and not only a bad idea.",
    "Building A burns down in both of the last failures. The spec had it lose its power there and burn in the question, and one story is easier to follow.",
    "A sixth step returns to an ordinary day and shows the price, the wait on each write. The spec only mentioned it.",
    "The panel under the map adds three cases that the spec left open: a witness that stands in building A, a line that breaks before A burns, and B as the preferred side. When the line breaks first the "
    "witness is no longer asked, so B stays off even with one.",
    "Dell's two drawings are not shown. Nobody has measured the outlines on them.",
]
