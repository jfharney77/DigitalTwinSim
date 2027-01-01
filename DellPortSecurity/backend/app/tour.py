"""The tour: a list at every socket, two small numbers, and somebody with a copied name."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "a-badge-is-not-a-face"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along 48 sockets in an office, to see whom a list of numbers keeps out.", standard="Eight stops on one office floor, from no list at all to a copied address.", expert="Port security on an access switch, up to MAC spoofing."),
    beats=[
        beat("one-floor", "One floor, 48 sockets", "Every socket leads into the network", ["desks", "phones", "sockets"], dict(
            novice="On the left are the devices of one office floor. Forty computers have a socket each. Eight more sit behind a telephone and share its socket. All of them lead to the switch in the middle.",
            standard="Fifty-six devices on 48 sockets: forty computers alone, and eight behind a phone.", expert="56 hosts on 48 ports."), whole=True, ms=18_000),
        beat("nobody-watches", "Everybody is in", "Nobody watches", ["strangers", "network"], dict(
            novice="Under one desk somebody has put a small box with four strange devices. As the switch comes from the factory, it lets them in like everybody else.",
            standard="Four strange devices hang on a box under a desk. As delivered, the switch lets them in with everybody else.", expert="Default off: rogue hosts forward."), whole=True, ms=16_000),
        beat("one-name", "One name for each socket", "One name for each socket", ["phones", "strangers", "rule"], dict(
            novice="Now each socket has a list with room for one name. The strangers are out. But look at the lower row behind the phones, in blue. Those eight computers belong here. Their phone spoke first, and the list was full.",
            standard="With one address a port the strangers are out, and the eight computers behind phones are too, in blue. The phone was heard first.", expert="Max 1: 4 rogues and 8 phone-attached PCs dropped."), whole=True, ms=24_000),
        beat("two-names", "Two small numbers", "Two names where there is a phone", ["phones", "rule", "network"], dict(
            novice="Two names where there is a phone, and everybody who belongs here is in. The strangers are still out. That is as good as it gets.",
            standard="With two addresses on the phone ports, all 56 are in and the four strangers are out.", expert="Max 2 on phone ports: clean."), whole=True, ms=18_000),
        beat("swapped-desks", "The switch doesn't know people", "Two colleagues swap desks", ["desks", "log"], dict(
            novice="Two colleagues change desks, and both are refused, because their numbers stand on the lists of the old sockets. The switch looks at a number and a socket, and at nothing else.",
            standard="Two colleagues swap desks, and both are refused. The switch compares an address with a port and nothing else.", expert="Station move: two violations."), whole=True, ms=26_000,
             question=question(L, dict(novice="A stranger pulls the plug of a colleague's computer and lets their own laptop say the same number at the same socket. What does the switch do?",
                                       standard="A stranger unplugs a computer and uses its address for their own laptop, at the same socket. What does the switch do?", expert="Spoofed MAC on the owner's port, owner unplugged. Switch reaction?"),
                               [(dict(novice="It writes a warning in the log", standard="It logs a violation", expert="Logs a violation"), False),
                                (dict(novice="It lets the laptop in and writes nothing", standard="It lets the laptop in and logs nothing", expert="Forwards, no log"), True),
                                (dict(novice="It shuts the socket until somebody comes", standard="It shuts the port", expert="Shuts the port"), False)],
                               dict(novice="The number and the socket are right, and the switch looks at nothing else. To it nothing has happened.",
                                    standard="Address and port match the list, and the switch has nothing else to compare.", expert="MAC and port match: no violation."))),
        beat(SIGNATURE_STEP_ID, "A badge is not a face", "A stranger says our number", ["strangers", "sockets", "known", "log"], dict(
            novice="One of the strangers is in, in orange. The laptop says the number of a computer that has been unplugged. The switch hears the right number at the right socket and opens. On the right 56 names are known, as they should "
                   "be, and nothing new is in the log. The list is like a doorman who reads name badges and never looks at the face. And every device writes its own badge.",
            standard="The stranger's laptop uses the address of an unplugged computer. The switch sees the right address on the right port. The lists still hold 56 names, and the log says nothing new. An address is a badge that every "
                     "device writes for itself.",
            expert="Spoofed MAC on its home port: 56 secure entries, zero violations, one intruder."), whole=True, ms=36_000),
        beat("ask-for-a-proof", "What it takes instead", "Ask for a proof and not for a name", ["rule", "strangers", "network"], dict(
            novice="If that matters, the switch has to ask for a proof, something that can't be read off a sticker. Then all the strangers are out again. But every device needs such a proof, and a server that checks it has to run day and "
                   "night. Under the map on the first page you can set the lists yourself.",
            standard="A check by proof, 802.1X, keeps out the copied address. It costs a proof on every device and a server that always answers. Under the map on the first page you can set the lists yourself.",
            expert="802.1X closes it, for the price of credentials and RADIUS."), whole=True, ms=24_000),
    ],
)
