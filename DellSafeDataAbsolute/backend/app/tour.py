"""The tour: the program goes, the program comes back, and then the case in which it can't."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-seed-has-to-be-planted"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a stolen laptop, to see how a program can survive a wiped disk, and what somebody has to do beforehand.",
            standard="Seven stops: a program on the disk, a small part below it, two thefts and one sale.", expert="Absolute Persistence: self-heal, activation, disposal."),
    beats=[
        beat("only-a-file", "A laptop, cut open", "A program is only a file", ["disk", "program"], dict(
            novice="On the left is one laptop, cut open. The upper box is its disk. One of the programs on it tells the company where the laptop is. It is a file like any other, and a thief can wipe it away in minutes.",
            standard="On the left one laptop, on the right the hundred it belongs to. The program that reports is a file on the disk, and it goes when the disk is wiped.",
            expert="Agent on disk. Reimage kills it."), ms=20_000),
        beat("below-the-disk", "A seed below the disk", "Something below the disk", ["firmware", "seed", "bios-setting"], dict(
            novice="Under the disk is the firmware, on the main board. Dell puts a small part of the program in there, like a seed in the ground. Wiping the disk doesn't reach it. The setting beside it says "
                   "\"enabled\". Keep that word in mind.",
            standard="The firmware is on the main board and survives a new disk. A small part of Absolute sits in it from the factory. The BIOS entry beside it reads \"enabled\".",
            expert="Persistence module in BIOS, enabled from factory."), ms=22_000),
        beat("five-stolen", "Five are taken", "Five are stolen and wiped", ["fleet", "program", "seed"], dict(
            novice="These hundred laptops have been in use for a month. Five of them get stolen and wiped. They are the yellow squares. On the left the program is gone. The seed is still green.",
            standard="Five laptops that were in daily use are stolen and wiped. The program is gone from each. The part in the firmware is still there.",
            expert="5 reimaged. Agent gone, module intact."), whole=True, ms=20_000),
        beat("back-again", "It grows back", "It grows back", ["seed", "program", "server", "fleet"], dict(
            novice="Four of the thieves go online. The seed puts the program back, and the program calls the server. The company can see four of its five laptops. The last one has never gone online, so it stays yellow.",
            standard="Four go online. The part in the firmware puts the program back, and four laptops report again. The fifth is offline and silent.",
            expert="4 of 5 self-heal and call in."), whole=True, ms=26_000,
             question=question(L, dict(novice="Now a thief takes a new laptop that is still in its box. Its setting says \"Absolute: enabled\". The thief sets it up and goes online. Does it call the company?",
                                       standard="A new laptop with \"Absolute: enabled\" in its BIOS is stolen in its box. The thief sets it up and goes online. Does it report?",
                                       expert="Stolen boxed, BIOS says enabled, thief online. Does it call in?"),
                               [(dict(novice="Yes, because the setting says that it is on", standard="Yes, it is enabled", expert="Yes, enabled at factory"), False),
                                (dict(novice="No, because nobody has ever used the program on it", standard="No, the program was never installed on it", expert="No, never activated"), True),
                                (dict(novice="Yes, but only after a day or two", standard="Yes, after the next few starts", expert="Yes, after a delay"), False)],
                               dict(novice="\"Enabled\" only means that the seed may be woken. That happens when the program is installed and reaches its server for the first time, and nobody had done that.",
                                    standard="Enabled is only permission. The part wakes when the program first reaches its server, and on this laptop that never happened.",
                                    expert="Enabled is not activated. No first call, no self-heal."))),
        beat(SIGNATURE_STEP_ID, "The seed has to be planted", "Stolen while still in the box", ["seed", "bios-setting", "fleet"], dict(
            novice="The same thieves, the same laptops, and nothing comes back. Look at the two blocks in the firmware. The setting says \"enabled\", and the seed is grey. It has been asleep since the factory, "
                   "because nobody ever installed the program and let it reach its server. The five orange squares are lost to the company for good.",
            standard="The entry says \"enabled\" and the part is still asleep. It wakes only when the program has been installed and has reached its server once, and these five never left their boxes. "
                     "They look protected and aren't. The only hint in the BIOS menu is that the entry isn't greyed out.",
            expert="Enabled, never activated: 5 unrecoverable. Activation, not the BIOS flag, is the control."), whole=True, ms=36_000),
        beat("once-before-the-shelf", "Start it once", "Started once before the shelf", ["seed", "program", "fleet"], dict(
            novice="The remedy is a few minutes of work. Switch each new laptop on, let the program reach its server, and only then put it on the shelf. After that a laptop from the storeroom comes back just like the others.",
            standard="Install the program and go online once before storage. Then the next five from the storeroom behave like laptops in daily use: four report, one is silent.",
            expert="Pre-stage and call once. Then 4 of 5 return."), whole=True, ms=22_000),
        beat("let-it-go", "The price: it holds on", "One is sold and not let go", ["program", "bios-setting", "console"], dict(
            novice="A program that can't be removed by a thief can't be removed by an honest buyer either. Somebody buys this old laptop, wipes it, and still has the seller looking over their shoulder. "
                   "So a company has to let go of a laptop on the web page before it sells it.",
            standard="What a thief can't remove, a buyer can't remove either. A laptop sold without being released keeps reporting to the seller. Releasing it in the console belongs on the list for every sale. "
                     "Try the box and the shelf yourself under the map on the first page.",
            expert="Persists against the new owner too. Unenroll before disposal."), whole=True, ms=26_000),
    ],
)
