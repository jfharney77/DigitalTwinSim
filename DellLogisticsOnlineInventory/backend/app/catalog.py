"""What there is to choose around a cupboard of spares, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("place", "Where the parts are kept", "The customer chooses the place.", "Whoever repairs at night must be able to get in", ["cupboard"],
             option("locked-cupboard", "A locked cupboard near the servers", "One place, one key.", "The scanner hangs beside it, where it is hard to pass by."),
             option("shelf", "Shelves in a storeroom", "Room for large parts.", "A longer way, and easier to take something in a hurry."),
             option("trolley", "A trolley", "Goes to the server.", "It also goes missing. Decide where it stands.")),
    category("stock", "What is kept", "Dell recommends, the customer decides.", "Each kind of server adds kinds of parts", ["cupboard", "screen"],
             option("top-kinds", "The kinds that fail most", "Supplies, drives, fans, memory.", "In this story ten kinds cover 15 of 20 faults."),
             option("also-boards", "Rare and costly parts too", "Boards and processors.", "Covers a few more faults and ties up more parts that may never be used.")),
    category("scan", "The scan", "The only thing that tells the list.", "A part taken without it leaves a gap nobody knows of", ["scanner", "screen"],
             option("scan-each", "Scan at the cupboard door", "Out when taken, in when it arrives.", "A few seconds each, also at three in the morning."),
             option("monthly-count", "Scan, and count once a month", "Finds the scans that were forgotten.", "Twenty compartments take a few minutes.")),
    category("review", "Keeping the list up", "The list is made for the servers of one day.", "It grows old without a sign", ["screen", "servers"],
             option("with-refresh", "New list with every change of servers", "The habit that keeps the shelf useful.", "Put it on the same order as the new servers."),
             option("yearly", "Once a year", "Simple to remember.", "For a room that changes a little all the time."),
             option("never", "When somebody notices", "No work at all.", "In this story it takes the year from 40 hours to 84.")),
    category("returns", "The broken part", "It goes back to Dell.", "A drive may hold data that must not leave", ["van", "depot"],
             option("send-back", "Send it back", "The order of things on Dell's sheet.", "Pack it into the box the new one came in."),
             option("keep-drives", "Keep the drives", "With a separate Dell service.", "For data that may not leave the building.")),
    category("without", "Without the cupboard", "The other way to buy a quick repair.", "The van has to come each time", ["van", "hours"],
             option("four-hour", "A repair contract with a response in hours", "Dell brings the part.", "Right for a few servers, or many different ones."),
             option("both", "The contract and the cupboard", "Shelf for the common parts, van for the rest.", "In this story a quarter of the faults still need the van.")),
]
