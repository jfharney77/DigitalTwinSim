"""The shared port's tour: a cable saved on every ordinary day, and the morning when it counts."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-same-door"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short visit to a rack of twenty servers, to find out what a saved cable costs.",
            standard="Seven stops around twenty servers, their iDRACs and the cable they can share.", expert="Shared LOM against dedicated iDRAC NIC."),
    beats=[
        beat("a-helper-inside", "A helper in every server", "A second computer in every server", ["servers", "idracs"], dict(
            novice="These are twenty servers, and below them twenty small computers, one inside each. They are called iDRAC. They stay awake when a server is off or stuck, so that somebody far away can help.",
            standard="Twenty servers and the twenty iDRACs inside them. An iDRAC runs when its server doesn't, and it is reached over the network.", expert="20 hosts and their BMCs."), ms=20_000),
        beat("which-socket", "Two sockets to choose from", "Its own socket, or the server's", ["uses", "idracs"], dict(
            novice="To be reached, an iDRAC needs a socket. It has its own at the back. In the settings it can also be told to use the server's.",
            standard="The iDRAC can use its own socket or one of the server's. It is one line in the settings.", expert="NIC Selection: Dedicated or LOM."), whole=True, ms=18_000),
        beat("two-cables-each", "Two cables for each server", "Every iDRAC has a cable of its own", ["switch", "servers", "idracs"], dict(
            novice="With a socket each, there are two cables to every server. The network box, called a switch, has 48 sockets. 20 are yellow for the servers and 20 are blue for the iDRACs. It is nearly full.",
            standard="Two cables for each server take 40 of the switch's 48 ports, 20 in yellow for the servers and 20 in blue for the iDRACs.", expert="40 of 48 ports, half of them for management."), whole=True),
        beat("twenty-cables-less", "Twenty cables less", "All of them share, and 20 cables come out", ["switch", "servers", "idracs"], dict(
            novice="Now the iDRACs use the servers' sockets. The blue ones are gone, twenty cables lie on the floor, and everything still answers. It looks like something for nothing.",
            standard="With shared sockets, 20 ports are free again, and everything answers as before.", expert="Shared: 20 ports freed, all reachable."), whole=True, ms=26_000,
             question=question(L, dict(novice="Tomorrow somebody makes a mistake at the switch, and no server can be reached. How do you get to the iDRACs then?",
                                       standard="The switch drops off the network, and no server answers. How are the iDRACs reached now?", expert="Switch down, shared LOM. Path to the iDRACs?"),
                               [(dict(novice="As always, because an iDRAC is a computer of its own", standard="As always, since an iDRAC runs on its own", expert="Unaffected, separate BMC"), False),
                                (dict(novice="Not at all, unless somebody named another socket to step in", standard="Not at all, unless another socket was named to step in", expert="None, barring a failover LOM on another switch"), True),
                                (dict(novice="By way of the server it sits in", standard="Through the server's own system", expert="In-band through the host"), False)],
                               dict(novice="The iDRAC is awake and well. But its only cable goes into the switch that has failed.", standard="It runs on its own, and it has no road of its own. Its only cable ends in that switch.",
                                    expert="Independent power and CPU, shared network path."))),
        beat(SIGNATURE_STEP_ID, "It was the same door", "A wrong setting at the switch", ["switch", "servers", "idracs", "desk"], dict(
            novice="It is morning, and the switch is off the network. All the servers have turned orange. Now you would like to go round the house and look in by the back door. But last summer somebody closed the back door to save "
                   "twenty cables. The twenty helpers inside are all awake, and none of them can hear you. Somebody has to get into a car.",
            standard="One wrong setting, and none of the twenty servers can be reached. This is the hour for which every one of them has an iDRAC. All twenty iDRACs are running, and all twenty are behind the same switch. The "
                     "back door and the front door were the same door. Somebody has to drive there.",
            expert="One fault, 0 of 20 hosts and 0 of 20 BMCs. Out-of-band had become in-band."), whole=True, ms=36_000),
        beat("a-second-road", "A road of its own, and what it costs", "The same mistake, with a second switch", ["second-switch", "idracs", "desk"], dict(
            novice="In this rack the same mistake was made. The servers are gone here too. But the blue road at the bottom goes to a second, small switch, and all twenty iDRACs answer. It costs twenty cables and one more box. Their own "
                   "cables in the big switch wouldn't have been enough.",
            standard="With cables of their own into a second switch, all twenty iDRACs answer during the same fault. The price is 20 cables and another switch. Try the other connections under the map on the first page.",
            expert="Dedicated ports on a separate switch: 20 of 20 BMCs up. Cost: 20 ports and a switch."), whole=True, ms=28_000),
    ],
)
