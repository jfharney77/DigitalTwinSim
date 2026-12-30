"""The N1108EP-ON's tour: a switch that lives off its cable, and what is left for others."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "fed-and-feeding"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk down a corridor to a small switch that has no power cord, to see what it lives on.",
            standard="Seven stops from the cabinet to the far end of a corridor, following 60 W down a network cable.", expert="N1108EP-ON: PoE pass-through, watt by watt."),
    beats=[
        beat("the-cabinet", "Power starts in the cabinet", "A cabinet with power", ["wall-power", "big-switch"], dict(
            novice="At the left is the cabinet with the big switch of the building. It is plugged into the wall. Some of its sockets send power down the network cable, together with the data.",
            standard="The cabinet, with the switch above. Some of its ports send 60 W down the network cable.", expert="Upstream PSE, 60 W ports."), ms=20_000),
        beat("no-socket", "Three devices and no socket", "A corridor without a socket", ["radio", "phone", "camera", "socket"], dict(
            novice="At the right, far down the corridor, a radio, a telephone and a camera are wanted. They need a switch near them, and a switch needs power. There is no socket here.",
            standard="Three devices are wanted at the far end, and there is no wall socket for a switch.", expert="37 W of PDs, no mains."), whole=True),
        beat("still-dark", "A switch without a cord", "On the wall, without a cable", ["small-switch", "power"], dict(
            novice="This is the small switch, opened up. It has no cord. The grid in the middle shows the watts it could get from two cables, one square for each. All are empty.",
            standard="The N1108EP-ON on the wall, still dark. The grid shows the 120 W two cables could bring.", expert="Off. 0 of 120 W connected."), whole=True, ms=20_000),
        beat("one-cable", "One cable, and it wakes", "One cable, and it wakes", ["feed-1", "power"], dict(
            novice="One cable from the cabinet brings 60 watts, and the switch comes to life. The yellow squares are what it needs to run itself. In a moment the radio and the telephone will be "
                   "plugged in.",
            standard="One cable brings 60 W, and the switch starts. Yellow is what it uses itself.", expert="60 W feed up, base load drawn."), whole=True, ms=24_000,
             question=question(L, dict(novice="The cable brings 60 watts. How much of that may the devices have?", standard="One feed brings 60 W. How much of it reaches the devices?",
                                       expert="60 W PD feed: device budget?"),
                               [(dict(novice="All 60 watts, since that is what the cable brings", standard="All 60 W", expert="60 W"), False),
                                (dict(novice="About 40 watts, what is left after the switch has eaten", standard="About 40 W", expert="60 less base load: 40 W"), False),
                                (dict(novice="25 watts, because the switch also keeps some back", standard="Only 25 W", expert="25 W"), True)],
                               dict(novice="The switch takes 19.5 for itself, and it hands on no more than 25. The other 15.5 stay unused. Dell doesn't say why.",
                                    standard="19.5 W run the switch, and Dell's sheet allows 25 for devices. The other 15.5 are not handed on.", expert="60 = 19.5 + 25 + 15.5."))),
        beat(SIGNATURE_STEP_ID, "Fed, and feeding others", "Two devices run, with no socket anywhere", ["small-switch", "feed-1", "power", "outlets", "radio", "phone"], dict(
            novice="Now follow the power from left to right. It comes down the network cable, runs the switch, and goes on through two more cables to the radio and the telephone. Three machines are "
                   "working and there isn't a power plug among them. The two devices use 25 watts, and with that the switch has given all it may.",
            standard="60 W come in on the left. 19.5 run the switch, 18 go on to the radio and 7 to the telephone. A switch and two devices run off one network cable, with no socket at this "
                     "end. The 25 W for devices are now used up.",
            expert="PD on one side, PSE on the other: 60 in, 19.5 base, 25 out, budget exhausted."), whole=True, ms=36_000),
        beat("second-cable", "The second cable is worth more", "The camera needs a second cable", ["feed-2", "power", "camera"], dict(
            novice="The camera got nothing, so a second cable is run. It brings the same 60 watts, but the switch has already eaten. Now the devices may have 75 watts, three times as much as before.",
            standard="A second cable lifts the limit from 25 to 75 W, since the switch's own share is already covered. The camera runs.", expert="Two feeds: 75 W, +50 for the second."), whole=True),
        beat("dark-together", "Dark together", "The cabinet loses its power", ["wall-power", "big-switch", "small-switch"], dict(
            novice="This is the price. The cabinet loses its power, and everything down the corridor goes dark with it, the telephone too. If there is a socket at your far end, use the adapter. Try it "
                   "under the map on the first page.",
            standard="When the cabinet goes dark, the whole corridor does, whether one cable feeds it or two. Where there is a socket, the adapter covers this. Try it under the map on the first "
                     "page.",
            expert="Shared fate with the upstream PSE. The adapter on another circuit breaks it."), whole=True, ms=26_000),
    ],
)
