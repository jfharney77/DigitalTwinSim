"""Two buyers, one inside the spot and one outside it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("one-player", "One player who dislikes headphones", "Somebody plays most evenings, alone, at a desk, and is tired of wearing a headset.",
         ["The head is about a metre from the screen, inside Dell's best range, and it moves by a hand's width all evening. Without the sensor that would be enough to lose the effect. "
          "With it, the spot comes along.",
          "On this twin's arithmetic 91% of a sound meant for one ear lands there. Headphones would still do it better. This is for the evenings when nobody wants to wear them, and the "
          "lamp has to stay on so that the sensor can see."],
         [item("seat", "desk", 1, "About 1 m, in the middle of the range."), item("listeners", "one", 1, "Plays alone."), item("setting", "spatial-on", 1, "The reason to buy it."),
          item("sound", "surround", 1, "The game sends 7.1."), item("connection", "usb-c", 1, "One cable to the laptop.")],
         [("Share in the right ear for the sound", "91%"), ("Has to wear", "nothing")]),
    case("two-on-a-sofa", "A couple with a sofa", "Two people want one screen for films, three metres away.",
         ["Both facts are against them. At three metres they are twice as far away as the end of Dell's range, and there are two of them for one spot. On this arithmetic each hears 58 to 42, "
          "which is what any monitor gives.",
          "The picture and the plain stereo are good, so it is no bad screen for them. It is a poor reason to pay for this one. The money goes further on a television and a few loudspeakers "
          "in the room."],
         [item("seat", "sofa", 2, "Three metres away."), item("listeners", "two", 1, "One spot could not serve both."), item("setting", "spatial-off", 1, "Nothing to follow at that distance."),
          item("sound", "stereo", 1, "What they will hear."), item("instead", "surround-set", 1, "The better buy for a room.")],
         [("Share in the right ear for the sound", "58%"), ("Verdict", "buy something else for this")]),
]
