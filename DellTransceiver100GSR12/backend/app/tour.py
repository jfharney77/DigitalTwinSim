"""The SR1.2's tour: from a bundle that is full with one link to the same bundle with six."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "six-links-in-the-same-glass"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk between two rooms and the twelve glass fibres in the wall between them.", standard="Seven stops along twelve fibres, from one link to six.",
            expert="SR1.2 against SR4 on one 12-fibre trunk."),
    beats=[
        beat("two-rooms", "Two rooms and a wall", "Glass in the wall", ["switch-a", "fibres", "switch-b"], dict(
            novice="On the left and on the right stands a network switch, each in its own room. Between them, in the wall, are twelve glass fibres. Each row is one fibre.",
            standard="Two rooms, a switch in each, and twelve fibres between them, one to a row.", expert="One 12-fibre trunk, two switches."), ms=18_000),
        beat("both-ways", "Light both ways", "A link has to go both ways", ["port-a1", "fibres", "port-b1"], dict(
            novice="Data goes through glass as light. Both sides talk, so a link needs light in both directions. Yellow goes to the right, blue comes back.",
            standard="A link needs light in both directions: yellow to the right, blue to the left.", expert="Yellow A to B, blue B to A."), whole=True, ms=18_000),
        beat("one-takes-all", "One link takes it all", "One link, the usual way", ["fibres", "panel-a", "panel-b", "links"], dict(
            novice="The usual module uses four fibres to send and four to listen. Its plug is so broad that it covers all twelve. The four orange ones carry nothing, and nobody can get at them.",
            standard="The usual SR4 lights eight fibres, and its plug blocks the other four. One link, and the bundle is taken.", expert="SR4 on MPO-12: 8 lit, 4 stranded, trunk full."), whole=True),
        beat("through-one-fibre", "Two colours in one fibre", "The same link through two fibres", ["fibres", "panel-a", "port-a1"], dict(
            novice="The SR1.2 does it another way. Look at the first two rows: each is yellow and blue. Light goes both ways through the same fibre, in two colours that don't disturb each other. A "
                   "small panel at each end splits the bundle into pairs.",
            standard="The SR1.2 sends two colours in opposite directions through each fibre. The panels at the ends split the bundle into pairs. This one link does the same work as before.",
            expert="850 and 908 nm, counter-propagating, duplex LC off cassettes."), whole=True, ms=26_000,
             question=question(L, dict(novice="How many such links fit into the twelve fibres?", standard="How many 100 Gb/s links does the bundle carry if each fibre is used both ways?",
                                       expert="SR1.2 links per 12-fibre trunk?"),
                               [(dict(novice="Two, because light both ways means twice as many as before", standard="Two", expert="2"), False),
                                (dict(novice="Three, because each link still needs four fibres", standard="Three", expert="3"), False),
                                (dict(novice="Six, because each link needs only one pair of fibres", standard="Six", expert="6"), True)],
                               dict(novice="A link needs two fibres, and twelve fibres are six pairs.", standard="Two fibres to a link and none blocked: twelve divided by two is six.", expert="12 / 2 = 6."))),
        beat(SIGNATURE_STEP_ID, "Six links in the same glass", "Six links in the same wall", ["fibres", "links", "panel-a", "panel-b"], dict(
            novice="Now all twelve rows are yellow and blue. Six links run between the two rooms, where one filled the wall before. It is the same glass that was laid years ago. Nobody has opened a "
                   "ceiling. Only the little modules at the ends are different.",
            standard="Every fibre is busy in both directions. Six links carry 600 Gb/s through the glass that was full with 100. The wall wasn't touched. Only the ends have changed.",
            expert="12 of 12 fibres bidirectional, 6 × 100G, no new cable."), whole=True, ms=34_000),
        beat("the-wrong-spare", "The spare that fits and does nothing", "The wrong spare", ["spare", "port-a6", "port-b6", "fibres"], dict(
            novice="Years later one module fails. The spare in the drawer fits the port, and the plug fits the spare. But it is another kind, called BiDi, and it can't talk to an SR1.2. The last link "
                   "stays dark.",
            standard="One transceiver fails, and the spare is a BiDi. Port and plug fit, and the two kinds don't understand each other. Five links are left until the right part comes.",
            expert="BiDi against SR1.2: no link. Stock the right spare."), whole=True),
        beat("when-to-buy-it", "When it is worth it", "The wrong spare", ["ceiling", "links"], dict(
            novice="Each module costs $282 more than the usual one. In a new hall, where another bundle is easily laid, the usual one is the better buy. In an old wall it isn't. Try your own numbers "
                   "under the map on the first page.",
            standard="An SR1.2 link costs $564 more than an SR4 link. That is worth it where glass is hard to add. Try other distances and numbers under the map on the first page.",
            expert="$564 a link against the cost of another trunk."), whole=True),
    ],
)
