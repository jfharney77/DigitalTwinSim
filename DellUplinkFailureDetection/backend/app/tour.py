"""The tour: a dead way up that nobody notices, and forty lights put out on purpose."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "forty-lights-out-on-purpose"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along a row of servers, to find out why a switch sometimes breaks connections that work.",
            standard="Seven stops at two switches, one of which loses its way to the rest of the network.", expert="UFD: blackhole, failover, and the double failure."),
    beats=[
        beat("two-cables-each", "Forty servers, two switches", "Two cables to every server", ["servers", "left-switch", "right-switch"], dict(
            novice="At the bottom are forty servers. Each has a cable to the switch on the left and one to the switch on the right. If a switch breaks, the other is still there. That is the plan.",
            standard="Forty servers, each plugged into two switches, so that one switch may fail.", expert="40 dual-homed hosts, two leaves."), ms=20_000),
        beat("only-a-light", "A server sees a light, and no more", "A light is all that a server sees", ["servers", "way-up-left", "way-up-right"], dict(
            novice="A server looks at the light on its cable. If it is on, the way is good, or so it thinks. The thick cables at the top, which lead from the switch to everything else, it can't see.",
            standard="A server trusts a cable while its light is on. What lies above the switch is out of its sight.", expert="Link state only; uplinks invisible to hosts."), whole=True, ms=20_000),
        beat("an-ordinary-morning", "Everything arrives", "Both switches have a way up", ["left-switch", "right-switch", "world"], dict(
            novice="On an ordinary morning half the servers send by the left, in yellow, and half by the right, in blue. All forty get through.",
            standard="Half the servers use each switch, and all forty get through.", expert="20/20, no loss."), whole=True, ms=16_000),
        beat("a-room-with-no-exit", "Well, and leading nowhere", "The left one loses both ways up", ["left-switch", "way-up-left", "servers"], dict(
            novice="Now both thick cables on the left are cut. The switch is well and its small lights are on. Twenty servers, in orange, keep sending into it, and nothing comes out at the top. Their second "
                   "cable works, and they don't know that they need it.",
            standard="The left switch has lost both ways up, and its lights are still on. Twenty servers go on sending into a dead end, with a good second cable beside it.",
            expert="Uplinks down, downlinks up: 20 hosts blackholed."), whole=True, ms=28_000,
             question=question(L, dict(novice="With the function switched on, this switch now turns off all its ports to the servers, which work perfectly. Why would it do that?",
                                       standard="The switch has lost its way up. Why does the function now turn off its forty good ports?", expert="Uplinks gone: why disable 40 healthy downlinks?"),
                               [(dict(novice="To save power, because the ports are of no use now", standard="To save power", expert="Power saving"), False),
                                (dict(novice="So that the servers see a dark light and take their other cable", standard="So that the servers take their other cable", expert="To trigger NIC-team failover"), True),
                                (dict(novice="To protect itself, in case the cut cables were an attack", standard="To protect itself from an attack", expert="Security lockdown"), False)],
                               dict(novice="A dark light is the only thing that a server understands. So the switch puts its lights out.", standard="A server only reacts to a light that goes out, so the switch puts them out.",
                                    expert="Link-down is the only signal the team acts on."))),
        beat(SIGNATURE_STEP_ID, "Forty lights out on purpose", "The same cut, and the lights go out", ["left-switch", "servers", "right-switch", "ports-off"], dict(
            novice="Here is the same accident with the function on. The left switch is grey: it has put out all forty lights, and not one of those ports was broken. Every server that used it sees the dark light "
                   "and takes the cable on the right. All forty are green. Forty good connections were given up so that one bad one could be seen.",
            standard="The left switch has turned off forty ports that had nothing wrong with them. The servers see it, change to the right, and all forty get through. It made itself look as bad as it was, and "
                     "nobody is cut off because of it.",
            expert="40 healthy ports disabled, 20 hosts fail over, 40 of 40 forwarding. The fault is made visible at the edge."), whole=True, ms=36_000),
        beat("both-in-the-dark", "When there is no other way", "The right one loses its ways up as well", ["left-switch", "right-switch", "others"], dict(
            novice="If the right switch loses its cables too, it does the same, and everything is dark. Now no server can reach even the one beside it, though nothing between them is broken. Without the function "
                   "each could still have talked to nineteen others.",
            standard="With both switches cut off, 80 ports are dark and no server can reach its neighbour. Without the function each could still reach 19 others.", expert="Double isolation: UFD kills east-west too."),
             whole=True, ms=24_000),
        beat("back-by-itself", "Back, and what to check first", "The left way up is back", ["left-switch", "way-up-left", "servers"], dict(
            novice="The left cables are in again, the ports come on by themselves, and all forty servers move over. So the function is worth having where every server has two cables. A server with only one gains "
                   "nothing from it and can lose its neighbours.",
            standard="The ports come back with the way up, and all servers go by the left. Use the function where servers have two cables. With one cable it saves nobody.",
            expert="Auto-recover. Exclude single-homed hosts from the group."), whole=True, ms=24_000),
    ],
)
