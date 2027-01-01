"""The laptop's tour: up to the open case with nothing to add, and what would have helped."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "open-and-nothing-to-add"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short look at a small line on an order form, and at what it means five years later.",
            standard="Seven stops from the order form to year 5, on a laptop whose memory is soldered on.", expert="Soldered memory as a five-year forecast."),
    beats=[
        beat("the-order-form", "A small line on the form", "One line on the order form", ["order-16", "order-32", "order-64"], dict(
            novice="On the right is the order form for a thin office laptop. It asks how much memory it should have. Sixteen gigabytes are included, and more costs extra. The buyer leaves the line as it is.",
            standard="The order form offers 16 GB at no extra cost, 32 for $540 and 64 for $1,610. The buyer keeps 16.", expert="16 base, +$540, +$1,610."), ms=20_000),
        beat("under-the-cover", "Under the cover", "What is under the cover", ["memory", "processor", "drive", "usb"], dict(
            novice="Here is the laptop from below. The memory sits beside the processor. It is the workbench on which everything lies that the laptop is busy with. The drive on the right is the cupboard.",
            standard="Memory, processor, drive and ports on the main board. Memory holds the work in hand, the drive holds the files.", expert="SoC, on-board LPDDR5X, M.2, modular USB-C."), whole=True),
        beat("plenty", "Year 1", "Year 1, and plenty to spare", ["year-1", "memory"], dict(
            novice="In the first year twelve squares are in use and four are spare. The dark squares are the memory that wasn't ordered. Nothing here looks like a mistake.",
            standard="12 of 16 GB in use. The unbought half is dark, and nobody misses it.", expert="12 of 16."), whole=True, ms=20_000),
        beat("running-short", "Year 4", "Year 4, and four are missing", ["year-4", "memory", "drive", "processor"], dict(
            novice="Three years later the programs want more than the bench can hold. The laptop carries four gigabytes to the cupboard and back, all day long. It is still sound in every part, and it has "
                   "become slow. So somebody calls a technician.",
            standard="20 GB wanted, 16 there. Four go to the drive and back, and the processor waits. Every part is sound. A technician is called.", expert="4 GB paged. Support ticket opened."), whole=True, ms=26_000,
             question=question(L, dict(novice="The laptop is short of memory, and a technician is on the way. What can they do about it?",
                                       standard="In year 5 the laptop lacks 8 GB. What will help?", expert="8 GB short in year 5: remedy?"),
                               [(dict(novice="Put in another memory stick", standard="A memory module", expert="Add a module"), False),
                                (dict(novice="Put in a larger drive, so that more fits", standard="A larger drive", expert="Bigger SSD"), False),
                                (dict(novice="Nothing. It had to be ordered on the first day", standard="Neither. It had to be chosen on the first day", expert="None in the field"), True)],
                               dict(novice="The memory is melted onto the board, and there is no place for more. A larger drive is still a drive, and as slow.",
                                    standard="There is no socket for a module. A larger drive holds more and is as slow as before.", expert="Soldered; SSD capacity doesn't cut page latency."))),
        beat(SIGNATURE_STEP_ID, "Open, and nothing to add", "The case is open, and there is nothing to add", ["technician", "memory", "usb"], dict(
            novice="The case is open and the screwdriver is in the hand. On the left, the USB-C sockets come out. On the right, the drive comes out. In the middle, where the trouble is, there is no screw. The "
                   "memory is one piece with the board. This was decided in a second, five years ago, on a form.",
            standard="The green lines lead to what a screwdriver can change: ports and drive. The orange one ends at the memory, which is soldered. The only moment to choose it was on the order form.",
            expert="Ports and SSD are field-replaceable. The bottleneck isn't."), whole=True, ms=36_000),
        beat("the-other-laptop", "What 540 dollars would have done", "The same year, ordered with 32", ["order-32", "memory", "way-out"], dict(
            novice="The same laptop, the same year, ordered with twice the memory. Nothing goes to the drive. It cost 540 dollars more on the first day, and a new laptop now costs at least 2,301. But be "
                   "careful: these years are a story. If your programs don't grow, the money is gone for nothing.",
            standard="With 32 GB everything fits. $540 then, or $2,301 now. The forecast is this twin's own, though. With a steady need, 16 GB last, and the $540 are wasted. Try your own numbers under the map.",
            expert="$540 against $2,301: break-even at 23.5%. The growth path is assumed."), whole=True, ms=30_000),
    ],
)
