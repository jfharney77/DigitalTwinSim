"""The Lifecycle Controller's tour: a new card that turns into the old one."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-new-one-turns-old"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short look into an open server on the day one of its cards dies, to see what becomes of the new one.",
            standard="Seven stops through a repair, up to the restart at which a new card turns into the old one.", expert="LC Part Replacement: defaults and side effects."),
    beats=[
        beat("two-cards", "A server with its lid off", "A server with two cards", ["card", "raid", "disks"], dict(
            novice="This is an open server, drawn as blocks. The network card is at the top. Below it is the RAID controller, which looks after the disks. Each small square is one setting that somebody chose "
                   "when the server was new.",
            standard="An open server with a network card, a RAID controller and eight disks. A square is one setting, 40 in all.", expert="NIC and PERC, 24 + 16 attributes."), ms=20_000),
        beat("the-notes", "Someone takes notes", "Someone takes notes", ["index", "noted-card", "noted-raid"], dict(
            novice="On the left is the Lifecycle Controller, a small program on the mainboard. At every start it writes down how each part is set, and which version of firmware it runs. Firmware is the "
                   "program inside a part.",
            standard="The Lifecycle Controller notes the settings and the firmware version of every part at each start.", expert="LC inventory at each boot (CSIOR)."), whole=True),
        beat("a-new-card", "A new card from the box", "The network card dies, a new one goes in", ["card", "card-settings", "card-version", "spare-box"], dict(
            novice="The network card has died, and a new one is in its place. All its squares are orange, because it is set as it left the factory. It also came with a newer version, 3.4, where the old "
                   "card had 3.1. In a moment the server will be switched on. Nobody has touched an option.",
            standard="The new card has factory settings and firmware 3.4. The dead one ran 3.1. The server is about to start, with every option as Dell ships it.", expert="Spare: defaults, 3.4 against 3.1. Policies untouched."),
             whole=True, ms=26_000,
             question=question(L, dict(novice="The server starts. Which version will the new card run afterwards?", standard="No option was ever changed. Which firmware runs on the card after the restart?",
                                       expert="Default policy: firmware after boot?"),
                               [(dict(novice="3.4, because newer is better and it is on the card already", standard="3.4, the newer one it came with", expert="3.4, as shipped"), False),
                                (dict(novice="3.1, the one the dead card had", standard="3.1, the old one", expert="3.1, matched"), True),
                                (dict(novice="The newest one from Dell's website", standard="The newest from Dell's website", expert="Latest from the catalog"), False)],
                               dict(novice="As Dell ships it, the new card gets the version the old one had. The server ran with it yesterday, and that counts for more than being new.",
                                    standard="The default is to match the old part, because the server is known to work with that version.", expert="Default: match firmware of replaced part."))),
        beat(SIGNATURE_STEP_ID, "The new one turns old", "One restart, and the new card is the old one", ["index", "card", "card-settings", "card-version"], dict(
            novice="The server starts, and the program sees another card in the slot. Two streams run from the notes to the card. One carries the 24 settings, and every square turns green. The other carries "
                   "the old firmware, and the version goes back from 3.4 to 3.1. Nobody typed a word. The new card now behaves like the dead one in every way, its age included.",
            standard="One restart, and nobody at the keyboard. All 24 settings are back, which is what everyone hoped for. The firmware is back at 3.1 too. The version from the box, and any repair in it, is "
                     "gone, and only the server's log tells of it.",
            expert="24 attributes applied, 3.4 downgraded to 3.1. No prompt, only a Lifecycle Log entry."), whole=True, ms=38_000),
        beat("four-left-over", "What the machine won't do", "The RAID controller is replaced", ["raid", "raid-settings", "person", "disks"], dict(
            novice="Months later the RAID controller is replaced. Twelve settings come back, and four stay blue. They are about how the disks belong together. A wrong guess could cost the data, so the "
                   "program doesn't guess.",
            standard="Of the controller's 16 settings, 12 return and 4 wait: resetting it, making its volumes again, its key and its mode.", expert="PERC: 12 restored, 4 excluded by design."), whole=True),
        beat("before-it-breaks", "Before the next card breaks", "A person does the last four", ["person", "raid", "index"], dict(
            novice="A person does the last four, and everything is as before. Two things are worth doing while a server is well. Write those four down. And decide whether a newer version should be kept. Try "
                   "both options under the map on the first page.",
            standard="The last four are done by hand. Note them while the server is well, and choose \"only upwards\" if you want to keep newer firmware. Try the options under the map on the first page.",
            expert="Document VDs, key and mode. Set upgrade-only where a downgrade would hurt."), whole=True, ms=26_000),
    ],
)
