"""The tour: from the cables in the walls to the switch that uses them, and to what it charges."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .facts import COPPER_W, EXTRA_W, FIBRE_W
from .leveling import L

SIGNATURE_STEP_ID = "no-hole-drilled"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a building whose network is to become ten times faster, with the cables it has.",
            standard="Seven stops: the copper in the walls, the chips that make it fast, and the watts they take.", expert="S4348T-ON in seven stops: installed copper against PHY power."),
    beats=[
        beat("in-the-walls", "Forty-eight cables, long paid for", "What lies in the walls", ["cat6a", "cat6", "cat5e"], dict(
            novice="These squares are copper cables inside the walls of an office. Each ends at a desk or a machine. Thirty are very good, twelve are middling, and six are old.",
            standard="48 copper cables in three grades: 30 of Cat 6A, 12 of Cat 6, 6 of Cat 5e. They were laid for a network a tenth as fast.",
            expert="Installed plant: 30/12/6 of Cat 6A, 6, 5e."), ms=20_000),
        beat("listening-chips", "A chip that listens for a whisper", "A chip behind every plug", ["copper-switch", "plugs", "chips"], dict(
            novice="At this speed copper garbles the signal. So the switch has a chip behind every plug, and it calculates the noise away, millions of times a second. The computer at the other end needs one too.",
            standard="Ten gigabits over copper work only with a signal processor at each end of each cable. This is where the switch differs from its sister for fibre.",
            expert="10GBASE-T PHY at every port."), ms=22_000),
        beat("the-usual-advice", "The usual advice: new cables", "The fibre switch, and 48 new cables", ["new-cables", "fibre-switch", "fibre-meter"], dict(
            novice=f"The fibre switch has no such chips and draws {FIBRE_W} watts. But none of the old cables fits it. The 48 orange squares are 48 new cables to pull through the walls.",
            standard=f"The fibre model draws {FIBRE_W} W and wants 48 new cables. Now the same building with the copper model.",
            expert=f"S4348F-ON: {FIBRE_W} W, 48 new runs."), ms=26_000,
             question=question(L, dict(novice="Your walls are full of good copper. What will the copper switch cost you that the fibre switch doesn't?",
                                       standard="The walls are full of good copper. What does the copper switch cost you that the fibre one doesn't?", expert="Good installed copper: what is the copper model's penalty?"),
                               [(dict(novice="Speed, because copper is slower than glass", standard="Speed at every desk", expert="Port speed"), False),
                                (dict(novice="Electricity, about 100 watts day and night", standard="About 100 W, day and night", expert="About 100 W"), True),
                                (dict(novice="New cables for most of the desks", standard="New cables", expert="Re-cabling"), False)],
                               dict(novice="On good copper the speed is the same, and no cable is pulled. The chips behind the plugs want to be fed, though.",
                                    standard=f"Good copper carries the same ten gigabits. The difference is {COPPER_W} W against {FIBRE_W} W in ordinary use.", expert=f"{COPPER_W} against {FIBRE_W} W typical."))),
        beat(SIGNATURE_STEP_ID, "Thirty-six fast places, and no hole drilled", "The copper switch, and no new cable", ["cat6a", "cat6", "cat5e", "copper-switch", "new-cables"], dict(
            novice=f"Every cable is plugged in as it was. The thirty-six green ones run at full speed, and twelve blue ones run slower. The field for new cables is empty. Nobody has opened a wall. The meter shows {COPPER_W} watts, {EXTRA_W} more than "
                   "the fibre switch, and it will show that tonight as well.",
            standard=f"36 of the 48 old cables carry ten gigabits: all of Cat 6A and the short half of Cat 6. The other twelve fall back. No cable was pulled. The bill comes as electricity, {EXTRA_W} W more in every hour, about 900 kWh in a year.",
            expert=f"36 at 10G on installed plant, zero new runs, +{EXTRA_W} W, about 900 kWh a year."), whole=True, ms=36_000),
        beat("the-far-end", "The other end has a say too", "Half of the computers can't take it", ["cat6a", "cat6", "plugs"], dict(
            novice="Eighteen green squares have turned blue. The cables are fine, but the computers at the end have slower sockets. A new switch alone doesn't make them faster.",
            standard="Half of the fast cables end at computers that can't take ten gigabits. Each link runs at what both ends can do.",
            expert="18 links limited by the client NIC."), whole=True, ms=20_000),
        beat("a-few-new-ones", "Six new cables, not forty-eight", "New computers, and six new cables", ["cat5e", "new-cables", "cat6"], dict(
            novice="A year later the computers are newer, and the six worst cables have been replaced. That is a day's work. It would have been weeks for all of them.",
            standard="Only the six Cat 5e runs were replaced. The six long ones of Cat 6 stay slower, and nobody has complained yet.",
            expert="6 runs renewed, 6 long Cat 6 left down-rated."), whole=True, ms=20_000),
        beat("who-should-not", "And who should take fibre", "Four machines leave for fibre", ["new-cables", "fibre-switch", "fibre-meter", "copper-meter"], dict(
            novice="Copper isn't for everybody. Four storage machines can't afford even millionths of a second, so they move to fibre. And whoever builds a new house has no old cables to save. That buyer would pay for the extra watts and get nothing in "
                   "return.",
            standard="The chips also cost about two microseconds on every link, and four storage machines move to fibre for that. In a new building, where all the cables have to be bought anyway, the copper model has nothing to save. Try your own walls under "
                     "the map on the first page.",
            expert="Latency-bound hosts and greenfield builds belong on SFP+."), ms=26_000),
    ],
)
