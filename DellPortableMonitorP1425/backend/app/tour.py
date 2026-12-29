"""The P1425's tour: from the train to the desk, and what one tidy cable costs."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-screen-takes-its-cut"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short trip with a light screen, to find out who feeds it.", standard="Seven stops with the P1425, from a train seat to a desk with a charger.",
            expert="P1425: bus power against PD pass-through."),
    beats=[
        beat("a-light-screen", "A screen without a battery", "A screen with nothing inside to feed it", ["screen"], dict(
            novice="On the left is a screen for the travel bag. On the right is the laptop it belongs to. The screen is light because there is no battery in it, and no charger comes with it either.",
            standard="The P1425 on the left, a laptop on the right, a charger below. The screen has neither battery nor power supply, which is why it weighs 0.62 kg.", expert="P1425 left, host right, adapter below. No battery in the panel."), ms=20_000),
        beat("one-cable", "Picture and power in one cable", "One cable for picture and power", ["port-out", "laptop-port"], dict(
            novice="One cable joins the two. The picture runs to the screen, and power can run either way. The screen needs 7 watts at most.",
            standard="One USB-C cable carries the picture, and power in either direction. The panel needs 7 W at most.", expert="DP Alt Mode and PD on one cable. 7 W max."), whole=True, ms=18_000),
        beat("on-the-train", "The laptop pays", "On the train, the laptop pays", ["laptop-battery", "panel"], dict(
            novice="On the train the only battery is the laptop's. It now feeds two screens, and in this example a day of almost seven hours becomes one of about four.",
            standard="Without a charger the laptop's battery feeds both. The example goes from 6.9 hours to 4.1.", expert="Bus powered: 6.9 h drops to 4.1 h on 55 Wh."), whole=True, ms=20_000),
        beat("phone-charger", "A small charger in the other socket", "A phone charger helps a little", ["charger", "port-in", "laptop-share"], dict(
            novice="A phone charger goes into the screen's other socket. It feeds the screen, and a little is passed on to the laptop. So a charger in the screen can feed both. Next comes the laptop's own, much larger one.",
            standard="A 20 W charger in the screen feeds it and sends 7.5 W on. The same path will now take the laptop's own 65 W charger.", expert="20 W in, 7.5 W on. Next: 65 W through the same path."), whole=True, ms=26_000,
             question=question(L, dict(novice="A 65 watt charger is plugged into the screen, and the screen into the laptop. How many watts can reach the laptop?",
                                       standard="A 65 W charger feeds the screen, and the screen feeds the laptop. How much can the laptop get?", expert="65 W adapter on the monitor: PD offered to the host?"),
                               [(dict(novice="All 65, because the cable goes straight through", standard="65 W", expert="65 W, transparent"), False),
                                (dict(novice="58, because the screen keeps its 7", standard="58 W, the rating less the screen's 7", expert="58 W, less panel load"), False),
                                (dict(novice="45, because the screen passes on a fixed smaller amount", standard="45 W, a fixed step", expert="45 W, fixed class"), True)],
                               dict(novice="Dell's guide gives fixed amounts. From a 65 watt charger the laptop is offered 45, and nothing in between.",
                                    standard="Dell's guide lists fixed steps: 90 W gives 65, 65 gives 45, 45 gives 30. The screen's own use is not simply subtracted.", expert="Per Dell's list: 65 W in, 45 W out."))),
        beat(SIGNATURE_STEP_ID, "The screen takes more than it uses", "The laptop's charger, through the screen", ["charger", "power-path", "left-behind", "laptop-share"], dict(
            novice="Look at the two bars at the bottom. The laptop can get 45 of the 65 watts. The screen uses 7. The orange bar on the left is the rest, 13 watts that the charger could give and nobody asks for. They don't turn into heat. The laptop is "
                   "simply offered a smaller step. The tidiest way to connect the charger is also the slower way to charge.",
            standard="45 of 65 W reach the laptop. The screen uses at most 7 of the other 20, and 13 are never asked for. The step is fixed in Dell's list, so the one-cable desk charges more slowly than the same charger would directly.",
            expert="65 in: 45 to the host, 7 to the panel, 13 unallocated. One cable costs 20 W of charge rate."), whole=True, ms=36_000),
        beat("two-cables", "Two cables, thirteen watts more", "The same charger, into the laptop", ["charger", "laptop-port-2", "laptop-share"], dict(
            novice="Move the charger over to the laptop and it gets 58 watts. The orange bar is gone. In return the laptop needs a second socket, and two cables hang from it.",
            standard="In the laptop the same charger gives 58 W. It takes a second port that accepts a charger, and not every laptop has one.", expert="Direct: 58 W net, at the cost of a second PD port."), whole=True, ms=22_000),
        beat("a-bigger-charger", "Or a bigger charger", "A bigger charger, through the screen", ["charger", "laptop-share", "left-behind"], dict(
            novice="With 90 watts the single cable is good enough for a thin laptop: 65 arrive. That is the most this screen ever passes on. A heavy laptop that needs more has to have its own charger, and if the charger is pulled out of the screen, the "
                   "picture goes with it.",
            standard="From 90 W, 65 go on, and that is the ceiling. It suits a thin laptop. A workstation that needs 90 W or more should be charged directly. Try your own charger under the map on the first page.",
            expert="90 W in, 65 W out, hard cap. Hosts above that charge direct."), whole=True, ms=26_000),
    ],
)
