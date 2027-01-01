"""The spanning tree tour: up to the good cable that carries nothing, and on to who decides which one it is."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "whole-lit-and-empty"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A walk round three switches and three cables, to find out how a message can get lost in a circle and what is done about it.",
            standard="Seven stops round a triangle of switches: the storm, the cure, and who decides about it.", expert="STP on a triangle: storm, blocked link, failover, rogue root, per-VLAN roots."),
    beats=[
        beat("three-and-three", "Three boxes, three cables", "Three switches, each joined to both others", ["switch-a", "switch-b", "switch-c"], dict(
            novice="Here are three network switches, A, B and C, and between them three cables. Follow them with your eye: they make a ring. Two cables would join three boxes. The third was bought so that one of them may break.",
            standard="Three switches and three cables make a ring. Two cables would do to join them, and the third is the spare way.",
            expert="Three bridges, three links, one loop."), ms=20_000),
        beat("numbers", "A number from the factory", "Every switch has a number", ["switch-a", "switch-b", "switch-c", "old-switch"], dict(
            novice="Each switch has a number that was given to it in the factory. A has 20, C has 30 and B has 40. In the storeroom lies an old switch with the number 10. Nobody thinks about these numbers. Keep them in mind.",
            standard="Every switch has an address from the factory, shortened here to 20, 40 and 30. The one in the storeroom has 10. The priority in front of it is the same on all.",
            expert="Equal priorities; MACs 20, 40, 30, and 10 on the shelf."), whole=True, ms=20_000),
        beat("round-and-round", "A question that never ends", "No tree, and somebody asks a question", ["question", "paid", "cable-ab", "cable-bc", "cable-ac"], dict(
            novice="Somebody asks a question meant for all. Each switch passes it on, and after one round it is back where it started and sets out again. Nothing ever stops it. A few more questions, and all three cables are full.",
            standard="A message to everybody circles in the ring both ways and never ends. Each new one adds two more. All 300 Gb/s are gone.",
            expert="Broadcast storm, no TTL at layer 2."), whole=True, ms=26_000,
             question=question(L, dict(novice="Next morning everything works. But one cable is plugged in, both of its lights are green, and nothing goes through it. What is the most likely reason?",
                                       standard="The network works again. One cable is plugged in, both ends are green, and it carries nothing. Why?", expert="Link up, both ends green, zero traffic. Likely cause?"),
                               [(dict(novice="It is broken inside, and the lights are wrong", standard="It is damaged", expert="Bad cable"), False),
                                (dict(novice="It is being held back on purpose", standard="It is held back on purpose", expert="Blocked by STP"), True),
                                (dict(novice="It is the wrong kind of cable for these switches", standard="It is the wrong kind", expert="Wrong media type"), False)],
                               dict(novice="A broken or wrong cable would hardly show two green lights. The switches have agreed to leave this one alone, and so the ring is no longer a ring.",
                                    standard="Two green lights mean that the cable is fine. The switches hold it back to break the ring.", expert="Link is up; the port is blocking to break the loop."))),
        beat(SIGNATURE_STEP_ID, "Whole, lit and empty", "One tree, and one cable is held back", ["cable-bc", "switch-a", "paid"], dict(
            novice="The blue cable at the bottom is as good as the other two. It is plugged in and lit, and nothing crosses it. The switches have elected A as their head, in green, because 20 is the lowest number. B and C each keep their "
                   "shortest way to A, and this cable is on neither. A third of what was paid for stands still. In return, no message can go in a circle any more.",
            standard="A is head, in green. B and C keep their direct ways to it, and the cable between them is held back, in blue. 100 of 300 Gb/s stand still, and that is the service: there is no ring any more.",
            expert="Root A; BC blocked. A third of capacity idle is the price of a loop-free topology."), whole=True, ms=36_000),
        beat("what-it-is-for", "What it was kept for", "The cable from A to C is torn", ["cable-ac", "cable-bc"], dict(
            novice="One of the busy cables is torn out. The one that stood still opens, in well under a second when the break is plain to see. Nobody in the building has to do anything.",
            standard="The cable from A to C is gone, and the held one opens by itself, in milliseconds for a clear failure. Two cables carry traffic as before.",
            expert="AC fails, BC forwards within ms."), whole=True),
        beat("the-old-box", "An old box becomes the head", "An old switch is plugged in", ["old-switch", "cable-ab", "way"], dict(
            novice="Now somebody plugs in the switch with the number 10. Ten is the lowest, so this old box is the head of the network from now on. Look at the top left: the cable between A and B stands still, and what goes from A to B takes "
                   "the long way through C. Nothing is broken, and nobody is told.",
            standard="The old switch has the lowest number and takes over. The cable from A to B is held back, and their traffic runs through C. The sum of 200 and 100 is the same as before, so a glance at the figures shows nothing.",
            expert="MAC 10 wins root. AB blocks, A to B transits C."), whole=True, ms=28_000),
        beat("choose-yourself", "Choose the head yourself", "Two trees for two halves", ["switch-a", "switch-c", "paid"], dict(
            novice="The cure is one setting: give the switch you want a lower priority, and the factory's numbers no longer matter. Here it was done twice. A is head for half of the network's parts, and C for the other half, so every cable "
                   "carries something. Each part still has only two cables of the three. To see who is the head, the command on a Dell switch is show spanning-tree active.",
            standard="With priorities set by hand, A is head for half of the VLANs and C for the rest, and all three cables carry something. For each VLAN it is still two of three. The command show spanning-tree active names the head and "
                     "the held ports.",
            expert="Split roots by priority; check with show spanning-tree active. Per VLAN still n − 1 links."), ms=28_000),
    ],
)
