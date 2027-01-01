"""The tour: a wrong cable, a million calls, and a counter that saves nine doors out of ten."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-cable-is-still-in"
_DOORS = [f"port-{p}" for p in range(1, 11)]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a hall with ten doors, into which somebody shouts a million times a second.", standard="Seven stops at a switch with ten ports, one wrong cable and a counter.", expert="Broadcast storm, rate limit, and a limit set too low."),
    beats=[
        beat("ask-everybody", "A question to everybody", "A question to everybody", ["hall", "port-3"], dict(
            novice="This is a network switch, drawn as a hall with ten doors. Behind each door sits a computer. Now one of them asks everybody a question, and it is heard at all the other doors.",
            standard="A switch with ten ports. A question to everybody goes in at one port and out at all the others.", expert="Broadcast flooding on ten ports."), ms=18_000),
        beat("a-counter-that-is-off", "A counter that is switched off", "A counter at each door, switched off", ["limit", *_DOORS], dict(
            novice="Each door has a counter for such questions. As delivered it is off. The small cells in each door are its honest questions in one second, ten at each.",
            standard="Each port can count such calls. As delivered the counter is off. The cells are the honest calls of one second.", expert="storm-control, default off."), whole=True, ms=18_000),
        beat("a-quiet-second", "A hundred questions, a hundred answers", "A quiet second", ["questions", "hall"], dict(
            novice="In a quiet second a hundred questions are asked, and all are answered. Nobody misses the counter.", standard="A hundred honest calls a second, and all are answered.", expert="Baseline: 100 pps."), whole=True, ms=14_000),
        beat("a-million", "The wrong cable", "Somebody plugs in the wrong cable", ["wrong-cable", "desk-switch", "port-10", "hall"], dict(
            novice="Now somebody plugs both ends of one cable into the small switch on the right. Every question runs in a circle and comes out again and again, a million a second. All ten doors are orange. The honest questions are still asked, and "
                   "nobody can hear them.",
            standard="A cable with both ends in the small switch makes a loop. A million calls a second come in at port 10, and all hundred honest ones drown.", expert="Loop: 1 Mpps in at port 10, all ports flooded."), whole=True, ms=28_000,
             question=question(L, dict(novice="Now the counters are switched on, and set to 1,000 calls a second at each door. What does the switch do about the storm?",
                                       standard="Storm control is now on, with 1,000 a second at each port. What does the switch do?", expert="1,000 pps limit applied. Effect?"),
                               [(dict(novice="It finds the wrong cable and closes that way for good", standard="It finds the loop and closes it", expert="Detects and blocks the loop"), False),
                                (dict(novice="It lets 1,000 calls through each second and throws the rest away", standard="It lets 1,000 a second through and drops the rest", expert="Admits 1,000 pps, drops the excess"), True),
                                (dict(novice="It asks the small switch to be quiet for a while", standard="It asks the sender to slow down", expert="Signals backpressure"), False)],
                               dict(novice="It counts, and that is all. It looks for no cable and speaks to nobody.", standard="It only counts, and drops what is above the number.", expert="Pure rate limiting."))),
        beat(SIGNATURE_STEP_ID, "The cable is still in", "The counter lets a thousand through", ["port-10", "limit", "dropped", "wrong-cable", "questions"], dict(
            novice="Nine doors are green again. At the tenth a thousand calls come in and almost a million are thrown away. The network lives, and nine out of ten people never learn that anything was wrong. But look at the tenth door. Its ten cells are "
                   "dark. Its honest questions were in the same heap, and a counter can't hear who is asking. And below it the wrong cable is still in.",
            standard="Of a million and ten calls at port 10 a thousand get in. Nine ports carry on as if nothing had happened. The ten honest calls of port 10 went out with the rest, because the counter can't tell them apart. And the cable that caused it "
                     "is still in.",
            expert="999,010 pps dropped, 90 of 100 legitimate calls served. Port 10 starves, and the loop persists."), whole=True, ms=36_000),
        beat("too-low", "A number that is too low", "No storm, and the number is too low", ["limit", "questions", *_DOORS], dict(
            novice="The cable is out. But now somebody has set the number to five. There is no storm at all, and every second question is thrown away. No light tells you why.",
            standard="With a limit of five and no storm, half of the honest calls are dropped. Nothing on the switch looks broken.", expert="Limit under baseline: 50% false drops."), whole=True, ms=22_000),
        beat("between-the-two", "A number between the two", "Back at a thousand", ["limit", "hall", "questions"], dict(
            novice="The right number lies between a normal day and a storm. So measure a normal week first. Dell's example of a thousand suits a quiet office. A network that sends video to many screens needs a much higher one, and there no number is better than a "
                   "wrong one.",
            standard="The right number is well above the normal day, so measure that first. A thousand suits a quiet office. Where much video goes to many screens, it would do harm.", expert="Baseline first. 1,000 pps is an example and no recommendation; mind multicast."),
             whole=True, ms=26_000),
    ],
)
