"""The 10GBASE-T module's tour: up to the order that went too far, and what a moved rack does."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "thirty-metres-not-a-hundred"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A walk along a hall full of servers, to see how far a very small part can reach.", standard="Seven stops along the cable tray, from the switch to the far end.",
            expert="SFP+ 10GBASE-T: reach at 10G."),
    beats=[
        beat("the-switch", "A switch with cages", "A switch without a copper socket", ["switch"], dict(
            novice="This is a hall with computers, seen as a plan. On the left stands the switch, the box that everything is plugged into. Its small openings are called cages, and each takes a module for one cable. So far they are only for glass.",
            standard="A hall drawn along its cable tray. On the left is a fibre switch with 48 cages, and none of them has a copper socket.", expert="48-cage SFP+ switch, hall to scale."), ms=20_000),
        beat("the-servers", "Servers that know only copper", "24 servers that know only copper", ["rack-1", "rack-2", "rack-3", "rack-4", "rack-5", "rack-6"], dict(
            novice="These six racks hold 24 servers. All of them have an ordinary copper network socket. The number on each rack says how long its cable is, from 7 metres next door to 72 metres across the hall.",
            standard="24 servers with copper ports, on 7 to 72 m of cable. The racks stand at their true distance from the switch.", expert="24 copper hosts, 7 to 72 m."), whole=True, ms=21_000),
        beat("the-module", "The part that joins them", "A copper socket for the near ones", ["module", "switch", "rack-1", "rack-2", "rack-3"], dict(
            novice="Here is the product, a metal stick as long as a finger. One end slides into a cage. The other end is an ordinary network socket. Fourteen of them go in, and the fourteen nearest servers are connected at full speed.",
            standard="The module turns a cage into a copper socket. Fourteen of them connect the three near racks at 10 Gb/s, for $14,266.", expert="14 modules, three near racks, 10G."), whole=True, ms=22_000),
        beat("the-next-order", "It went well, so ten more", "A copper socket for the near ones", ["rack-4", "rack-5", "rack-6", "tray-far"], dict(
            novice="Ten servers are still waiting, farther down the hall. Their cables are good ones. On a switch with built-in copper sockets such a cable carries the full speed for a hundred metres.",
            standard="Ten servers remain, at 44 to 72 m. Built-in copper sockets would serve them at 10 Gb/s without trouble.", expert="Remaining hosts at 44 to 72 m, fine for native ports."), whole=True, ms=24_000,
             question=question(L, dict(novice="A cable of 58 metres ran at full speed on a built-in socket. Now it is plugged into this module. What can you count on?",
                                       standard="A 58 m cable carried 10 Gb/s on a built-in socket. What can you count on when it goes into this module?", expert="58 m of Cat 6A, native 10G. On the module?"),
                               [(dict(novice="The same full speed, because the socket and the cable are the same", standard="10 Gb/s, as before", expert="10G"), False),
                                (dict(novice="Only a tenth of the speed, because the cable is longer than the module is made for", standard="1 Gb/s, because the cable is too long for the module at 10", expert="1G"), True),
                                (dict(novice="Nothing, because this plug doesn't fit into the module", standard="Nothing, because the plug doesn't fit", expert="No fit"), False)],
                               dict(novice="The plug fits. At full speed the module is made for 30 metres, and for a longer cable Dell promises only a tenth of it.",
                                    standard="Dell's sheet gives the module 30 m at 10 Gb/s and 100 m at 1 Gb/s. 58 m lies between the two.", expert="30 m at 10G, 100 m at 1G."))),
        beat(SIGNATURE_STEP_ID, "Thirty metres, not a hundred", "The same module for the far ones", ["reach-module", "reach-socket", "rack-4", "rack-5", "rack-6"], dict(
            novice="Look at the bars. The upper one is the module at full speed, and it ends after the third rack. The lowest one is a socket built into a switch, and it goes to the end of the hall. The ten new plugs all clicked in. Behind each is a "
                   "cable that is too long, and nothing on the module says so.",
            standard="The upper bar is the module at 10 Gb/s: 30 m. The lowest is a built-in socket: 100 m. The ten orange servers are plugged in and out of range. For their distance Dell promises 1 Gb/s, and the plug looks the same as the others.",
            expert="Module 30 m against native 100 m at 10G. Ten links out of spec, with no visible sign."), whole=True, ms=36_000),
        beat("glass-for-the-far", "What the mistake cost", "Glass for the far ones", ["rack-4", "rack-5", "rack-6", "spent"], dict(
            novice="The far servers get glass, drawn in blue, and everything runs at full speed. Ten of the copper modules are now left over. They cost more than ten thousand dollars.",
            standard="Fibre cards put the far servers right. Ten copper modules worth $10,190 lie in a drawer.", expert="Fibre for the tail; $10,190 of modules idle."), whole=True, ms=22_000),
        beat("the-moved-rack", "A rack moves in spring", "A rack moves, and four connections get worse", ["free-place", "tray-far", "reach-module"], dict(
            novice="Later one rack moves to the far end, on a longer cable. Nobody touched the network, and four connections have lost what they were promised. With this module the length of the cable belongs on a list. If most of your servers "
                   "have copper, buy a switch with the sockets built in.",
            standard="Moving a rack from 7 to 86 m takes four servers out of range with the same modules. Keep a list of cable lengths. Where most servers have copper, a switch with built-in sockets is the better buy.",
            expert="Moves break the budget: track lengths. Mostly copper hosts: buy native ports."), whole=True, ms=27_000),
    ],
)
