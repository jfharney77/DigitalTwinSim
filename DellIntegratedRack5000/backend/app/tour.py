"""The IR5000's tour: what the usual width is good for, and what it costs."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nothing-left-that-does-not-fit"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around a steel frame for computers, to find out why somebody would choose one that holds fewer graphics cards.",
            standard="Seven stops at a 19-inch rack for graphics servers, with a 21-inch one beside it.", expert="IR5000 against IR7000: density and mixed use."),
    beats=[
        beat("a-frame", "A frame with 48 places", "A frame with 48 places", ["rack"], dict(
            novice="In the middle is a rack, a steel frame that computers are pushed into from the front. Each stripe is one place. There are 48 of them, and all are empty now.",
            standard="The IR5000 is the rack in the middle, 48 units high and 19 inches wide. A stripe is one unit.",
            expert="IR5000, 48U, EIA width."), ms=16_000),
        beat("eight-cards-twice", "The same eight cards, twice", "The same eight cards, tall or flat", ["water-server", "flat-server", "wide-rack", "rack"], dict(
            novice="A computer for AI has eight big graphics cards. At the top left you see how tall it is for this rack. The flat one, right of the middle, holds eight cards too, but it is made for the wider rack at the far right. It is "
                   "34 mm lower, because its cards have more room beside each other.",
            standard="Eight cards take 174.3 mm in this width and 140.5 mm in the 21-inch rack on the right. The wide rack gains height.",
            expert="8 GPUs: 174.3 mm at 19 inches, 140.5 mm at 21."), whole=True),
        beat("seventy-two", "72 cards in 36 places", "Nine graphics servers go in", ["water-server", "rack", "cards"], dict(
            novice="The first firm wants nothing but AI. It pushes in nine of the tall servers. That makes 72 cards, and 12 places are still free.",
            standard="Nine servers of 4 units bring 72 cards and leave 12 units.",
            expert="9 x 4U, 72 GPUs, 12U free."), whole=True, ms=16_000),
        beat("the-rest-of-it", "Then what the servers need", "Switches and the cooling unit follow", ["network", "rack"], dict(
            novice="Below them come the switches and a pump for the water, in blue. That is one way to use this rack. Next comes a university. It needs only four of the big servers, and they take 16 places.",
            standard="Switches and the cooling unit take nine units more, in blue. Next is a university that buys four graphics servers and no more. They take 16 units.",
            expert="+9U of fabric and CDU. Next: four nodes, 16U."), whole=True, ms=26_000,
             question=question(L, dict(novice="Thirty-two places are left. What can the university put there without any extra part?",
                                       standard="What can go into the other 32 units as it is?", expert="What fits the remaining 32U natively?"),
                               [(dict(novice="Only more graphics servers, because the rack is made for them", standard="Only more graphics servers", expert="GPU nodes only"), False),
                                (dict(novice="The switches, the storage and the old servers it already has", standard="Its own switches, storage and old servers", expert="Any existing EIA gear"), True),
                                (dict(novice="Nothing, until it buys adapters", standard="Nothing without adapters", expert="Nothing natively"), False)],
                               dict(novice="They are all 19 inches wide, and so is this rack. Adapters would be needed in the wider one.",
                                    standard="All of it is 19 inches wide, like the rack. The 21-inch rack is the one that needs adapters.", expert="EIA gear in an EIA rack."))),
        beat(SIGNATURE_STEP_ID, "Everything it owns fits", "AI and everyday machines in one rack", ["rack", "ordinary", "network", "adapter"], dict(
            novice="Look at the blue stripes. There are thirty, and they are things the university had before: disks, switches, servers for mail and files. They slid in beside the graphics servers as if nothing had "
                   "changed. Nothing it owns was left standing in the hall. In the lower middle you can see what would happen in the wide rack. There the same old server is too narrow and needs an adapter.",
            standard="Four graphics servers in yellow and 30 units of the university's own machines in blue, all in one rack. Nothing had to be adapted and nothing was left over. That is what 19 inches is good for. In the "
                     "21-inch rack each of the blue machines would need an adapter.",
            expert="16U of GPU nodes and 30U of existing gear in one EIA rack, no adapters. The IR7000 can't do that natively."), whole=True, ms=36_000),
        beat("the-price", "What it costs", "The newer cards come in tall boxes", ["air-server", "rack", "wide-rack", "flat-server"], dict(
            novice="Now the price. The newer cards come with water cooling for the wide rack only. For this one there is a big box with fans, at the left. Four of them fill 40 places for 32 cards, and the old machines have to "
                   "move out. In the wide rack the same number of cards takes only the few yellow stripes at the top.",
            standard="The newer cards with water cooling are sold for the wide rack. In this width four air-cooled servers take 40 units for 32 cards, against 12 units on the right. Heat may allow fewer still.",
            expert="B300 at 19 inches: 10U air-cooled, 40U for 32 GPUs, against 12 OU liquid."), whole=True, ms=26_000),
        beat("the-rack-stays", "The rack outlives them", "Years later the rack stays", ["rack", "ordinary"], dict(
            novice="Years later the graphics servers are gone. The rack is still useful, because the next ordinary servers are as wide as the last ones. If your hall is full of one kind of AI machine, take the wide rack. If it "
                   "holds a bit of everything, take this one. You can fill it yourself under the map on the first page.",
            standard="The graphics servers have been retired and the rack is full again with ordinary machines. For a hall with one kind of machine the wide rack is better. For a mixed hall this one is.",
            expert="Reuse after GPU retirement. Homogeneous halls: IR7000. Mixed: IR5000."), whole=True),
    ],
)
