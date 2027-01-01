"""The school laptop's tour: up to the keyboard that comes out through the top."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "out-through-the-top"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short look inside a school laptop, to see how hard it is to change the part that children break.",
            standard="Seven stops through the Dell Pro Education 11, counting screws on the way to its keyboard.", expert="PE11260: keyboard and board swaps by screw count."),
    beats=[
        beat("layer-by-layer", "A laptop, pulled apart", "A small laptop, layer by layer", ["display", "keyboard", "battery", "board", "base-cover"], dict(
            novice="This is a small laptop for schools, seen from the side and pulled apart. The lid is at the top and the bottom cover is at the foot. The keyboard is just under the lid.",
            standard="The Dell Pro Education 11 in layers, lid at the top, base cover at the bottom, with the battery and system board between them.", expert="PE11260 exploded, lid up."), ms=19_000),
        beat("every-screw", "Every screw on its part", "Forty-three screws", ["base-cover", "battery", "board", "touchpad", "turned"], dict(
            novice="The blue squares are screws, 43 in all, drawn on the part they hold. The nine in the bottom cover are special. They turn loose but stay in the cover.",
            standard="Dell's 43 screws, each on the part it holds. The nine in the base cover are captive: loosened, they stay in their holes.", expert="43 screws, 13 captive."), whole=True, ms=20_000),
        beat("cover-off", "Nine screws, and the cover is off", "The bottom cover comes off", ["base-cover", "board", "keyboard", "turned"], dict(
            novice="A laptop has come back with a third of its keys missing. We turn it over and loosen the nine screws. The cover comes off with its screws still in it. Now we can see the battery, "
                   "the main board, and the plug of the keyboard's cable.",
            standard="A laptop without a third of its keys. Nine captive screws are loosened and the base cover is off. The battery, the board and the keyboard's cable are in view.",
            expert="Cover off: 9 of 43. KB connector accessible."), whole=True, ms=25_000,
             question=question(L, dict(novice="The bottom is off. How many more screws come out before the keyboard does?", standard="The case is open. How many more screws come out before the keyboard does?",
                                       expert="Cover off. Further screws to the keyboard?"),
                               [(dict(novice="None at all", standard="None", expert="0"), True),
                                (dict(novice="5, because the battery is in the way", standard="5, for the battery", expert="5"), False),
                                (dict(novice="14, because the battery and the main board are both in the way", standard="14, for the battery and the board", expert="14"), False)],
                               dict(novice="The keyboard is held by clips and comes out the other way, upwards. The battery and the main board stay where they are.",
                                    standard="It is held by latches and goes out through the top, so nothing beneath it has to move.", expert="Latches, top-mount: 0."))),
        beat(SIGNATURE_STEP_ID, "Out through the top", "The keyboard lifts out through the top", ["keyboard", "latches", "desk-keyboard", "turned", "tray"], dict(
            novice="Unplug one cable. Turn the laptop round, open the lid flat, and ease the keyboard out of its clips. It comes out upwards, onto the desk. Now look at the bar at the top right. It said "
                   "nine before, and it says nine now. The tray for loose screws is empty, and nobody has touched the battery or the main board.",
            standard="One cable is unplugged, the lid is opened flat, and the keyboard is pried from its latches and lifted out of the top. The count at the top right is the same as before, nine of 43, and the "
                     "tray is empty. Battery and board are still screwed down.",
            expert="KB cable, 180°, latches, out. Count unchanged: 9 of 43, 0 loose."), whole=True, ms=35_000),
        beat("the-other-end", "The other end", "The main board is at the other end", ["battery", "board", "tray", "turned"], dict(
            novice="Another laptop needs a new main board. The battery comes out, then nine more screws. Twenty-three have been turned and ten lie in the tray. A keyboard underneath the board would cost all of "
                   "that.",
            standard="The system board is the hard one: cover, battery and nine more, 23 screws with ten of them loose. Where a keyboard sits below the board, one missing key costs as much.",
            expert="Board: 23 of 43, 10 loose. Same cost for a buried keyboard."), whole=True, ms=22_000),
        beat("the-price", "A whole keyboard for one key", "One key costs a whole keyboard", ["keyboard", "desk-keyboard", "filed-under"], dict(
            novice="The easy repair has a price. For one lost key you replace the whole keyboard. And Dell's manual lists it among the parts for a technician, so ask before you start. If your school has nobody to "
                   "do it, buy a laptop with repair at the school instead.",
            standard="One key is a whole keyboard. Dell's manual counts it as a technician's part, so a school should ask about the warranty. A school with nobody to do the work should pay for repair on site and "
                     "ignore the keyboard.",
            expert="Swap unit: whole keyboard, FRU. No in-house bench: buy on-site cover."), whole=True, ms=25_000),
    ],
)
