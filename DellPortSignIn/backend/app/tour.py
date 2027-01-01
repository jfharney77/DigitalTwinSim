"""The tour: to the printer that says nothing, and to the server that everybody hangs on."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-printer-says-nothing"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past 100 network sockets that ask everybody who they are, to find out why the printer is always the last to wake up.",
            standard="Seven stops at a switch that asks before it lets anybody in: laptops, printers, strangers, and the one server behind it all.", expert="802.1X, MAB fallback and RADIUS dependence in seven stops."),
    beats=[
        beat("open-to-all", "Sockets for anybody", "A socket that is open to anybody", ["laptops", "silent", "strangers", "switch"], dict(
            novice="On the left are 100 things that hang on the network of one office: laptops, printers, cameras, and five that nobody knows. In the middle is the switch, the box that all sockets lead to. So far everybody is in, the five "
                   "strangers too.",
            standard="100 devices on one office switch: 70 laptops, 25 printers and cameras, and five strangers. Without a rule all of them are in, the strangers as well.", expert="100 open access ports."), ms=20_000),
        beat("ask-first", "The switch learns to ask", "The rule is turned round", ["switch", "question", "server"], dict(
            novice="Now each socket is shut until the newcomer has said who it is. The switch only asks. Whether an answer is right is decided by one computer in the cellar.",
            standard="Every socket starts shut. The switch asks, and the sign-in server in the cellar decides whether the answer is good.", expert="Ports unauthorized; the RADIUS server decides."), whole=True, ms=20_000),
        beat("laptops-first", "Two seconds later", "The laptops answer", ["laptops", "door-laptops", "server"], dict(
            novice="The laptops have an identity card inside, and most of them are in after two seconds, in green. Eight are still starting up. Everything in blue is waiting.",
            standard="62 laptops have shown their certificate and are in. Eight are still starting. Blue is waiting.", expert="62 dot1x accepts at 2 s."), whole=True, ms=20_000),
        beat("dead-printer", "The printer stands there", "The laptops answer", ["silent", "door-silent", "wait"], dict(
            novice="Now look at the printers. They are on, their cables are in, and they work. Still nobody can print, and somebody is calling the help desk. It will be the same tomorrow morning.",
            standard="The printers are switched on and plugged in, and nobody can print. Tomorrow morning it will be the same.", expert="25 headless hosts, link up, no traffic."), whole=True, ms=22_000,
             question=question(L, dict(novice="Each morning it takes the printer a minute and a half to get onto the network. Why?", standard="Why does the printer need a minute and a half to reach the network each morning?",
                                       expert="Why 90 s to network access for the printer?"),
                               [(dict(novice="Something is wrong with its cable", standard="Its cable is bad", expert="Flaky link"), False),
                                (dict(novice="The switch is waiting for an answer that the printer can't give", standard="The switch waits for an answer that the printer can't give", expert="dot1x has to time out first"), True),
                                (dict(novice="It has to warm up before it can print", standard="It is warming up", expert="Device boot time"), False)],
                               dict(novice="The printer doesn't understand the question, and the switch can't know that. It goes on waiting until its time is up.",
                                    standard="The printer has no program that could answer. The switch can't tell it from a slow laptop, so it waits until the timer has run out.",
                                    expert="No supplicant, so MAB starts only when guest-vlan-period expires."))),
        beat(SIGNATURE_STEP_ID, "The printer says nothing, and gets in", "The switch gives up asking", ["silent", "wait", "addresses", "strangers"], dict(
            novice="The column in the switch is full: 90 seconds. Now the switch stops asking and reads the number that the printer carries. The number is on the list in the cellar, and the barrier goes up. All 25 get in this way. The five "
                   "strangers have a number as well, but it is on no list, and for them it stays shut.",
            standard="After 90 seconds the switch stops waiting and goes by the address. The 25 printers and cameras are on the server's list and get in without having said a word. The five strangers aren't on it. 95 are in, and five are out.",
            expert="guest-vlan-period expires, MAB: 25 accepts, 5 rejects. 95 of 100 authorized."), whole=True, ms=36_000),
        beat("ten-seconds", "Why not ten seconds", "A shorter wait, and eight laptops outside", ["laptops", "door-laptops", "wait"], dict(
            novice="One can make the switch wait for only ten seconds. The printers like that. But eight laptops weren't awake yet, and the switch took them for printers. They are orange now.",
            standard="With ten seconds the printers are quick, and eight slow laptops are taken for silent devices. The wait has to be longer than the slowest laptop needs.", expert="10 s: MAB preempts 8 slow supplicants."), whole=True, ms=24_000),
        beat("one-server", "All of them hang on one computer", "The server in the cellar is down", ["server", "second-server", "laptops", "silent"], dict(
            novice="And one morning the computer in the cellar is off. Everybody answers, and there is nobody to say yes. All 100 stay out. Whoever wants such a rule needs a second computer that knows the answers.",
            standard="With the sign-in server down, nobody gets in, laptops included. The rule makes that server the most important machine in the house, so it needs a second one beside it.",
            expert="RADIUS down: 0 of 100. Budget for a second server."), whole=True, ms=26_000),
    ],
)
