"""The Z9864F-ON's tour: up to the step where the ports run out, and the way round it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "ports-run-out-first"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a very fast switch, to find out why some of its sockets can never be used.",
            standard="Seven stops through the Z9864F-ON, up to the point where its ports run out before its speed.", expert="Z9864F-ON: breakout against the port cap."),
    beats=[
        beat("the-whole-switch", "A switch, front on the left", "Power and air first", ["psu-1", "psu-2"], dict(
            novice="This is a network switch, drawn as blocks. Cables go in on the left, power on the right. It is as tall as two shelves of a rack and moves more data "
                   "in a second than a laptop's drive could hold.",
            standard="The PowerSwitch Z9864F-ON, 2U tall, with its cages on the left and its fans and supplies on the right. Both supplies have just come on.",
            expert="Z9864F-ON, 2U, ports left. PSUs up."), ms=20_000),
        beat("one-chip", "Every cage leads to one chip", "One chip behind every cage", ["cages", "chip"], dict(
            novice="The grid is the 64 sockets on the front, called cages. All of them lead to the one chip beside them. The chip moves the data, and it also has to keep "
                   "a list of every port in use.",
            standard="64 cages of 800 Gb/s, all wired to one 51.2 Tb/s chip. The chip has a second limit besides speed: Dell runs it with at most 320 ports.",
            expert="64 × 800G on one TH5. Second constraint: 320 ports."), whole=True),
        beat("whole-cables", "One cable to a cage", "Every cage whole", ["cages", "uplinks", "port-counter"], dict(
            novice="With one thick cable in each cage, 64 ports are in use. The bar at the bottom counts them. It has 320 places and is one fifth full.",
            standard="Unsplit, the switch uses 64 of its 320 ports and all of its speed.", expert="Unsplit: 64 of 320 ports, full rate."), whole=True, ms=20_000),
        beat("cut-in-four", "Cut in four, and nothing is lost", "Cut in four", ["cages", "servers", "port-counter"], dict(
            novice="Now a splitting cable in every cage gives four slower ports. There are 256 ports, and every cage is lit. The counting bar is getting full, though.",
            standard="Four ports of 200G to a cage: 256 ports, no speed lost, and the counter at 80%. One more halving is on the price list.",
            expert="4× everywhere: 256 ports, full rate. Next: 8×."), whole=True, ms=26_000,
             question=question(L, dict(novice="Next, every cage should be split into eight. How many of the 64 cages can be used?",
                                       standard="All 64 cages are to be split into eight 100G ports. How many can be lit?", expert="8× on all 64: how many cages light?"),
                               [(dict(novice="All 64, because each one can be split into eight", standard="64", expert="All 64"), False),
                                (dict(novice="40, because the switch stops counting at 320", standard="40", expert="40, at the cap"), True),
                                (dict(novice="32, because eight ports are half as fast as four", standard="32", expert="Half: 32"), False)],
                               dict(novice="Forty cages with eight ports each make 320, and the switch can't count any further.",
                                    standard="320 ports divided by eight is 40 cages. The other 24 have no port numbers left.", expert="320 / 8 = 40."))),
        beat(SIGNATURE_STEP_ID, "The ports run out first", "Cut in eight, and the ports run out", ["cages", "port-counter"], dict(
            novice="Look at the bottom of the grid. After forty cages the counting bar is full. The last twenty-four cages work perfectly, but there is no number left to "
                   "give them, so nothing can be plugged in. The switch still has speed to give. It has run out of ports.",
            standard="Forty cages in eighths use all 320 ports. The other 24 are dark, and 19.2 of the 51.2 Tb/s goes with them. The switch has run out of ports with "
                     "more than a third of its speed unsold.",
            expert="40 × 8 = 320. 24 cages, 19.2 Tb/s, 37.5% stranded: port-bound, not bandwidth-bound."), whole=True, ms=36_000),
        beat("leave-some-whole", "The way out, and its price", "Leave some whole", ["cages", "servers", "uplinks"], dict(
            novice="Here 36 cages are split into eight and 28 are left alone, in blue. Now every cage is lit. It costs thirty-two places for servers, and the switch above "
                   "has to be fast enough for the blue cables.",
            standard="With 36 cages split and 28 whole, 316 ports light all 64 cages. It gives up 32 server ports, and it needs an 800G switch above. Try other splits "
                     "under the map on the first page.",
            expert="36 × 8 + 28 = 316: nothing stranded, 32 fewer hosts, 800G spine required."), whole=True, ms=26_000),
    ],
)
