"""The Pro Rugged 10's tour: up to the week in which it rains, and what that costs."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-rain-closes-the-other-holes"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk round a tablet for bad weather, to see why one small choice on the order form matters so much.",
            standard="Seven stops round the Pro Rugged 10, up to the week in which it rains.", expert="Pro Rugged 10: one bay against IP66."),
    beats=[
        beat("few-openings", "A tablet with few openings", "A tablet for bad weather", ["tablet", "sockets"], dict(
            novice="This is a tablet for people who work outdoors. Water and dust must stay out, so it has few openings. The sockets at its side are under covers that click shut.",
            standard="The Pro Rugged 10, sealed to IP66. Its three USB sockets are at the side, under covers with seals.",
            expert="Pro Rugged 10, IP66, side I/O under gasketed covers."), ms=20_000),
        beat("one-bay", "One bay in the top edge", "One bay, five things to put in it", ["bay", "module-scanner", "module-blank", "module-headset", "module-usb", "module-network"], dict(
            novice="In the top edge is one bay. Above it you see the five things that fit: a scanner, a blank plate, and sockets for a headset, for USB and for a network cable. You choose one when you order.",
            standard="One bay takes one of five modules, and the order form asks which. On the tablet before this one, changing it later was a job for a technician.",
            expert="One bay, five modules, chosen at order."), whole=True),
        beat("the-week", "A hundred things to do", "One week of work", ["week"], dict(
            novice="The squares are an invented week: sixty barcodes to read, twenty-five jobs with a network cable and fifteen calls with a wired headset.",
            standard="An invented week of 100 tasks: 60 scans, 25 jobs at a network socket, 15 calls on a wired headset.",
            expert="Demand: 60 scan, 25 RJ45, 15 headset."), ms=18_000, whole=True),
        beat("scanner-in", "With the scanner, everything gets done", "Ordered with the scanner", ["bay", "week", "sockets"], dict(
            novice="The scanner goes into the bay and does the yellow squares. Adapters in the open side sockets do the blue ones. The weather is dry, and all hundred tasks are done.",
            standard="With the scanner fitted, 60 tasks are done from the bay and 40 with adapters at the side. All 100 are done.",
            expert="Dry: 60 bay, 40 adapter."), whole=True, ms=26_000,
             question=question(L, dict(novice="Now it pours with rain, and the same person has to plug in a network cable. What works?",
                                       standard="The scanner is in the bay. A network cable has to be plugged in, and it is pouring. What works?", expert="Scanner fitted, heavy rain, RJ45 job: what works?"),
                               [(dict(novice="The adapter in the USB-C socket at the side", standard="The adapter at the USB-C socket", expert="USB-C to RJ45 adapter"), False),
                                (dict(novice="Nothing, for as long as the cover has to stay shut", standard="Nothing, while the cover has to be shut", expert="Nothing until the cover may open"), True),
                                (dict(novice="The opening in which the scanner sits", standard="The scanner's bay", expert="The occupied bay"), False)],
                               dict(novice="The adapter needs an open cover, and an open cover lets the rain in. The bay already holds the scanner.",
                                    standard="An adapter needs an open cover, and the seal only works when the cover is shut. The bay is taken.", expert="Side I/O and the seal exclude each other; the bay is occupied."))),
        beat(SIGNATURE_STEP_ID, "The rain closes the other openings", "The same tablet, and it rains", ["weather", "sockets", "bay", "week"], dict(
            novice="It rains, and the covers at the side are shut. Every adapter is useless now. The scanner in the top edge carries on, so sixty tasks get done. Forty squares go dark. It is the same tablet and the same work. In the dry it could do everything, "
                   "and in the rain it can do what somebody chose on a form months ago.",
            standard="With the covers shut, no adapter can be plugged in. 60 tasks are done and 40 are not. In dry weather this tablet does everything. In the rain it does what is in its bay, and that was settled on the order form.",
            expert="Covers shut: 40 adapter tasks lost. Wet capability equals the module chosen at order."), whole=True, ms=36_000),
        beat("a-second-tablet", "What another bay costs", "A second tablet is bought", ["bay", "bay-2", "week", "tablet-2"], dict(
            novice="A tablet has only one bay, so a second bay means a second tablet. It brings the wet week to eighty-five. It also costs another three thousand dollars and has to be carried. A separate scanner that works by radio may be the cheaper way.",
            standard="Another bay comes only with another tablet: 85 tasks in the rain, $6,268.18 for the two before modules. A Bluetooth scanner beside a tablet with the network socket would be cheaper.",
            expert="Second unit: 85 wet, $6,268.18 plus modules. A Bluetooth scanner plus the RJ45 module is cheaper."), whole=True, ms=28_000),
        beat("dry-again", "And when the sun comes back", "The sun is back", ["weather", "week"], dict(
            novice="In dry weather one tablet would have been enough. So before you order, count the wet days and ask what has to work on them. Then try your own order in the panel on the first page.",
            standard="In the dry the second tablet is hardly needed. Order for the wet days: what has to work then goes in the bay.",
            expert="Size the bay for wet days; adapters cover the rest."), whole=True, ms=20_000),
    ],
)
