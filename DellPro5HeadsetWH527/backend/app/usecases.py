"""Two desks: one beside a fan and one among telephones. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("beside-the-shaft", "A desk beside a ventilation shaft", "An accountant works alone in a small room where the air system hums all day.",
         ["The hum lies in the three lowest bands and never changes. In a headset of this kind the electronics take 19 to 26 decibels off each, which leaves it about a "
          "quarter as loud or less. For this person the headset does everything they hoped for.",
          "It costs $99.99, never needs charging, and the accountant sits next to the computer anyway. There is nothing to gain from a dearer one."],
         [item("headset", "wh527", 1, "Always at the desk."), item("cancelling", "anc-on", 1, "The hum is just what it is good at."),
          item("cushion-fit", "cushion-good", 1, "Takes the hiss of the vent as well."), item("cover", "silence", 1, "Nothing left to cover."),
          item("your-voice", "arm-down", 1, "Two calls a day.")],
         [("Bands of the hum that get through", "0 of 3"), ("Price", "$99.99")]),
    case("among-telephones", "A desk among twelve telephones", "A programmer in an open office wants to stop hearing other people's calls.",
         ["A voice fills four bands and two of them get through, at 1 and 2 kHz. With cancelling on, the hum of the building goes away, and the nearest voice is easier to "
          "follow than before.",
          "This buyer should not expect silence from this headset, and a dearer one of the same kind has the same gap. Quiet music without words fills it for nothing. If "
          "that is no good either, a door that closes is worth more than any headset."],
         [item("headset", "wh527", 1, "Good for calls, and only half the answer here."), item("cancelling", "anc-on", 1, "Takes away the building."),
          item("cushion-fit", "cushion-good", 1, "Keyboards nearby are mostly high sounds."), item("cover", "music", 1, "Fills the gap."),
          item("room", "closed-door", 1, "For the mornings that need thought.")],
         [("Bands of a voice that get through", "2 of 4"), ("What covers them", "music, or a door")]),
]
