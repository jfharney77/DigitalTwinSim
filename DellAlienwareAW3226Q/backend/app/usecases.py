"""Two buyers who land on either side of 165. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("story-games", "A strong card and heavy games", "Someone plays long, rich games in the evening and writes on the same screen by day.",
         ["Their card makes about 40 pictures a second in the games they like, perhaps 110 with its tricks on. Both figures are under 165. A 240 Hz screen would show exactly the "
          "same pictures.",
          "So the $350 stays in the pocket. What this person will notice every day is something else: the dots are laid out so that small letters stay clean, "
          "and that is what the reviewer praised most.",
          "One small difference remains. The faster screen draws each picture about 2 thousandths of a second sooner. In a slow game nobody will plan an evening around it."],
         [item("screen", "aw3226q", 1, "165 is never reached."), item("card", "strong", 1, "Already in the machine."), item("game", "heavy", 1, "About 40 a second."),
          item("tricks", "help-on", 1, "Smoother, still under 165."), item("socket", "hdmi", 1, "Listed for the full 165 Hz."), item("burn-in", "habit", 1, "It is a work screen too.")],
         [("Pictures missed", "none"), ("Kept", "$350")]),
    case("one-quick-game", "The same card and one quick game", "Someone plays a single light shooting game, every evening, against others.",
         ["Here the card makes 240 pictures a second. This screen shows 165 of them and leaves out 75, nearly a third. A reviewer who had both kinds on the desk in one week could see "
          "the difference.",
          "This person should not buy the AW3226Q. The AW3225QF costs $350 more and shows everything the card makes. If the size matters less than the speed, "
          "the same reviewer names a smaller Alienware with fewer dots that also reaches 240 and costs about $350 in all."],
         [item("screen", "aw3225qf", 1, "Shows all 240."), item("card", "strong", 1, "Makes 240 in this game."), item("game", "light", 1, "Every evening."),
          item("tricks", "help-off", 1, "Made-up pictures don't help against others."), item("socket", "displayport", 1, "Listed for 240 Hz on that screen."),
          item("burn-in", "cover", 1, "The same score display stands still for hours.")],
         [("Missed on the AW3226Q", "75 of 240"), ("Extra cost", "$350")]),
]
