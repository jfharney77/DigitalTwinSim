"""Two sites and the road between them. Every small square is one second of bookings, wherever it is."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("bookings", "application", "The bank's bookings", (2, 2, 20, 9), dict(
        novice="Where the money moves: a hundred bookings every second. The customer gets a receipt at once, before the far building knows anything about it.",
        standard="The bank's program, which writes 100 bookings a second to the first array. Each is confirmed as soon as the first array has it.",
        expert="Host writes to R1, acknowledged locally.")),
    _r("open-set", "array", "The set being filled", (2, 15, 20, 20), dict(
        novice="An open box in the first storage system. Bookings go in for fifteen seconds. One square is one second, a hundred bookings.",
        standard="The set in the memory of the first array that is collecting writes. Fifteen squares, one for each second of the cycle.",
        expert="Capture delta set on R1, 15 s.", ), grid=[5, 3]),
    _r("clock", "timing", "Clock for the next set", (2, 42.5, 20, 10), dict(
        novice="When the bar is full, the box is closed and sent, and a new one is opened. Drawn here to show the time; it isn't a part you could touch.",
        standard="The cycle: 15 seconds unless it is set otherwise. Drawn as a bar, not a part.", expert="Minimum cycle time, 15 s default."), gauge="right"),
    _r("waiting-mode", "transfer", "The other mode: every booking waits for an answer", (30, 2, 42, 9), dict(
        novice="A different way to do it, in blue. Each booking travels to the far building and back before the customer gets a receipt. Nothing can be lost, but "
               "everybody waits for the journey.",
        standard="Dell's synchronous mode, SRDF/S. Each write is confirmed only when the far array has it. Meant for sites less than 200 km apart.",
        expert="SRDF/S: RPO 0, RTT on every write, under 200 km.")),
    _r("road", "transfer", "On the road", (30, 15, 16, 20), dict(
        novice="What has left the first building and not yet arrived. The road is two thousand kilometers long. If the first building is gone, whatever is still in "
               "here is gone as well.",
        standard="The part of the closed set that has not reached the far array. If the line can't keep up, more finished sets wait behind it.",
        expert="Transmit delta set, remaining. Further sets queue on R1."), grid=[5, 3]),
    _r("gate", "chunk", "Arriving at the gate", (54, 15, 18, 20), dict(
        novice="The place at the far building where a box is put together. As long as a square is missing, nothing from here goes into the book.",
        standard="The set being received. It is entered in the far copy in one go, and only when it is complete.",
        expert="Receive delta set on R2. Committed whole."), grid=[5, 3]),
    _r("book", "array", "The far book", (80, 2, 18, 38), dict(
        novice="The copy that counts if the first building is lost. It grows by whole boxes, so there is never a part of one in it. Sixty squares are one minute.",
        standard="The copy on the far array. It moves from one complete set to the next, three rows at a time, and is consistent at each of them.",
        expert="R2 devices, consistent at each apply."), grid=[5, 12]),
    _r("lost", "ledger", "Lost with the fire", (30, 42.5, 16, 10), dict(
        novice="Bookings that customers have a receipt for and the far book doesn't have. A number drawn here; not a part.",
        standard="Confirmed at the first site and missing at the second. A count, not a part.", expert="Actual data loss.")),
    _r("bin", "reclaim", "Thrown away", (54, 42.5, 18, 10), dict(
        novice="A box of which only a part arrived ends up here, even though it is newer than the book.",
        standard="Where a partial set goes when the first site is lost in the middle of a transfer.", expert="Discarded partial receive set.")),
    _r("age", "ledger", "How far the book is behind", (80, 42.5, 18, 10), dict(
        novice="The number of seconds between now and the newest booking in the far book. It isn't a part; it follows from what is in the book.",
        standard="Seconds between the present and the last booking in the far copy: one to two cycles while the line keeps up. A count, not a part.",
        expert="R2 lag. Bounded by two cycles.")),
]

ANATOMY = IdeaAnatomy(
    id="srdf-a", name="SRDF/A for PowerMax", tagline="A copy of a storage array at a site too far away to wait for",
    height=54.5, left_caption="The first site", right_caption="The second site, 2,000 km away",
    kind_labels={"application": "the bank", "array": "storage arrays", "timing": "the clock, not a part", "transfer": "the way between", "chunk": "a set arriving",
                 "ledger": "a count, not a part", "reclaim": "thrown away"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A bank keeps a second copy of its books in a building far away. The bookings are sent there in boxes, one every fifteen seconds, and a box is only entered "
               "in the far book when all of it has arrived. If the first building burns down while a box is on the road, part of it may already be there. The far building "
               "throws that part away. It could be used, and it is newer, but it might hold one half of a payment without the other. So a few seconds are lost, and "
               "everything that is left is right.",
        plain="SRDF/A copies a storage system to a second one far away, in sets of about fifteen seconds. Only a complete set is entered there. If the first site is "
              "lost while a set is on its way, the part that arrived is thrown away. The copy is then a little old, and correct.",
        standard="SRDF/A is the mode in which Dell's PowerMax arrays copy to a site too far away to wait for. Writes are collected for 15 seconds, sent as one set, and "
                 "applied only when the set is complete. If the first site is lost in between, a partial set is discarded, since a part of it could hold one side of a "
                 "payment. At most two cycles are lost.",
        technical="Asynchronous replication in delta sets: capture on the primary, transmit, receive, and apply on the secondary, 15 s by default. R2 is always "
                  "dependent-write consistent at a set boundary. A partial receive set is discarded on loss of R1, and loss is bounded by two cycles while the link keeps up.",
        expert="SRDF/A: set-atomic apply at R2, partial sets discarded, RPO at most two cycles. On PowerMaxOS a slow link queues transmit sets and lag grows."),
    stats=[Stat(label="Cycle", value="15 seconds, by default on the VMAX3"), Stat(label="Most that is lost", value="two cycles, if the line keeps up"),
           Stat(label="Distance", value="any; 2,000 km here"), Stat(label="The mode that waits", value="for less than 200 km"),
           Stat(label="In this story", value="100 bookings a second")],
)
