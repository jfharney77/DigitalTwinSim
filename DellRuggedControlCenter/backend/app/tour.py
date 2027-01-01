"""The Rugged Control Center tour: two nights that look the same, and one box that was not ticked."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .facts import FUNCTIONS
from .leveling import L

SIGNATURE_STEP_ID = "the-list-not-the-key"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through two nights with one laptop, to find out what its dark button really does.",
            standard="Seven stops through Stealth Mode: one button, one list and two nights that look the same.", expert="DRCC Stealth Mode: preset, trigger, persistence."),
    beats=[
        beat("nine-things", "Nine things that give a laptop away", "Nine things that give a laptop away", [*FUNCTIONS, "eye", "ear", "receiver"], dict(
            novice="This is a laptop for rough places. In the middle row are nine things on it that can give it away. Below them is who would notice: an eye for the light, an "
                   "ear for the sound, and a radio receiver for the rest.",
            standard="Nine functions in the middle row: two that can be seen, two that can be heard and five radios. Below them are the three who might notice.",
            expert="Nine functions in three groups, with their three detectors."), ms=24_000),
        beat("button-and-list", "A button, and a list behind it", "One button, and a list behind it", ["button", "list"], dict(
            novice="Dell's program puts one button in charge of all nine. Behind the button is a list with nine boxes. Someone fills it in beforehand, in daylight.",
            standard="A programmable button starts the mode. Behind it is a list of nine boxes that is filled in at a desk.",
            expert="Programmable button, nine-entry selection."), whole=True, ms=20_000),
        beat("a-normal-afternoon", "A normal afternoon", "At the desk, everything on", ["laptop", "eye", "ear", "receiver"], dict(
            novice="Before the first night everything is on, and that is fine at a desk. Tonight the laptop will be used where nobody may notice it. The button will be "
                   "pressed, and the laptop will go completely dark.",
            standard="Everything is on and wanted. Tonight the button will be pressed in the field, and the laptop will go completely dark.",
            expert="Baseline before the first activation."), whole=True, ms=26_000,
             question=question(L, dict(novice="The button was pressed and the laptop is completely dark. Can its owner be sure that all its radios are off?",
                                       standard="The laptop is completely dark after the button. Are all its radios off for certain?", expert="Dark laptop: are all radios down?"),
                               [(dict(novice="Yes, a dark laptop is switched off", standard="Yes, dark means off", expert="Yes"), False),
                                (dict(novice="No, only those that somebody ticked in the list", standard="No, only those that were ticked", expert="Only the selected ones"), True),
                                (dict(novice="Only if the laptop is not plugged in", standard="Only on battery", expert="On battery only"), False)],
                               dict(novice="The button follows the list. A radio that nobody ticked goes on, and radios make no light.",
                                    standard="The button turns off what is ticked. A radio that isn't ticked goes on, with nothing to show it.",
                                    expert="The preset decides; a missed radio gives no visible sign."))),
        beat(SIGNATURE_STEP_ID, "The list decides, and not the button", "Night, and the button is pressed", ["list", "mobile", "bluetooth", "eye", "ear", "receiver"], dict(
            novice="The eye finds nothing and the ear finds nothing. Now look at the two dark boxes in the list. The grey wires under them carry nothing, so the mobile network "
                   "and Bluetooth never heard about the button. They go on sending, and the receiver finds them. The owner sees a dark laptop and thinks that everything is off.",
            standard="Seven boxes were ticked and seven functions are silent. The wires from the two empty boxes carry nothing, so the mobile network and Bluetooth go on. "
                     "Eye and ear are satisfied, the receiver is not, and the laptop gives its owner no hint.",
            expert="Seven of nine. WWAN and Bluetooth still up, with no local indication."), whole=True, ms=38_000),
        beat("the-restart", "A restart brings it all back", "A restart, and it all comes back", ["restart-switch", "laptop"], dict(
            novice="The second trap is the small switch on the left. It was off, so when the laptop restarted for an update, every light and radio came back on.",
            standard="The switch on the left decides whether the mode survives a restart. It was off, so an update brought back all nine functions.",
            expert="Persist off: a reboot ends stealth."), whole=True, ms=22_000),
        beat("same-dark-second-night", "The same dark, and this time it is true", "The list finished, and pressed again", ["list", "receiver", "eye"], dict(
            novice="On the second night all nine boxes are ticked. To the eye it looks exactly like the first night. The difference was made at the desk, hours before.",
            standard="With nine boxes ticked the receiver finds nothing either. What the eye sees is the same on both nights.",
            expert="Nine of nine: clean on all three detectors."), whole=True, ms=22_000),
        beat("dead-or-dark", "What it costs when it works", "Someone finds a dead laptop", ["finder", "button"], dict(
            novice="A laptop that hides this well also hides from its next user. They think it is broken. Dell's advice is to press the button first. If nobody on your team "
                   "works in the dark, give that button another job.",
            standard="A laptop that gives no sign of life is taken for broken, often enough for Dell to write an article about it. Where nobody works in the dark, leave the "
                     "button without this job.",
            expert="Expect false no-power tickets. Leave it unbound where it isn't needed."), whole=True, ms=26_000),
    ],
)
