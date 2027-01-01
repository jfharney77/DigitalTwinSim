"""The packing job's tour: nothing gets smaller, there is more room, and deleting has a catch."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nothing-smaller-more-room"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a file server that finds room for you without making a single file smaller.", standard="Seven stops at a PowerScale that packs ten million small files, and what happens when some are deleted.",
            expert="SFSE: before, after, fragmented, defragmented, replicated."),
    beats=[
        beat("one-small-file", "One small file", "One small file, kept three times", ["files", "copy-1", "copy-2", "copy-3"], dict(
            novice="At the top left is one small file, a picture. The system keeps it three times on different disks, so that nothing is lost if two of them break. That is safe, and it is the dearest way of being safe.",
            standard="A file of 24 KB is kept as three whole copies, because it is too small to be cut into pieces. It takes 72 KB.", expert="24 KB file, 3× mirror, 72 KB."), whole=True, ms=20_000),
        beat("a-box-in-slices", "A box in ten slices", "A box that can be cut", ["box"], dict(
            novice="This is how large things are kept. The box is cut into ten slices on ten different disks. The two blue ones are calculated from the other eight. If any two slices are lost, they can be worked out again. That is just as safe as three "
                   "copies, and it costs only a quarter more.",
            standard="Something large is cut into slices, with two calculated ones for protection. Two may be lost, as with three copies, and it takes a quarter more room and not three times as much.", expert="8+2 FEC: two failures, 1.25×."), whole=True, ms=24_000),
        beat("ten-million", "Ten million of them", "Ten million small files have arrived", ["disks", "files"], dict(
            novice="Now ten million small files have come in. Yellow is the files. Blue is their second and third copies. There isn't one free square left. Tomorrow night a job will put the small files into large boxes, as they are.",
            standard="240 GB of small files fill 720 GB of disk. The next night a job packs them into containers.", expert="240 GB logical, 720 physical, full. SFSE runs next."), whole=True, ms=26_000,
             question=question(L, dict(novice="After that night more than half of the space is free. Why?", standard="After packing, more than half of the disk space is free. Why?", expert="58% freed. Mechanism?"),
                               [(dict(novice="The files were squeezed and are now smaller", standard="The files were compressed", expert="Compression"), False),
                                (dict(novice="They no longer need two whole copies each", standard="They no longer need two extra copies each", expert="FEC in place of 3× mirrors"), True),
                                (dict(novice="Files that were there twice were thrown out", standard="Duplicates were removed", expert="Deduplication"), False)],
                               dict(novice="No file was changed or thrown out. In a large box the files are protected by two calculated slices, and the extra copies can go.", standard="The box is protected as a whole, by calculated slices. The 480 GB of copies become 60 GB of protection.",
                                    expert="480 GB of mirrors become 60 GB of FEC."))),
        beat(SIGNATURE_STEP_ID, "Nothing smaller, and more room", "A night later they are packed", ["disks", "box", "job"], dict(
            novice="Count the yellow squares if you like. There are as many as before, 48 of them. Every file is exactly as large as it was. What has gone is the blue: 96 squares of extra copies have become 12 squares of protection. The files have only been put close "
                   "together, so that they can be looked after together. That made 420 gigabytes of room.",
            standard="The files still take 240 GB, not a byte less. The 480 GB of copies have become 60 GB of protection, and 420 GB are free. The gain comes from lying together and from nothing else.",
            expert="Logical 240 GB unchanged. Protection 480 to 60. 420 GB freed."), whole=True, ms=38_000),
        beat("holes", "The catch", "A quarter of them is deleted", ["disks", "box", "names"], dict(
            novice="A year later a quarter of the files is deleted. The folders show fewer names, but no square has become free. The orange ones are holes in the boxes. A box can't shrink because something was taken out of it.",
            standard="Deleting a quarter frees nothing. The files leave holes in their containers, 60 GB in all, and the free space stays at 420.", expert="25% deleted, 0 GB freed, 60 GB fragmented."), whole=True, ms=24_000),
        beat("tidying-up", "Somebody has to switch it on", "The holes are closed", ["job", "disks"], dict(
            novice="A second job closes the holes. As delivered it is switched off. Turn it on, and the space comes back.", standard="The job that closes the holes is off as delivered. Once it has run, 495 GB are free.",
            expert="Enable defrag: 495 GB free."), whole=True, ms=16_000),
        beat("the-other-town", "And in the other town", "The copy in another town isn't packed", ["second-site", "disks"], dict(
            novice="The copy in the other town knows nothing of all this. The files arrive there one by one and are kept three times again. Packing has to be set up in each place. Under the map on the first page you can try how much may be deleted before the packing "
                   "stops paying.",
            standard="Files reach the second cluster unpacked and take 540 GB there, against 225 at home. Whoever sizes the second one by the first will run out of room.",
            expert="SyncIQ target: 540 GB against 225. Configure SFSE there too."), whole=True, ms=24_000),
    ],
)
