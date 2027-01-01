"""What there is to choose around a pair of AX-770 servers, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("copies", "Copies", "The choice this twin is about.", "Chosen when the store is made; changing it means moving the data", ["drives-a", "drives-b", "piece", "data"],
             option("four-copies", "Four, two in each server", "A server and a drive may go together.", "A quarter of the drives can be used, less what is kept free. Microsoft recommends it for two servers."),
             option("two-copies", "Two, one in each server", "One fault at a time.", "Twice the space. Dell's example for two servers uses it, so ask for the other form if you want it."),
             option("three-copies", "Three, each on another server", "For three servers or more.", "A third of the space can be used, and a server and a drive may fail at the same time."),
             option("with-parity", "Four copies of some, sums for the rest", "A mixed form.", "About 35 to 40% can be used. Microsoft describes the plain four copies as the faster form.")),
    category("size", "Number of servers", "Two is the smallest cluster.", "Four copies are offered for exactly two servers", ["server-a", "server-b"],
             option("a-pair", "Two", "For a branch office.", "The hour with one server off is the weak spot."),
             option("more", "Three or more", "For a head office.", "Three copies on three servers give the same safety with more room for data.")),
    category("free-room", "Free room", "Where new copies go when a drive dies.", "One drive's worth in each server is advised", ["room-a", "room-b"],
             option("keep-one", "Keep it free", "A dead drive is made up for without anybody driving out.", "It costs 8 of the 64 TB here."),
             option("use-it", "Fill it", "A little more space.", "After a dead drive, copies are missing until a new one is in.")),
    category("witness", "The witness", "A vote outside the two servers.", "A pair needs one", ["witness"],
             option("cloud-witness", "In Azure", "Nothing more to buy for the office.", "Needs the internet link when it has to decide."),
             option("share-witness", "On another machine nearby", "Works without the internet.", "That machine must not run on the pair.")),
    category("updates", "Updates", "They switch off one server at a time.", "Half of the copies are out of reach meanwhile", ["work-a", "work-b"],
             option("evening", "In the evening", "Few people are at work.", "Nobody is there to change a drive either."),
             option("daytime", "In the daytime", "Somebody is on site.", "With four copies this is less of a risk.")),
    category("link", "Between the servers", "Every write crosses it.", "Fast network cards in both", ["server-a", "server-b", "switch"],
             option("direct", "A cable straight across", "No switch to buy.", "Dell describes this for two to four servers."),
             option("through-switch", "Through a switch", "Easier to add servers later.", "Fast switches, and two of them so that one may fail.")),
    category("drives", "Drives", "All of them NVMe.", "4 to 16 in each server here", ["drives-a", "drives-b"],
             option("eight-small", "Eight of about 4 TB", "14 TB for data with four copies.", "Room for eight more later."),
             option("sixteen-large", "Sixteen of 15.36 TB", "The most an AX-770 holds, 245 TB.", "Two such servers with four copies hold about 115 TB of data.")),
]
