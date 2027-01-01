"""The E3224F-ON's tour: fibre reaches the last outpost, and the cameras stay dark."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "a-line-and-no-light"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk over a factory site, to see what a glass fibre brings to a far gate and what it doesn't.",
            standard="Seven stops over a works site: copper near the house, fibre beyond it, and the question of who feeds the cameras.", expert="E3224F-ON: reach without PoE."),
    beats=[
        beat("the-fibre-switch", "A box for glass", "A switch for glass", ["switch"], dict(
            novice="In the middle is the main house, and in its cellar stands the switch this tour is about. It has 24 sockets for glass fibre, thin threads that carry light. On the left is what lies near "
                   "the house, on the right what lies far away.",
            standard="The E3224F-ON stands in the main house: 24 sockets for fibre and none for copper. To the left is everything within 100 m, to the right everything beyond.",
            expert="E3224F-ON at the MDF. Near left, far right."), ms=22_000),
        beat("its-copper-sister", "Its neighbour in the cellar", "A second switch and a battery", ["copper-switch", "battery"], dict(
            novice="Above it stands another box, for ordinary copper cables. That one sends electricity along with the data. A battery stands by for both of them.",
            standard="The second switch takes copper cables and sends up to 30 W down each. A battery backs up both.", expert="PoE sister plus UPS."), ms=18_000),
        beat("six-are-easy", "Six are easy", "Copper to everything near", ["near-cameras", "copper-switch", "far-cameras"], dict(
            novice="Six cables, and six cameras are on. The cable brought everything they needed. The eighteen on the right are too far away for copper, and that is what the fibre is for. In "
                   "August a fibre reaches every one of them.",
            standard="Copper serves the six near outposts with data and power. The 18 others lie beyond its 100 m, and fibre will reach them in August.", expert="6 on PoE. Fibre next for 18."), whole=True, ms=24_000,
             question=question(L, dict(novice="One of these cameras is three kilometres away, and now a fibre from this switch has reached it. What else does it need before it shows a picture?",
                                       standard="A camera three kilometres away gets a fibre from this switch. What else does it need?", expert="3 km fibre link up. What is missing?"),
                               [(dict(novice="Nothing, it comes on like the six near ones", standard="Nothing", expert="Nothing, link up is enough"), False),
                                (dict(novice="Electricity from a socket out there", standard="Electricity on the spot", expert="Local power"), True),
                                (dict(novice="A second fibre that brings the electricity", standard="A second fibre for the power", expert="A second strand for power"), False)],
                               dict(novice="A fibre is made of glass and carries light. No electricity gets through it, and a second one would not change that.",
                                    standard="Glass carries light and no current, however many fibres there are. The power has to be there already.", expert="No PoE over fibre."))),
        beat(SIGNATURE_STEP_ID, "A line, and no light", "Fibre to all the others", ["switch", "far-cameras", "near-cameras"], dict(
            novice="All eighteen far places now have a line to the house, and nothing on this site is out of reach any more. On the plan it looks finished. Now count the green cameras. There are six, as "
                   "there were in May. The eighteen orange ones have a perfect line to the cellar and no electricity to use it with. A summer of digging, and not one picture more.",
            standard="Every outpost is connected, and the number of working cameras hasn't changed. The six on copper get their power from the house. The 18 on fibre get data, and stay dark until somebody brings "
                     "electricity.",
            expert="24 of 24 linked, 6 of 24 working. Reach isn't power."), whole=True, ms=36_000),
        beat("the-electrician", "The other half of the work", "The electrician has been to most of them", ["mains", "far-cameras"], dict(
            novice="An electrician goes from place to place. Fourteen have a socket now, and fourteen cameras come on. This bill was not on the list when the switch was bought.",
            standard="14 sockets, 14 more cameras. The electrician is the other half of the price, and four outposts are still waiting.", expert="14 of 18 powered locally."), ms=20_000),
        beat("dark-at-the-gate", "Dark at the wrong moment", "The electricity fails at the gate", ["mains", "far-cameras"], dict(
            novice="One night the electricity fails at the gate. The camera at the gate goes off, just when someone would like to see who is there. The battery in the cellar can't help it.",
            standard="A power failure at one outpost takes its camera, although the line and the switch are fine. The battery in the house has no way to reach it.", expert="Local fault, local loss."), whole=True, ms=20_000),
        beat("the-street", "What the battery reaches", "The whole street goes dark", ["battery", "near-cameras", "far-cameras"], dict(
            novice="In the storm the whole street is dark. The six near cameras go on, fed by the battery through their copper cables. All the far ones are off. So use copper wherever it reaches, and plan a socket, "
                   "and perhaps a battery, for every place where it doesn't.",
            standard="The battery carries both switches and the six cameras on copper. The 18 on fibre are off. Copper where it reaches, then, and for each fibre a socket and perhaps a battery on the list.",
            expert="UPS covers PoE sites only. Budget local backup per fibre site."), whole=True, ms=28_000),
    ],
)
