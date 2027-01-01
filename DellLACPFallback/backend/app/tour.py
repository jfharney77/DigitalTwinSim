"""The tour: two silent sides, an exception after 15 seconds, and the server that asks at the other port."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-door-chosen-once"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk to a switch and 40 new servers that can't yet say what the switch wants to hear.", standard="Seven stops from a silent server to a pair of working cables, and to three that wait in vain.",
            expert="PXE over a port channel: fallback, its election and its trap."),
    beats=[
        beat("two-as-one", "Two cables that work as one", "Two cables that work as one", ["planned", "planned-port-a", "planned-port-b"], dict(
            novice="At the top left is a server with two sockets. A cable goes from each of them to a port of the switch, the box that connects the computers in a room. Joined together, the two "
                   "cables carry more, and one can stand in for the other.",
            standard="A server with two cables to the switch, joined into one group. It stands for 37 of the 40 in the room.",
            expert="A two-member port channel."), ms=20_000),
        beat("few-words", "The switch wants to hear something", "The switch wants to hear a few words", ["heard", "shelf"], dict(
            novice="The switch opens the pair only when it hears a few words in a language called LACP. A new server can't speak it. The program for that is in the system, and the system is on the "
                   "shelf behind the switch.",
            standard="The switch opens the pair only on hearing LACP. A server without a system can't speak it, and its system lies behind the switch.",
            expert="No LACPDUs before the OS, and the OS is behind the bundle."), whole=True),
        beat("both-wait", "Both sides wait", "All 40 are turned on", ["planned", "swapped", "timer", "all-servers"], dict(
            novice="All 40 servers are on, and all of them ask. The switch keeps its ports shut, because nobody says the right words. A timer has begun to run.",
            standard="The servers wait for the switch, and the switch waits for LACP. The timer is running.", expert="Deadlock until the timer fires."), whole=True, ms=20_000),
        beat("after-fifteen", "The exception", "One of the two is opened", ["planned", "swapped", "planned-port-a", "swapped-port-a", "swapped-port-b"], dict(
            novice="Fifteen seconds of silence are over, and the switch opens one port in each pair: port A, which has the lower number. The upper server asks there and gets in. Now look at the lower "
                   "one. Its cables were swapped by mistake. Port A is open and nobody uses it, and the server is asking at port B.",
            standard="After 15 seconds the switch opens port A in every pair. The upper server is asking there. The lower one has swapped cables and asks at port B, which is shut.",
            expert="Member A active everywhere. The mis-cabled client PXEs on B."), whole=True, ms=30_000,
             question=question(L, dict(novice="The lower server goes on asking at the shut port. What does the switch do after another 15 seconds?",
                                       standard="What does the switch do for the lower server after another 15 seconds?", expert="Next 15 s for the mis-cabled server?"),
                               [(dict(novice="It shuts port A and opens port B", standard="It opens the other port", expert="Fails over to B"), False),
                                (dict(novice="Nothing at all, because it has already chosen", standard="Nothing", expert="No change"), True),
                                (dict(novice="It opens both, since one alone didn't help", standard="It opens both", expert="Opens both"), False)],
                               dict(novice="The switch can't know that somebody is asking at the wrong port. It chooses once, and it chooses again only after all the cables of the pair have been down.",
                                    standard="The port is chosen once. The timer starts again only when all cables of the group have gone down and come up.",
                                    expert="One election per link cycle; the expired timer isn't rearmed."))),
        beat(SIGNATURE_STEP_ID, "It chooses only once", "37 speak, and three still wait", ["swapped-port-a", "swapped-port-b", "all-servers", "planned-port-a"], dict(
            novice="Half an hour later 37 servers have their system. They speak LACP now, and the switch has opened both their cables. They got in without having said a word, and that is what the "
                   "exception is for. The lower server is exactly where it was. The switch made its choice once. It will wait like this until somebody comes.",
            standard="37 servers came in silent, fetched their system and now use both cables. For the other three the choice was made once, and it was the wrong port. Nothing more happens by itself.",
            expert="37 bundled. 3 stranded on the wrong member, with no re-election while the links stay up."), whole=True, ms=36_000),
        beat("second-choice", "How to make it choose again", "A better number, and a cold start", ["swapped", "swapped-port-b", "timer"], dict(
            novice="Port B gets the lower number, and the servers are turned fully off and on. All cables went down, so the timer runs again and this time port B opens. Swapping the two cables would have "
                   "done the same.",
            standard="A lower number on port B and a cold start bring a new choice. Dell's own advice for this case is to swap the cables.",
            expert="Priority change plus cold boot, or swap the cables."), whole=True),
        beat("all-in", "What to take along", "All 40 speak", ["all-servers", "heard"], dict(
            novice="All 40 are in, on 80 cables. The help works only when the first socket of every server is on the port that opens first. Where nobody knows the cables, a newer function called LACP "
                   "individual is the better choice. You can compare them under the map on the first page.",
            standard="All 80 cables are in use. Fallback asks for tidy cabling. Where that can't be had, LACP individual, from OS10 10.5.3.0, opens every silent port. The panel under the map compares them.",
            expert="Fallback presumes known PXE cabling; otherwise LACP individual."), whole=True, ms=26_000),
    ],
)
