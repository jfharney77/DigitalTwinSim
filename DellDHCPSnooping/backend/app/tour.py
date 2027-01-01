"""The tour: a question to everybody, a false answer that is quicker, a port that is believed, and a server that moved."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "trust-the-door-not-the-voice"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through one floor on four mornings, to see whom 40 computers believe.", standard="Seven stops from an honest morning to a false server, and to a real one that is shut out.",
            expert="Rogue DHCP, snooping, and a server moved off its trusted port."),
    beats=[
        beat("who-can-tell-me", "Who can give me an address?", "A computer that knows nothing asks everybody", ["computers", "port-pcs"], dict(
            novice="At the top left are 40 computers that have just been turned on. None of them has an address yet. Each one calls into the network and asks who can give it one. It can't know who will answer.",
            standard="40 computers have just started and have no network address. Each asks the whole network for one.",
            expert="40 DISCOVERs."), ms=20_000),
        beat("the-basement", "The one that should answer", "The real server sits in the basement", ["office", "port-47"], dict(
            novice="On the right is the server in the basement. Handing out addresses is its job. It is joined to the switch at port 47, and its answers go through the switch to the computers.",
            standard="The real server hangs on port 47. Its answers run through the switch to the computers.",
            expert="Server on port 47."), ms=20_000),
        beat("all-is-well", "One voice, 40 good addresses", "A normal morning", ["computers", "office", "switch"], dict(
            novice="Only one server answers, so nothing can go wrong. All 40 squares are green. The switch has passed on everything and looked at nothing.",
            standard="With only one server answering, all 40 computers have a right address. The switch passes on whatever it is given.",
            expert="Single server, no contention."), whole=True, ms=18_000),
        beat("a-quicker-voice", "A second voice, and it is quicker", "Somebody plugs in a box from home", ["box", "port-17", "computers"], dict(
            novice="Somebody has plugged in a router from home at the bottom left. It hands out addresses too, and it is quicker. 26 squares have turned orange: these computers believed it, and now they reach nothing. Its answers look "
                   "just like the real ones.",
            standard="A router from home on port 17 answers as well and is first in 26 cases. Its answers have the same form as the real ones.",
            expert="Rogue OFFERs win 26 of 40. Well-formed, hence indistinguishable by content."), whole=True, ms=26_000,
             question=question(L, dict(novice="Both kinds of answers look alike. How can the switch keep the false ones away?", standard="The answers look alike. By what can the switch tell them apart?",
                                       expert="What does the switch discriminate on?"),
                               [(dict(novice="It asks each address whether it works", standard="By trying out the addresses", expert="Lease validation"), False),
                                (dict(novice="By the socket they come in by", standard="By the port they come in by", expert="Ingress port"), True),
                                (dict(novice="It takes the answer that comes second", standard="By the order in which they arrive", expert="Arrival order"), False)],
                               dict(novice="The switch can't judge the words. But it always knows by which of its sockets they came, and somebody can tell it which socket to believe.",
                                    standard="The switch knows the port of every message, and a person can mark the one that leads to the real server.", expert="Port trust, set by the administrator."))),
        beat(SIGNATURE_STEP_ID, "It believes the port, not the voice", "Answers count only from one port", ["switch", "port-17", "port-47", "bin", "computers"], dict(
            novice="Port 47 is green now. Somebody has marked it, and that means: answers about addresses may come in here. At port 17 the router from home goes on talking, and the switch throws its words into the bin below, 26 of them. "
                   "It doesn't know that they are false. It only knows that they came by a socket where nobody should be handing out addresses. All 40 computers are green.",
            standard="Port 47 is marked as trusted, in green. The box at home still answers on port 17, and its 26 answers end in the bin. The switch hasn't judged what they say. It has only looked at the port, and all 40 computers have a "
                     "right address.",
            expert="Trust on 47, drop on 17: 26 rogue messages discarded on ingress port alone. 40 good leases with the rogue still live."), whole=True, ms=36_000),
        beat("the-server-moved", "The real one, thrown away", "The real server moves, and nobody tells the switch", ["office", "port-48", "bin", "computers"], dict(
            novice="In the night the real server was plugged into the socket below. The mark didn't move with it. Look at the bin: there are 40 green squares in it now. Those were good answers. No computer has an address, and the switch "
                   "is doing just what it was told.",
            standard="The real server now hangs on port 48, and the mark is still on 47. 40 good answers lie in the bin beside the 26 false ones, and nobody has an address. That is worse than no protection at all.",
            expert="Server on untrusted port 48: 66 drops, 0 leases. Worse than the unprotected 14."), whole=True, ms=30_000),
        beat("mark-it-again", "One mark, and all is well", "The new port is marked", ["port-48", "computers", "box"], dict(
            novice="The mark is on the new socket, and all squares are green. The router from home still hangs there and talks to the wall. Try under the map what happens if the mark is set on the wrong port.",
            standard="Port 48 is marked, and all 40 addresses are right. The box at home is still plugged in, and somebody should fetch it. The panel under the map lets you put the mark elsewhere.",
            expert="Trust on 48. Rogue contained; go and remove it."), whole=True, ms=22_000),
    ],
)
