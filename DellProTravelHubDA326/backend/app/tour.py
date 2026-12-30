"""The DA326's tour: a big charger, a middling one and a small one."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-hub-eats-first"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short trip with a laptop, a pocket hub and three chargers.",
            standard="Seven stops with a hub that has no power supply, about whose watts it runs on.", expert="DA326: PD pass-through at 130, 100 and 65 W in."),
    beats=[
        beat("seven-sockets", "Seven sockets on one cable", "Seven sockets on one cable", ["hub", "tail"], dict(
            novice="This is a travel hub, drawn open. One cable goes to the laptop, and seven sockets come out of it: for screens, a network cable, a mouse, a disk, and the laptop's charger. It has no plug for the wall.",
            standard="The DA326, opened. One cable to the laptop, seven sockets, and no power supply of its own.",
            expert="DA326: one upstream cable, seven ports, no PSU."), ms=20_000),
        beat("squares-are-watts", "Every square is a watt", "One square is one watt", ["charger", "laptop", "charging"], dict(
            novice="Power is counted in watts, and here each watt is a square. On the left is what a charger can give, on the right what the laptop is offered. This laptop is content with 60.",
            standard="One square to a watt, on both sides. This laptop charges at full speed from 60 W and more slowly below.",
            expert="1 W per cell. Full-speed threshold 60 W."), whole=True, ms=20_000),
        beat("straight-in", "Straight in", "The laptop's own charger, no hub", ["charger", "direct", "laptop"], dict(
            novice="First without the hub. The laptop's own small charger gives 65 watts, and all 65 arrive.",
            standard="The 65 W charger straight into the laptop: 65 W offered, full speed.",
            expert="Direct, 65 W: full speed."), whole=True, ms=16_000),
        beat("the-big-one", "A big charger hides it", "A big charger through the hub", ["charger", "controller", "laptop"], dict(
            novice="Now a big charger from Dell, 130 watts, goes into the hub. The laptop is offered 100, the most this hub ever passes on. That is plenty, so nobody asks where the rest has gone. Next comes a 100 watt charger, "
                   "and everything else is unplugged.",
            standard="Dell's 130 W charger through the hub gives the laptop up to 100 W, the hub's ceiling. Next: 100 W of another make, with every other socket empty.",
            expert="130 W in, 100 out, at the ceiling. Next: 100 W in, no load."), whole=True, ms=26_000,
             question=question(L, dict(novice="A 100 watt charger goes into the hub, the hub into the laptop, and nothing else is plugged in. What is the laptop offered?",
                                       standard="A 100 W charger into the hub, the hub into the laptop, and no other device. What is the laptop offered?", expert="100 W in, no downstream load: PD offer?"),
                               [(dict(novice="100 watts, because nothing else needs any", standard="100 W", expert="100 W, all of it"), False),
                                (dict(novice="85 watts, because the hub puts some aside first", standard="85 W", expert="85 W, less the reserve"), True),
                                (dict(novice="50 watts, because the hub halves it", standard="50 W", expert="50 W, half"), False)],
                               dict(novice="The hub can't know what you'll plug in next, so it keeps 15 watts back even when its sockets are empty.",
                                    standard="Dell states up to 85 W from a 100 W charger. The 15 W are set aside before the laptop is asked.", expert="15 W is reserved regardless of load."))),
        beat(SIGNATURE_STEP_ID, "The hub eats first", "A 100 watt charger through the hub", ["charger", "controller", "tail", "laptop"], dict(
            novice="Look at the blue squares. There are fifteen, and every socket is empty. The hub took them before it told the laptop what was left. So a 100 watt charger is an 85 watt charger as soon as it goes through the hub. "
                   "The number is Dell's own, and it says up to, so this is a good day.",
            standard="Fifteen watts are gone with nothing plugged in. The hub sets them aside for its chips and for what may come, and offers the laptop the 85 that are left. Both numbers are Dell's, and \"up to\" makes "
                     "them the best case.",
            expert="100 in, 85 out, zero load. The reserve is taken before the sink contract, and 85 is the ceiling."), whole=True, ms=36_000),
        beat("the-small-one", "Now it shows", "The small charger through the hub", ["charger", "controller", "laptop", "charging"], dict(
            novice="The same bite out of a small charger. From 65 watts, 50 are left, ten too few for this laptop. The orange squares are missing. It charges, slowly. Dell doesn't publish this number. We assume that the hub "
                   "keeps the same 15, as Dell says of the hub before this one.",
            standard="Of 65 W, 50 are left if the hub keeps the same 15. Dell doesn't say so for this hub; it does for the older DA310. This laptop slows down under 60, and its message will speak of the charger.",
            expert="65 in, 50 out (inferred from the DA310's documented 15 W reserve). Below the 60 W threshold."), whole=True, ms=26_000),
        beat("the-cure", "What helps", "Unplug everything else", ["controller", "laptop", "direct"], dict(
            novice="Pulling out the other things doesn't bring the 15 watts back. Two things help: plug the charger straight into the laptop at night, or pack a bigger one. A stronger laptop that wants more than 100 watts needs its "
                   "own charger in any case. For everybody with watts to spare, the hub's bite costs nothing.",
            standard="Empty sockets don't raise the offer. Charge the laptop directly overnight, or carry 100 W. A laptop that wants more than 100 W should never charge through this hub. Try your own charger under the map "
                     "on the first page.",
            expert="No load doesn't lift the offer. Charge direct, or bring 100 W. Above 100 W, not through this hub."), whole=True, ms=28_000),
    ],
)
