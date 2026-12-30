"""SmartConnect's tour: the same failure twice, first in one crowd and then three ways."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "three-ways-and-not-one"
_LOADS = ["load-1", "load-2", "load-3"]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short story about 600 computers, four boxes and a doorman, in which the same box fails twice.",
            standard="Seven stops with four nodes and one name, through the same failure twice.", expert="SmartConnect: failover with 4 and with 12 addresses."),
    beats=[
        beat("four-boxes", "Four boxes, one store", "Four boxes, the same files", ["node-1", "node-2", "node-3", "node-4", "store"], dict(
            novice="At the bottom is a store of files. In front of it stand four boxes, called nodes, and each can fetch any file. At the top are the computers that want them.",
            standard="Four nodes in front of one common store. Any of them can serve any file to the computers above.", expert="Four nodes, one namespace, 600 clients."), ms=18_000),
        beat("the-doorman", "One name and a doorman", "One name, and a doorman", ["name", "callers"], dict(
            novice="Everyone uses the same name for the store. SmartConnect is the doorman at that name. It tells the first caller one number, the next caller another, and so the callers spread out.",
            standard="There is one name for all four nodes. SmartConnect answers for it and gives each caller the next address in turn.", expert="SmartConnect zone, round robin."), whole=True, ms=20_000),
        beat("one-address-each", "One number for each node", "One address for each node", ["doors-1", "doors-2", "doors-3", "doors-4"], dict(
            novice="Each node has one number, shown as a blue square. With 600 computers, 150 have gone to each.",
            standard="One address for each node and 150 callers on each.", expert="4 addresses, 150 each."), whole=True, ms=16_000),
        beat("one-crowded-neighbour", "One neighbour gets them all", "All of them to one neighbour", ["doors-1", "load-1", "load-4"], dict(
            novice="Node 4 fails. Its number moves to node 1 and turns yellow there, and all 150 callers come with it. Node 1 is overrun, and the two in the middle don't notice a thing.",
            standard="Node 4 fails. Its only address moves to node 1 with all 150 callers. Node 1 has 300, the other two still 150.", expert="Single address fails over whole: 300/150/150."),
             whole=True, ms=24_000),
        beat("three-each", "Three numbers, though one would do", "Three addresses for each node", ["doors-1", "doors-2", "doors-3", "doors-4", "pool"], dict(
            novice="Node 4 is repaired, and now each node gets three numbers. There are twelve in all, with 50 callers on each. Every node still has 150 callers, so nothing seems to have been gained.",
            standard="Node 4 is back and each node has three addresses, twelve in all, 50 callers on each. The load is exactly what it was.", expert="12 addresses, 50 each. No steady-state change."),
             whole=True, ms=24_000,
             question=question(L, dict(novice="Node 4 is about to fail again. How much more work will each of the other three have?",
                                       standard="Four nodes with three addresses each, and one fails. How much more has each of the others to do?", expert="12 addresses, one node lost: added load per survivor?"),
                               [(dict(novice="A third more than now", standard="A third more", expert="+33%"), True),
                                (dict(novice="Twice as much, as before", standard="Twice as much", expert="+100%"), False),
                                (dict(novice="Nothing, because there are plenty of numbers", standard="Nothing", expert="0"), False)],
                               dict(novice="The 150 callers are on three numbers, 50 on each, and each number goes to a different node. 50 more on top of 150 is a third.",
                                    standard="Three addresses with 50 callers each go to three nodes. 150 becomes 200, a third more.", expert="150 / 3 = 50 on 150."))),
        beat(SIGNATURE_STEP_ID, "Three ways and not one", "Three ways and not one", ["doors-1", "doors-2", "doors-3", *_LOADS], dict(
            novice="It is the same box and the same failure. Look for the yellow squares. This time there is one on each of the three nodes that are left. The 150 callers from node 4 have split into three "
                   "groups of 50, and each group went somewhere else. Every node has 200 callers now. That is a third more work for all of them, and it is a crowd for none. Nothing was added to the store to get "
                   "this. There were only more numbers to give out.",
            standard="The same failure as before. The addresses 4, 8 and 12 have gone to three different nodes and taken 50 callers each. Every living node has 200, and nobody has 300. No hardware was added, only eight "
                     "addresses that do nothing on any other day.",
            expert="4, 8, 12 to three survivors: 200/200/200 against 300/150/150. Cost: eight idle addresses."), whole=True, ms=36_000),
        beat("moving-breaks-windows", "Moving is not free", "Coming home breaks things too", ["doors-4", "cut-off", "callers"], dict(
            novice="Node 4 comes back and its numbers go home. Most programs don't mind. But anyone who was just writing to a file from Windows loses the line, about 15 people yesterday and 15 today. They "
                   "should have a set of numbers that never moves. Under the map on the first page you can try two or five numbers, and see that more is not always better.",
            standard="The addresses go home and the sessions of about 15 Windows writers break, as they did when the node failed. Such users belong in a pool with fixed addresses. Try two and five addresses "
                     "under the map on the first page: neither splits evenly.",
            expert="Rebalance resets SMB writers a second time: static pool for them. In the what-if, 2 and 5 split unevenly."), whole=True, ms=28_000),
    ],
)
