"""What there is to choose around a pair of MP-7850B, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("speedup", "Who saves the first journey", "The choice this twin is about.", "One of the two journeys always stays", ["answer-desk", "time-bar"],
             option("fastwrite-on", "FastWrite in the switch", "The near switch gives the ready signal.", "For servers and for copying software that asks before it sends."),
             option("fastwrite-tape", "FastWrite and tape pipelining", "The same idea carried further, for tape.", "Tape pipelining only works with FastWrite switched on."),
             option("array-does-it", "The sending array", "SRDF/S saves the journey by itself.", "FastWrite stays off for it. The two should not run together."),
             option("nobody", "Nobody", "Every write makes both journeys.", "Fine inside a town, where a journey is shorter than the array's own work.")),
    category("switches", "The switches", "One is needed at each end.", "Both ends have to take part", ["near-switch", "far-switch"],
             option("mp-7850b", "A pair of MP-7850B", "24 storage ports and 18 network ports each.", "Up to 64 Gb/s inside the building and 100 GbE on the long side."),
             option("mp-7810b", "A pair of MP-7810B", "The smaller one: 12 storage ports and 6 network ports.", "For up to 2.5 Gb/s over the line.")),
    category("circuits", "Circuits", "The rented lines between the two switches.", "All of them belong in one tunnel", ["circuit-1", "circuit-2", "near-ip"],
             option("two-circuits", "Two, over different roads", "One can be cut and no write is lost.", "The interrupted write is late, and what is left has to carry everything."),
             option("one-circuit", "One", "Cheaper.", "A digger stops the copying.")),
    category("copying", "When the copy is made", "What the sender waits for.", "Decides how much one write's time matters", ["sender", "far-array"],
             option("at-once", "At once", "Every write waits for the far side.", "Nothing is lost in a fire, and every user feels the distance."),
             option("later", "A little later", "The program goes on and the copy follows.", "A few seconds can be lost. Broadcom says that SRDF/A gains from FastWrite.")),
    category("protection", "Encryption and compression", "Done in the switch.", "Both come with the switch", ["near-switch", "circuit-1", "circuit-2"],
             option("encrypted", "Encrypted line", "For lines somebody else owns.", "Included, with no license to buy."),
             option("compressed", "Compressed data", "More fits on the same line.", "It does not shorten the journey.")),
    category("distance", "Distance", "The one thing that cannot be bought.", "About 1 ms there and back for every 100 km", ["circuit-1", "circuit-2"],
             option("same-region", "Under 100 km", "Less than 1 ms for a journey.", "The array's own time counts for as much."),
             option("far-apart", "Hundreds of km and more", "Several ms for a journey.", "This is where a saved journey is felt.")),
]
