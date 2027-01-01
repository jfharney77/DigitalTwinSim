"""Two people who take calls all day: one alone, and one among others. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("home-office", "Alone in a room at home", "A tax adviser works at home, has six calls a day and hates headsets.",
         ["There is a door, and behind it a dishwasher and a dog. The program keeps the noise out of the calls as far as it isn't a voice, and nobody in the room can overhear anything, because nobody is there.",
          "This is the buyer the bar is made for. The one sum that matters is the distance to the microphone. Dell gives about 2.3 meters, so the adviser can lean back and look for a file on the shelf.",
          "The volume can stay where it is comfortable. Only when somebody else is at home does the adviser have to shut the door, for the sake of the clients."],
         [item("device", "sb725", 1, "Nothing to wear for six calls a day."), item("room", "own-room", 1, "It has a door."), item("loudness", "conversation", 1, "Loud enough in a quiet room."),
          item("monitor", "listed-monitor", 1, "Checked on Dell's list first."), item("talk", "private-talk", 1, "Fine behind the door."), item("sorting", "noise-only", 1, "The dishwasher.")],
         [("Colleagues who hear", "none"), ("What the caller hears", "one voice"), ("Verdict", "buy it")]),
    case("pay-office", "Salaries in an open office", "Somebody in the pay office of a firm talks to employees about their salaries, at a desk among twelve others.",
         ["At the loudness of a conversation, four of the twelve can follow both the question and the answer. Turned up for a soft caller, eight hear the employee ask about a wage that is nobody's business. The caller "
          "is told by the silence in the line that all is well.",
          "This buyer should not take the bar. A headset keeps the caller out of the room, and four colleagues still hear the answers. For talk about money even that is too much, so these calls belong in a room with a door. "
          "There the bar would be welcome."],
         [item("device", "quiet-headset", 1, "The employee's voice stays in the ears."), item("room", "own-room", 1, "For every call about money."), item("loudness", "turned-down", 1, "If the bar is used at all."),
          item("monitor", "listed-monitor", 1, "In the small room, for whoever sits there."), item("talk", "private-talk", 1, "This decides it."), item("sorting", "other-voices", 1, "Colleagues talk all day.")],
         [("Follow both sides with the bar", "4 of 12"), ("With a headset", "0 of 12"), ("Verdict", "headset, or a room")]),
]
