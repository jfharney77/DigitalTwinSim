"""The R940's tour: five shared beats round a server with an upstairs."""

from __future__ import annotations

from twinkit.poweredge_tour import build, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L
from .machine import C

SIGNATURE_STEP_ID = "two-more-sockets-on-a-second-floor"
_GROUND = ["cpu1", "cpu2", "dimm-1a", "dimm-1b", "dimm-2a", "dimm-2b"]
_UPPER = ["pem", "cpu3", "cpu4", "dimm-3a", "dimm-3b", "dimm-4a", "dimm-4b"]

TOUR_RESPONSE = build(
    L, C, ANATOMY, simulate(), outside=("bay", "backplane"),
    intro=L(novice="A short walk through a server that starts with two processors and ends with four, without getting any bigger.",
            standard="A walk through the R940, ending with its processor expansion module.", expert="R940 walk-through; ends at the PEM."),
    sources=ANATOMY.sources,
    setup=dict(
        id="ground-floor-only", title="Two processors, and empty air above", at="Two processors on the ground floor", regions=_GROUND,
        script=dict(
            novice="The server is running on two processors, with 24 places for memory around them. This is the whole ground floor, and there is no space left on it. The owner needs a "
                   "database that will not fit in 24 sticks.",
            standard="Two processors and 24 memory slots fill the system board. The owner's database needs more slots than that, in one machine.",
            expert="Planar full: 2S, 24 DIMMs. Demand: more slots, one image."),
        question=question(L, dict(novice="How does this server make room for more memory?", standard="How does the R940 add memory slots beyond the board's 24?", expert="Where do slots 25 to 48 come from?"),
            [(dict(novice="A memory box is connected with a cable", standard="An external memory enclosure", expert="External memory box"), False),
             (dict(novice="A second level goes on top, with two more processors and their memory", standard="A module above the board adds two processors and their slots", expert="PEM: 2 CPUs + 24 DIMMs"), True),
             (dict(novice="Each place takes two sticks instead of one", standard="Each slot is split in two", expert="Slot doubling"), False)],
            dict(novice="Memory in this generation always belongs to a processor. More places for memory means more processors, and the only room left is upwards.",
                 standard="Slots hang off a processor's memory channels, so more slots needs more processors, and the only free space is above.", expert="DIMM slots are socket-bound; go vertical."))),
    signature=dict(
        id=SIGNATURE_STEP_ID, title="A server with an upstairs", at="The second floor is lowered in", regions=_UPPER,
        script=dict(
            novice="The power is off, and a tray has been lowered in by its handle until it clicked. It carries two more processors and 24 more places for memory. The ledger goes from 24 to 48. "
                   "Our drawing puts the two floors side by side so you can see both. In the real machine this one lies on top of the other. That is why Dell shows two pictures on its page, and "
                   "why the first two processors are missing from one of them: they are underneath.",
            standard="The processor expansion module is in: processors 3 and 4 and 24 more slots, seated over processors 1 and 2. The ledger's second row goes from none to 24. The drawing "
                     "shows the floors side by side. In the machine one covers the other, so Dell's page has two pictures, and each hides something the other shows. Compare them with the tabs "
                     "beside the drawing.",
            expert="PEM seated: CPU3, CPU4, +24 DIMMs = 48. The map unstacks the floors; Dell needs two figures.")),
    closing=dict(
        novice="Four processors and 48 places for memory, in the same three shelves. To the operating system it is one computer. To a careful programmer it is four neighbours.",
        standard="Four processors and 48 slots in 3U, as one system image with four memory nodes.",
        expert="4S, 48 DIMMs, one image, 4 NUMA nodes."))
