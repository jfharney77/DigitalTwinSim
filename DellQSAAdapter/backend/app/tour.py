"""The QSA adapter's tour: up to the port that one small plug fills, and what to do about it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-lane-costs-four"
_ALL = [f"port-{i + 1}" for i in range(8)]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along the front of a switch, to see what a small plug does to a large socket.",
            standard="Seven stops at eight ports: what a sleeve for small plugs gives, and what it takes.", expert="QSA28 against port count, in seven stops."),
    beats=[
        beat("eight-ports", "Eight ports, four lanes each", "One port is four lanes", _ALL, dict(
            novice="This is the front of a network switch with eight large sockets, called ports. The four squares in each are its lanes. All four together carry 100 gigabits a second.",
            standard="Eight ports of 100 Gb/s, each made of four lanes of 25. The lanes are what this tour counts.", expert="8 × 100G, 4 lanes each."), ms=20_000),
        beat("the-sleeve", "A sleeve, cut open", "A sleeve for a small plug", ["inside", "firewall"], dict(
            novice="At the bottom left is a sleeve, cut open. It goes into the large port and takes the small plug of an older device. It is a piece of metal with a few wires and does no work of its "
                   "own.",
            standard="The sleeve fits the large port outside and a small plug inside. It converts nothing and speeds nothing up.", expert="Passive mechanical adapter."), whole=True),
        beat("half-used", "Half of the ports are in use", "Four links to other switches", ["other-switches", "ports-free"], dict(
            novice="Four ports lead to other switches, with every lane at work. Four are free. A firewall with a small plug is waiting to be connected with a sleeve.",
            standard="Four links use 16 lanes, and four ports are free. Next, a firewall with a 25-gigabit plug goes into port 5 with a sleeve.", expert="16 of 32 lanes used. Next: one 25G host on port 5."),
             whole=True, ms=24_000,
             question=question(L, dict(novice="A 100-gigabit port gets a sleeve with a 25-gigabit plug in it. How much can the port still carry for another device?",
                                       standard="A 100-gigabit port holds a sleeve with a 25-gigabit plug. How much more can it carry for another device?", expert="Port with a QSA at 25G: remaining usable rate?"),
                               [(dict(novice="75 gigabits, because three lanes are left over", standard="75 gigabits", expert="75G"), False),
                                (dict(novice="25 gigabits, because the lanes are shared out in halves", standard="25 gigabits", expert="25G"), False),
                                (dict(novice="Nothing, because there is no way to reach the other lanes", standard="Nothing", expert="None"), True)],
                               dict(novice="The other three lanes end inside the sleeve. There is no second opening to plug anything into.",
                                    standard="Three lanes are left over, and no plug can reach them. The port is full.", expert="Lanes 2 to 4 aren't brought out."))),
        beat(SIGNATURE_STEP_ID, "One lane costs four", "The firewall gets a sleeve", ["port-5", "between", "firewall", "inside"], dict(
            novice="The firewall works. Look at port 5: one yellow lane, three orange ones. The orange lanes are in perfect order, and nobody can get at them, because the sleeve fills the opening. For the "
                   "firewall this is a success. For the switch, one lane of work has cost a whole port.",
            standard="The firewall is connected through one lane of port 5. The other three are sound and out of reach, because the sleeve fills the port. One lane of traffic has cost four.",
            expert="25G used, 75G stranded, port consumed. On paired port groups, the neighbor too."), whole=True, ms=36_000),
        beat("no-port-left", "Dark lanes, and no room", "The ninth cable finds no port", ["ninth", "ports-free", "between"], dict(
            novice="Three more small devices, three more sleeves, and the switch is full. A new server stands at the bottom with its cable in its hand. Twelve lanes lie idle, and it can't have one.",
            standard="After four sleeves every port is taken. Twelve lanes are blocked, and a new server is turned away.", expert="4 QSAs: 12 lanes stranded, 0 ports."), whole=True, ms=26_000),
        beat("four-ends", "One port for all four", "One cable with four ends", ["port-5", "between", "ports-free"], dict(
            novice="The same four devices on a cable with one thick plug and four small ones. They share port 5, a lane for each, and three ports are free again. The cable is short, so the devices "
                   "must stand close by.",
            standard="A split cable puts the four devices on the four lanes of one port. Nothing is blocked. It needs them close together and at one speed.",
            expert="4x25G breakout: same hosts, one port, no stranding."), whole=True, ms=24_000),
        beat("across-the-road", "Where the sleeve is right", "The line across the road", ["port-6", "far-building"], dict(
            novice="One line has to cross the road. No split cable reaches that far, so a sleeve goes in after all, and three lanes go dark. That is a fair price for one far building. Before "
                   "you buy, ask Dell which small modules the sleeve accepts, because the page only says \"select\".",
            standard="For one distant device the sleeve is the right answer, at three lanes. Dell's page limits it to \"select optics\" without naming them, so have the module confirmed. "
                     "Try other mixtures under the map on the first page.",
            expert="Single long-reach link: QSA is right. Confirm the optic."), whole=True, ms=28_000),
    ],
)
