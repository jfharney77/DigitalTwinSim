"""The Latitude 7455's tour: up to the driver that nobody can translate."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "no-translation-for-a-driver"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a laptop that speaks another language than most of its programs, and how far a translator gets it.",
            standard="Seven stops through the Latitude 7455 and the software on it, to find the few programs that hold up a move.", expert="Latitude 7455: native, emulated, blocked."),
    beats=[
        beat("the-laptop", "A laptop, seen from below", "A laptop with an Arm processor", ["processor", "battery", "memory"], dict(
            novice="On the left is a laptop with its bottom taken off. It is an ordinary business laptop with one unusual part. Its processor is of the kind used in phones, called Arm.",
            standard="The Latitude 7455 from below. The part that matters is the processor, an Arm one with 12 cores.", expert="Latitude 7455, X1E-80-100."), ms=19_000),
        beat("layers", "Programs on top, drivers inside", "Software in layers", ["native", "foreign", "windows", "driver"], dict(
            novice="On the right is the software. Programs stand on top of Windows. A driver is a small piece of software that sits inside Windows, for instance to work a printer.",
            standard="The software as layers: programs above, Windows below them, and drivers inside Windows.", expert="User mode above, kernel mode inside the frame."), whole=True, ms=21_000),
        beat("three-piles", "Forty programs in three piles", "Forty programs, three piles", ["native", "foreign", "needs-driver"], dict(
            novice="A company uses forty programs. In green are the ones made for this processor, twenty-two. In blue are sixteen made for the other kind. In orange are two that bring a driver.",
            standard="One company's forty: 22 built for Arm in green, 16 built for Intel or AMD in blue, and 2 that bring a driver in orange.", expert="22 native, 16 x64, 2 with drivers."), whole=True, ms=21_000),
        beat("translated-once", "Translated, and kept", "Translated at the first start", ["foreign", "translator", "block-store", "windows-core"], dict(
            novice="A blue program starts. Windows translates it a piece at a time and keeps the pieces. It works, a little slowly the first time.",
            standard="A program built for Intel starts. Its blocks are translated as they are reached, and kept in a store.", expert="First launch: JIT, then cache."), whole=True, ms=20_000),
        beat("kept-for-tomorrow", "Quicker the second day", "The second start is quicker", ["block-store", "translator", "windows-core"], dict(
            novice="The next day most of the pieces are already there. So translation covers sixteen programs that were never meant for this laptop. What about the rest?",
            standard="On the second start most blocks come from the store. Translation has made sixteen foreign programs usable.", expert="Second launch: cache hits."), whole=True, ms=24_000,
             question=question(L, dict(novice="Which of these can this laptop not run by translating it?", standard="Which of these can't this laptop run by translating it?",
                                       expert="Which one can't be emulated?"),
                               [(dict(novice="An accounting program from many years ago", standard="An old accounting program", expert="An old x64 LOB application"), False),
                                (dict(novice="The driver of a measuring device, made for Intel computers", standard="A measuring device's driver, built for Intel", expert="An x64 kernel driver"), True),
                                (dict(novice="A small program from 2009, made for 32-bit Windows", standard="A 32-bit program from 2009", expert="A 32-bit x86 application"), False)],
                               dict(novice="The first and the last stand on top of Windows, where the translator can reach them. A driver goes inside Windows.",
                                    standard="Age doesn't matter and neither does 32 bits. Both programs run above Windows; a driver runs inside it.", expert="Emulation is user mode only."))),
        beat(SIGNATURE_STEP_ID, "No translation for a driver", "A driver cannot be translated", ["needs-driver", "driver", "translator", "windows"], dict(
            novice="The VPN program, which links people at home to the office, wants to put its driver inside Windows. Follow the orange line. It goes straight past the translator, because the translator "
                   "works above Windows and the driver goes inside. The driver was written for the other processor, so Windows turns it away. No setting helps. The company has to wait for the VPN's maker.",
            standard="The VPN client brings a driver built for Intel, and Windows will not load it. The translator serves programs above Windows and never sees what goes inside. There is no setting for "
                     "this. Two programs out of forty now decide when the company can move, and the answer lies with their makers.",
            expert="x64 driver, ARM64 kernel: no load, no workaround. Two of forty gate the rollout."), whole=True, ms=36_000),
        beat("other-peoples-work", "Who fixed it", "A year on, thanks to other people", ["native", "foreign", "needs-driver", "driver"], dict(
            novice="A year later five more programs are green, because their makers did the work. One still can't run. On an Intel laptop all forty would have run on day one. If your company depends on old "
                   "devices, that is the one to buy.",
            standard="After a year it is 27, 12 and 1, all through releases by other firms. The same forty on an Intel laptop run on day one. Whoever depends on an old driver should buy that.",
            expert="27 / 12 / 1. x64 baseline 40 / 0 / 0. Old drivers: stay on x64."), whole=True, ms=25_000),
    ],
)
