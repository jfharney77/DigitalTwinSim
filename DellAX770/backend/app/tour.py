"""The AX-770's tour: one hour in which a server and a drive are gone, seen twice."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-last-copy-has-a-twin"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="The story of one evening in a small office, in which two things break at once. Afterwards you see the same evening in an office that had bought less safety.",
            standard="Seven stops through two mirrored servers, up to the hour in which one is off and a drive dies in the other.", expert="Two-node Azure Local: node plus drive."),
    beats=[
        beat("two-servers", "Two servers in a cupboard", "Two servers for one office", ["server-a", "server-b", "switch", "people"], dict(
            novice="A branch office has two servers, one on the left and one on the right. The blue line between them is a cable. Whatever is saved on one goes over it to the other. The people in the office are at the bottom.",
            standard="Two AX-770 servers, joined by a cable that carries every write to both. The office reaches them through a switch.",
            expert="Two nodes, back-to-back storage, clients behind a switch."), ms=20_000),
        beat("sixteen-drives", "Sixteen drives, some room to spare", "Eight drives in each, one kept free", ["drives-a", "drives-b", "room-a", "room-b"], dict(
            novice="Each server has eight drives for the data. They are never filled to the brim. The room of one drive is left free in each, for the day one breaks.",
            standard="Eight drives of 4 TB to a server. Of the 64 TB, 8 are kept free for repairs.",
            expert="16 × 4 TB, one drive of reserve per node."), whole=True, ms=18_000),
        beat("four-times", "Everything four times", "Every piece is kept four times", ["drives-a", "drives-b", "piece", "data"], dict(
            novice="Look for the yellow drives. All four hold the same piece of data, two on the left and two on the right. Every other piece is kept in the same way. That is why 64 terabytes of drives have room for only 14 terabytes of data.",
            standard="The yellow piece lies on two drives in each server, and so does everything else. Two servers that mirror each other, and each one mirrors itself. Of 64 TB, 14 are usable.",
            expert="Nested two-way mirror: 4 copies, 14 TB usable."), whole=True, ms=24_000),
        beat("one-is-off", "One server is switched off", "One server is switched off", ["server-a", "server-b", "people"], dict(
            novice="The left server is off for an update. It takes about an hour. The right one does all the work, and the people at the bottom notice nothing. Now a drive in the right server is about to break.",
            standard="Server A is off for an update, and B serves the office alone. In this hour one of B's drives is going to fail.",
            expert="A in maintenance. B is about to lose a drive."), whole=True, ms=24_000,
             question=question(L, dict(novice="The left server is off, and now a drive with the yellow piece on it breaks in the right one. What do the people notice?",
                                       standard="Server A is off, and a drive in B that holds the yellow piece fails. What do the users notice?", expert="Node A down, one drive fails in B. Client impact?"),
                               [(dict(novice="Everything stops, because the last copy was on that drive", standard="The files are shut: the last copy in reach is gone", expert="Volume offline"), False),
                                (dict(novice="Nothing, because another drive in the same server has it too", standard="Nothing: another drive in B holds the same piece", expert="None: local twin"), True),
                                (dict(novice="Only the files on that one drive are missing", standard="Only the files on that drive are missing", expert="Partial data loss"), False)],
                               dict(novice="The right server keeps everything twice for itself. The broken drive had a twin.",
                                    standard="B mirrors itself, so every piece on the dead drive has a second copy on another drive.", expert="Two copies per node on different drives."))),
        beat(SIGNATURE_STEP_ID, "The last copy has a twin", "In that hour a drive dies", ["drives-b", "piece", "files", "people"], dict(
            novice="The orange drive is dead, and the whole left server is dark. Three of the four copies of the yellow piece are gone. One is left, there on the right, and one is enough. The files stay open and the people go on typing. "
                   "For this one hour the office has paid for all those drives.",
            standard="The orange drive has failed, and server A is dark. Of four yellow copies one is left in reach, and that is enough. Every piece on the dead drive has a twin elsewhere in the same server. A server and a drive are gone, and the "
                     "files are open.",
            expert="One of four copies in reach. Node plus drive, volume online."), whole=True, ms=34_000),
        beat("copied-again", "Back to two copies", "The missing copies are made again", ["drives-b", "room-b", "piece"], dict(
            novice="The right server uses its free room to make the missing copies again, and the yellow piece is on two drives once more. Now the bar is full. A new drive has to come before the next one breaks.",
            standard="The free room takes new copies of everything the dead drive held. The bar is full now, so the drive should be replaced soon.",
            expert="Reserve consumed: 28 of 28 TB."), whole=True, ms=18_000),
        beat("with-two-copies", "The same evening with two copies", "The same hour with only two copies", ["drives-b", "piece", "files", "data"], dict(
            novice="This office kept everything only twice, once in each server. It had room for 28 terabytes and not 14. With the left server off, the broken drive had the only copy, and all the files are shut. So the choice is "
                   "between twice the room and an hour like this. An office with three or more servers has other ways and doesn't need this one.",
            standard="A plain mirror holds 28 TB on the same drives. In the same hour it has no copy of the yellow piece within reach, and all the files are shut. Four copies leave room for half as much data and keep the files open. The choice is made at the start, because it "
                     "can't be changed in place. With three or more servers the question doesn't come up.",
            expert="Plain two-way mirror: 28 TB, offline under the same faults. Not convertible in place."), whole=True, ms=30_000),
    ],
)
