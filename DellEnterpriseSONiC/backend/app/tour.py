"""The tour: a part of the software goes away, and the chip keeps its map."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-chip-keeps-its-map"
_CHIP = ["packets-in", "table", "packets-out"]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through the two floors of a network switch, to see how its software can be mended while the traffic goes on.",
            standard="Seven stops through a switch that runs SONiC: which parts can be restarted under traffic, and which can't.", expert="SONiC restart impact, container by container."),
    beats=[
        beat("two-floors", "A house with two floors", "A chip that needs nobody", ["software", "hardware"], dict(
            novice="This is a network switch, cut open like a doll's house. Downstairs, packets of data come in on the left and go out on the right. The chip in the middle sends each of them on its way. Upstairs is the software.",
            standard="A switch in two floors. Below, the chip passes packets on from its own table. Above, the software that keeps this table right.",
            expert="Data plane below, control plane above."), ms=20_000),
        beat("a-hall-in-the-middle", "Ten rooms and one hall", "How a place gets into the table", ["database", "bgp", "swss", "syncd", "table"], dict(
            novice="Every room upstairs has one task and one door, to the long hall in the middle. That hall is the database. When one room learns something new, it writes it down there, and others read it. Only one room has stairs down to the chip.",
            standard="Each part has a door to the database and to no other part. A new route goes from bgp through the database to swss and syncd, and syncd writes it into the chip.",
            expert="All state through Redis. syncd is the only writer to the ASIC."), whole=True, ms=24_000),
        beat("a-small-part", "A small part hangs", "The part for fans and heat hangs", ["pmon", *_CHIP], dict(
            novice="The room that reads the thermometers has got stuck. It goes grey, starts again and is back. Nine others are still at work. That was easy, because the packets never had anything to do with it. Next it is the turn of the part that learns the routes.",
            standard="Pmon is restarted, and nothing else notices. It has no share in forwarding. Next comes bgp, the part that learns the routes and fills the table.",
            expert="pmon: trivial. Next: bgp."), whole=True, ms=24_000,
             question=question(L, dict(novice="The part that learns the routes is stopped for a minute. What happens to packets for places the switch already knows?", standard="Bgp is stopped for a minute. What happens to packets for known places?", expert="bgp down for 60 s: traffic to known prefixes?"),
                               [(dict(novice="They stop, because nobody knows the way any more", standard="They stop", expert="Dropped"), False),
                                (dict(novice="They go on as before", standard="They go on", expert="Forwarded"), True),
                                (dict(novice="They wait in the switch until the part is back", standard="They wait in the switch", expert="Buffered"), False)],
                               dict(novice="The chip has its own copy of the map and needs nobody to read it.",
                                    standard="The table is in the chip, and stopping bgp doesn't touch it.", expert="The FIB stays programmed."))),
        beat(SIGNATURE_STEP_ID, "The chip keeps its map", "The part for routes is replaced", ["bgp", *_CHIP], dict(
            novice="The room for routes at the lower left is grey. The part has been taken out, and a corrected one is being put in. Now look downstairs. All forty squares are still green, and the packets run on. The chip got its map long ago and needs nobody to read it aloud. So a fault can be mended on a Tuesday at noon, and "
                   "the people on the network never hear of it.",
            standard="Bgp is being replaced, and the chip still has all 40 places in its table. The packets go on. The software fills the table, and the chip uses it alone, so the one who fills it can be away for a while. That turns a night's work into a repair at noon.",
            expert="bgp swapped with the FIB intact: forwarding unaffected, peers held by graceful restart."), whole=True, ms=36_000),
        beat("an-old-map", "An old map", "In that minute, a neighbour goes away", ["bgp", *_CHIP], dict(
            novice="But the map can get old. In the same minute a neighbouring switch goes dark, and ten places lay behind it. Nobody is there to cross them out. The chip sends their packets into nothing until the part for routes is back.",
            standard="If a neighbour fails while bgp is away, its ten places stay in the table, and their packets are lost. The method is safe for as long as nothing changes, so keep the restart short.",
            expert="Stale FIB: 10 of 40 prefixes blackholed until bgp is back."), whole=True),
        beat("the-hand-on-the-chip", "Three parts are different", "The part that gives the chip its orders", ["swss", "syncd", "database", *_CHIP], dict(
            novice="Two rooms on the right are grey, and downstairs everything has stopped. These two look after the chip itself. When they start again, they wipe the table and write it from the beginning. With the database it is the same. So seven parts can go at noon, and three have to wait for the night.",
            standard="Swss takes syncd along, and syncd sets the chip up anew. The table is empty and nothing passes, with eight of ten parts running. The database belongs to the same group. For these three, plan a stop.",
            expert="swss, syncd, database: ASIC re-init, traffic down. Maintenance window or MLAG peer."), whole=True, ms=26_000),
        beat("the-old-way", "The old way", "The whole switch, the fast way", ["software", "hardware"], dict(
            novice="Last, the whole switch starts again. Even the fast way keeps the cables silent for 25 to 30 seconds. For a shop that is empty at night, this is still the simplest repair. The ten rooms are worth it for those whose network is never empty.",
            standard="A fast restart of everything costs 25 to 30 seconds of traffic. Where nobody works at night, that is the simpler way. The separate parts pay off where there is no night.",
            expert="fast-reboot: 25 to 30 s. Fine with a window; containers matter without one."), whole=True, ms=24_000),
    ],
)
