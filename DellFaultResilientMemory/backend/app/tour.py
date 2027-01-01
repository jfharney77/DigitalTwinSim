"""The Fault Resilient Memory tour: the same spot twice, and then a spot next to it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-house-not-the-guests"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short visit to a house with forty rooms, to see what a second foundation is good for.",
            standard="Seven stops with a server's memory: a fault without the copy, the same fault with it, and one that it doesn't cover.", expert="FRM: fault inside and outside the mirrored zone."),
    beats=[
        beat("forty-rooms", "Forty rooms on one footing", "Forty machines on one program", ["machines", "hypervisor"], dict(
            novice="Think of this server as a house. The forty squares are its rooms, and each is a computer that exists only as a program. Under them all lies one small program, the hypervisor. It is the floor they stand on.",
            standard="Forty virtual machines, drawn as rooms, and under them the hypervisor, the one program that carries them all.",
            expert="40 VMs over one hypervisor."), ms=20_000),
        beat("a-bad-spot", "Memory breaks now and then", "Now and then a spot of memory breaks", ["memory"], dict(
            novice="This is all the memory of the server, 8 gigabytes to a square. Now and then a tiny spot in it can't be read any more, like the orange one. Mostly the memory helps itself. Sometimes it can't.",
            standard="All 512 GB, 8 to a square. Most errors are corrected without a trace. A few can't be, and then it matters whose spot it was.",
            expert="Uncorrectable errors: rare, and costly by location."), ms=20_000),
        beat("the-house-goes-dark", "One spot, forty machines", "A spot breaks under the hypervisor", ["footing", "hypervisor", "machines"], dict(
            novice="Here the bad spot lies under the hypervisor. The program stops, and all forty rooms are dark at once. There was nothing wrong with any of them.",
            standard="The spot belonged to the hypervisor. It stops, and forty healthy machines stop with it.",
            expert="UE in the hypervisor: host down, all 40."), whole=True, ms=22_000),
        beat("a-second-footing", "A second footing", "The setting is turned on", ["footing", "copy", "memory", "setting"], dict(
            novice="Now the setting is turned on. The yellow part of the memory is kept a second time, in blue, and the hypervisor moves into the yellow part. The green squares, where the forty live, are as they were.",
            standard="With the setting on, 64 GB are kept twice, yellow and blue, and the hypervisor lives there. The other 384 GB are ordinary memory.",
            expert="64 GB zone plus mirror, 384 GB unmirrored."), whole=True, ms=22_000),
        beat("the-same-spot", "The same spot, and nobody notices", "The same spot breaks again", ["footing", "copy", "hypervisor", "machines"], dict(
            novice="The same spot breaks again. The blue copy steps in, and every room stays lit.",
            standard="The same fault in the same place. The copy answers, and all forty run on.",
            expert="UE in the zone, served from the mirror. 40 of 40."), whole=True, ms=24_000,
             question=question(L, dict(novice="The setting is on. Now a spot breaks in the memory of one of the forty machines. What protects that machine?",
                                       standard="The setting is on, and a spot breaks inside one virtual machine. What protects that machine?", expert="FRM on, UE in a guest page. What covers it?"),
                               [(dict(novice="The blue copy, because the setting is on", standard="The copy", expert="The mirror"), False),
                                (dict(novice="Nothing, because only the program underneath is kept twice", standard="Nothing: the copy is for the hypervisor", expert="Nothing, guest pages are unmirrored"), True),
                                (dict(novice="The second processor, which takes over", standard="The other processor", expert="The other socket"), False)],
                               dict(novice="Only 64 of the 512 gigabytes have a copy, and the hypervisor lives in them. The machines live in the rest.",
                                    standard="The copy covers the 64 GB of the hypervisor. The machines are in ordinary memory, which is there once.", expert="The mirror covers the zone only."))),
        beat(SIGNATURE_STEP_ID, "The house, and not the guests", "A spot breaks in one of the rooms", ["machines", "memory", "hypervisor"], dict(
            novice="Look for the orange square among the green ones. This spot belonged to one of the forty, and for that there is no copy. The room is lost, and somebody has to start it again. The other 39 stay lit if all goes "
                   "well. The setting insures the house. It was never meant for the guests.",
            standard="The orange square is in ordinary memory, and nothing there is kept twice. One machine is lost. If the fault is caught in time the other 39 run on, and if not, the whole server can still stop. What is "
                     "insured is the house and not the guests.",
            expert="UE in unmirrored guest memory: one VM killed at best, host down at worst."), whole=True, ms=36_000),
        beat("the-bill", "What it costs every day", "Put right, and what it costs", ["usable", "copy", "setting"], dict(
            novice="The copy costs 64 gigabytes that were paid for and can't be used, and it needs one of the dearer licenses. For forty small machines that is a good trade. For one large one it isn't. Try both kinds of fault in "
                   "the panel under the map on the first page.",
            standard="64 of 512 GB, every day, and a larger VMware license. That is a good trade for many small machines and a poor one for a single large one. The panel under the map lets you move the fault about.",
            expert="12.5% of DRAM plus the license. Worth it with many guests, less so with one."), whole=True, ms=26_000),
    ],
)
