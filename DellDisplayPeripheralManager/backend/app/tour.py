"""The tour of the shared keyboard: up to the black screen that nobody can answer from across the network."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nobody-there-to-type"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="One keyboard and two computers. A short walk with a key press, from your finger to the other machine, and to the moment when it gets lost.",
            standard="Seven stops with a keyboard that is shared over the network, up to the point where the other end isn't running.", expert="Network KVM, and where a software agent stops."),
    beats=[
        beat("one-desk", "One desk, two computers", "Two computers, one keyboard", ["first-pc", "second-pc", "shared-keys", "switch-box"], dict(
            novice="Two computers stand on one desk, and there is only one keyboard. The old answer is a small box with a switch, and cables to both.",
            standard="The keyboard and mouse belong to the first computer, and the second one needs them now and then. The usual answer is a switch box with cables.",
            expert="Two PCs, one set of input devices. Reference: hardware KVM."), ms=18_000),
        beat("two-copies", "One reads, one types", "The same program on both", ["sender", "network", "receiver"], dict(
            novice="Dell's free program does it without a box. One copy reads what you type. The key presses go through the office network, and the other copy types them.",
            standard="Display and Peripheral Manager runs on both computers. One copy reads the keys and sends them over the network, and the other enters them.",
            expert="DDPM on both ends, over the LAN."), whole=True, ms=22_000),
        beat("five-good-minutes", "Over the side of the screen", "Typing across", ["ten-minutes", "sender", "network", "receiver"], dict(
            novice="You push the mouse over the side of the screen, and it appears on the other computer. For five minutes every key arrives. The green squares at the top count them.",
            standard="Moving the pointer across changes computers. Five minutes pass, a file goes over too, and every key arrives. The upper row of the strip is green.",
            expert="300 s, no loss, one file."), whole=True, ms=24_000,
             question=question(L, dict(novice="Now the second computer restarts. On a black screen it says: press any key to go on. What do you do?",
                                       standard="The second computer restarts and asks for a key before Windows has loaded. What do you do?", expert="POST prompt on the target. What works?"),
                               [(dict(novice="Press a key on the shared keyboard, as before", standard="Press it on the shared keyboard", expert="Send it over Network KVM"), False),
                                (dict(novice="Take a keyboard with a cable and plug it into that computer", standard="Plug a keyboard into that computer", expert="Local HID"), True),
                                (dict(novice="Move the mouse over to it first", standard="Move the mouse over to it", expert="Re-cross the pointer"), False)],
                               dict(novice="The copy of the program over there hasn't started yet. Only a keyboard with a cable can be heard.",
                                    standard="Before the system has loaded, no program runs that could take the key. A keyboard on a cable needs none.", expert="No agent before the OS. Local HID works."))),
        beat(SIGNATURE_STEP_ID, "Nobody there to type", "Nobody there to type", ["receiver", "second-system", "network", "ten-minutes"], dict(
            novice="You press a key, and it goes out into the network as always. But over there nobody is listening. The program that should type it can only start once Windows has loaded, "
                   "and Windows is waiting for the key. So the computer waits for you, and you can't get to it. A box with a cable would have reached it, because a cable needs nobody at "
                   "the other end.",
            standard="The key press goes out and nobody takes it. The receiving program starts only after the system has loaded, and the system waits for the key. In the strip the upper row "
                     "turns orange, and the row of the switch box stays green. To a computer a switch box is just a keyboard, so it works on a black screen too.",
            expert="Deadlock by design: the agent needs the OS, the OS needs the key. Hardware KVM is plain HID and works at POST."), whole=True, ms=38_000),
        beat("the-drawer", "The old keyboard", "Back, with the old keyboard", ["old-keys", "second-pc", "ten-minutes"], dict(
            novice="After two minutes the old keyboard comes out of the drawer. One key, a password, and the computer is back. Then the two copies of the program need a moment to find "
                   "each other.",
            standard="An old keyboard answers the question and signs in. Then the link needs some 25 seconds to come back. Dell reported 20 to 30 for an older version on the Mac.",
            expert="Local input, logon, then reconnect."), whole=True, ms=20_000),
        beat("the-count", "Seven minutes of ten", "Typing across again", ["ten-minutes", "switch-box", "old-keys"], dict(
            novice="In the end the program worked for seven of the ten minutes, and the box would have worked for all ten. But the box costs money and cables. The program is free. If you use it, "
                   "keep the old keyboard.",
            standard="420 of 600 seconds, against 600 for a switch box that costs money and needs a cable to each computer. On a desk where restarts are rare, the free program is the better "
                     "deal, as long as a spare keyboard is near. On separate networks it doesn't work at all.",
            expert="420 of 600 s for free, or 600 of 600 for hardware. Same LAN or nothing."), whole=True, ms=28_000),
    ],
)
