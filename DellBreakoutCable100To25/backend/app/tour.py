"""The breakout cable's tour: up to the repair that took three healthy servers off, and the way out."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-plug-four-servers"

_WIRES_A = [f"wire-a{i}" for i in range(1, 5)]
_SERVERS = [f"server-{i}" for i in range(1, 5)]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along a cable with five ends, to find out what the four at one side share.",
            standard="Seven stops along a breakout cable, up to the day when it has to be changed.", expert="QSFP28 to 4 x SFP28: logical independence, physical coupling."),
    beats=[
        beat("too-big", "One large port, four small servers", "A port too big for one server", ["switch-a", *_SERVERS], dict(
            novice="On the left is a switch, the box that joins servers to a network. One of its sockets can carry 100 gigabits a second. The four servers in the middle can each take "
                   "25. One server alone would waste most of it.",
            standard="A switch port of 100 Gb/s on the left, and four servers with 25 Gb/s each in the middle. One of them alone would waste three quarters of the port.",
            expert="100G port, 25G hosts."), ms=20_000),
        beat("five-ends", "A cable with five ends", "One plug, four ends", ["plug-a", *_WIRES_A], dict(
            novice="This is the cable. One thick plug goes into the switch, and four thin wires leave it, one for each server. The switch treats them as four sockets with four names. No server "
                   "can tell that it shares a cable.",
            standard="The breakout cable: one thick plug at the switch, four thin ends for the servers. The switch splits the port, so each server has a port with a name of its own.",
            expert="QSFP28 to 4 x SFP28, 4x25G mode, four interfaces."), whole=True),
        beat("all-connected", "Four servers on one port", "One cable, four servers", ["switch-a", *_SERVERS, "online"], dict(
            novice="With one cable, all four are on the network. It took a single socket and a single plug. That is why racks are often wired like this.",
            standard="One port, one plug, four servers at full speed. It is tidy and cheap: $114.75 for each server.",
            expert="Four links up on one port, $114.75 a host."), whole=True, ms=18_000),
        beat("one-loose", "One wire, one server", "A thin plug comes loose", ["wire-a2", "server-2", "online"], dict(
            novice="Someone behind the rack catches the wire of server 2. That server is off the network, in orange, and the other three don't notice. When they look closer, the wire turns "
                   "out to be damaged.",
            standard="The thin plug at server 2 comes loose. One server is off, and the other three carry on. A closer look shows that the wire is damaged.",
            expert="Leg 2 down, blast radius one. Diagnosis: bad strand."), whole=True, ms=25_000,
             question=question(L, dict(novice="One of the four thin wires is damaged. What has to be done?", standard="One of the four thin ends is damaged. What does the repair take?",
                                       expert="One bad leg. What is the repair?"),
                               [(dict(novice="Only that wire is changed", standard="A new thin end", expert="Swap the leg"), False),
                                (dict(novice="The whole cable is changed, and all four servers lose their link meanwhile", standard="A new cable, with all four links down meanwhile",
                                      expert="Swap the assembly, four links down"), True),
                                (dict(novice="The switch has to be replaced", standard="A new switch", expert="RMA the switch"), False)],
                               dict(novice="The four wires are fixed to the one thick plug, so they can only be changed together.",
                                    standard="Wires and plugs are one piece, and the thick plug has to come out.", expert="Single assembly; the QSFP28 end must be pulled."))),
        beat(SIGNATURE_STEP_ID, "One plug, four servers", "The whole cable has to come out", ["plug-a", *_WIRES_A, *_SERVERS, "blameless"], dict(
            novice="The thick plug is out, and all four wires and all four servers have gone orange. The damaged wire belonged to server 2. Servers 1, 3 and 4 had nothing wrong with them, and they are off as well, "
                   "because their wires end in the same plug. The fault was one server's trouble. The repair is everybody's.",
            standard="To change one wire the thick plug had to be pulled, and four servers are off. Three of them had nothing wrong. The fault was the trouble of one server, and the repair is "
                     "the trouble of four.",
            expert="Fault radius one, repair radius four: three healthy hosts down."), whole=True, ms=35_000),
        beat("a-second-way", "A second way out", "A new cable, and one to a second switch", ["switch-b", "plug-b", *_SERVERS], dict(
            novice="So a second switch and a second cable are added on the right, in blue. Every server now has two links. On a good day one of them is not needed, and it looks like "
                   "waste.",
            standard="A second cable leads to a second switch, in blue. Every server has two links, and on a normal day that looks like waste.",
            expert="Dual-homed over a second breakout: 2N."), whole=True, ms=22_000),
        beat("pulled-again", "Pulled again, and nobody notices", "The first cable comes out again", ["plug-a", *_SERVERS, "online"], dict(
            novice="The first cable is changed again. Four links go, as before, but every server stays on through the blue one. This peace had a price: a second cable for 459 dollars, a socket on a "
                   "second switch, and a second socket in every server. Before you plug in the first cable, decide who may be off while it is changed.",
            standard="The same plug is pulled, the same four links go, and no server is lost. It took a second cable at $459, a port on a second switch and a second socket in each server. "
                     "Whoever does without it should know who will be off during a repair.",
            expert="Plug A out, no host lost. Cost: another cable, another 100G port, dual-port NICs."), whole=True, ms=28_000),
    ],
)
