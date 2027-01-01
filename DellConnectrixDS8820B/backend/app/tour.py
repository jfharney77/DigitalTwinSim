"""The DS-8820B's tour: one optic everywhere, then the other one everywhere, then both."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "three-speeds-back-no-further"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along a storage switch, to find out why the newest part in a socket can leave an old server without a connection.",
            standard="Seven stops at the DS-8820B, with 48 cables, four ages of equipment and two kinds of optic.", expert="DS-8820B: optic reach against a mixed estate."),
    beats=[
        beat("the-switch", "A crossing point for storage", "A box with 56 sockets", ["front"], dict(
            novice="The long box at the top is a switch. Servers reach their shared storage through it. It has 56 sockets, and each needs a small part, an optic, that "
                   "turns electricity into light.",
            standard="The Connectrix DS-8820B, one rack unit with up to 56 ports. Each port works through the optic that is pushed into it.",
            expert="DS-8820B: 1U, 56 SFP+ ports."), ms=20_000),
        beat("four-ages", "Machines of four ages", "Forty-eight cables, four ages", ["storage", "servers-64", "servers-32", "servers-16"], dict(
            novice="Below it are the things to be connected. The storage on the left is brand new. The eight laboratory servers on the right are from 2016. A storage network usually "
                   "looks like this, because nobody replaces everything at once.",
            standard="48 cables lead to storage at 128 gigabits a second and to servers at 64, 32 and 16. The switch works at all four speeds.",
            expert="Targets at 128G; hosts at 64, 32 and 16G."), whole=True),
        beat("the-ladder", "Each optic knows three speeds", "What each optic speaks", ["optic-64", "optic-128", "rung-16", "rung-32", "rung-64", "rung-128"], dict(
            novice="At the bottom is a ladder of speeds. The blue bar shows what the older optic knows, and the yellow bar what the newer one knows. Each covers three rungs. "
                   "Two ends of a cable agree on the highest rung they share.",
            standard="The 64G optic covers 16 to 64 and the 128G optic covers 32 to 128. A cable runs at the highest speed both ends know.",
            expert="64G: 64/32/16. 128G: 128/64/32."), whole=True, ms=24_000),
        beat("older-everywhere", "The older optic everywhere", "The 64G optic everywhere", ["front", "storage", "servers-16"], dict(
            novice="With the blue optic in every socket, everything is connected. Only the new storage is held back, at half its speed. So the owner wants the newest optic.",
            standard="64G optics in every port light all 48 cables and hold the new storage to 64, half of what it can do. The owner orders the newer ones.",
            expert="64G everywhere: all up, targets at half rate."), whole=True, ms=26_000,
             question=question(L, dict(novice="A server from 2016 knows the speed 16 and slower ones. Its cable now goes into a socket with the newest optic. What happens?",
                                       standard="A server with a 16G card is plugged into a port with a 128G optic. What happens?", expert="16G HBA on a 128G optic?"),
                               [(dict(novice="It runs at 16, because the switch works at 16 as well", standard="It runs at 16", expert="Links at 16G"), False),
                                (dict(novice="It stays dark, because the two ends share no speed", standard="It stays dark", expert="No link"), True),
                                (dict(novice="It runs at 32, the lowest speed of the optic", standard="It runs at 32", expert="Links at 32G"), False)],
                               dict(novice="The optic goes no lower than 32 and the server goes no higher than 16. The switch knows 16, but it can only speak through the optic.",
                                    standard="The optic stops at 32 and the card at 16. The switch supports 16, and the optic in the port does not.",
                                    expert="Port supports 16G; the optic's floor is 32G."))),
        beat(SIGNATURE_STEP_ID, "Three speeds back and no further", "The 128G optic everywhere", ["front", "storage", "servers-16", "rung-16"], dict(
            novice="The storage on the left is at full speed. On the right, eight servers have lost their connection. Look at the ladder: the yellow bar doesn't reach the rung "
                   "marked 16. Nothing is broken. The switch knows that speed, and the old servers know it, and the part between them does not. The data sheet lists all "
                   "four speeds, and that is true of the switch and not of the optic.",
            standard="128G optics give the storage its full speed and leave eight servers dark. The switch supports 16, as its data sheet says. The optic reaches its own speed and "
                     "the two before it, which ends at 32. Nobody at the switch can see beforehand what is at the other end of a cable.",
            expert="128G floor is 32G: eight 16G hosts in No_Sync. The sheet's 16G holds for the port, with a 64G optic."), whole=True, ms=38_000),
        beat("both-kinds", "The way out, and its price", "Eight of the older optic go back", ["ports-16", "servers-16", "shelf"], dict(
            novice="Eight blue optics go back in for the eight old servers, and everybody is connected at their own best speed. From now on there are two kinds of spare part "
                   "in the drawer and a list on the wall. Eight sockets of a very fast switch work at an eighth of their speed.",
            standard="Eight 64G optics for eight old servers, and all 48 cables run at their best. It costs a second kind of spare, a list of ports, and eight ports working "
                     "at 16 out of 128.",
            expert="8 × 64G optics restore the 16G hosts. Two SKUs, one port map."), whole=True, ms=26_000),
        beat("own-speed", "Each cable keeps its own speed", "A slower server reads from fast storage", ["storage", "ports-storage", "ports-32", "servers-32"], dict(
            novice="When a slower server reads from the fast storage, it still gets its data at 32. The new storage helps because many servers share it. It doesn't make one "
                   "old server quicker. Try your own mix of machines under the map on the first page.",
            standard="A server at 32 reading from storage at 128 receives 32. The fast ports pay off because many servers share them.",
            expert="Rates are per link; 128G targets pay off through fan-in."), ms=22_000),
    ],
)
