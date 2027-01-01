"""Two players who press the button and who don't. Illustrative, not advice from Dell."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("holder", "The one who holds a corner", "A player whose job is to watch one passage and wait.",
         ["This player looks at one place, with the edges covered by team mates. Targets appear in the middle and mostly stand or come closer. There the extra third is real: a head 20 dots wide becomes 27, and it is found sooner.",
          "It is a gain for the eye. The hand has to turn just as far and stop just as exactly as before, because the target covers the same angle.",
          "The sixteen lost degrees are where the team mates are. The player should say so out loud, since nobody else sees that they are missing."],
         [item("shape", "square-stretched", 1, "Wider targets where they appear."), item("who", "by-button", 1, "Back to wide between two rounds."), item("rate", "rate-560", 1, "At 59% of the dots the computer gets closer to it."),
          item("cable", "displayport", 1, "The computer's way in."), item("colour", "pale-colour", 1, "Trained on an older screen."), item("stand", "low", 1, "As at the tournaments."), item("wear", "one-game", 1, "Use the 3 years of cover.")],
         [("On the screen", "90 of 106 degrees"), ("Target", "a third wider"), ("Hand", "just as exact as before")]),
    case("opener", "The one who goes in first", "A player who enters rooms ahead of the others.",
         ["Every door has two sides, and an opponent may stand at 47 degrees on either. In the wide picture there is something to see there. In the square one there is not. This player should leave the button alone.",
          "Most targets here run across, and for those the extra width is cancelled by the extra speed.",
          "And anybody who only wants to try it should not buy a monitor for it. The graphics card they have can most likely stretch the picture today."],
         [item("shape", "wide", 1, "Both sides of the door."), item("who", "by-card", 1, "Enough to try it out."), item("rate", "rate-lower", 1, "More dots to draw, so fewer pictures."), item("cable", "displayport", 1, "The computer's way in."),
          item("colour", "full-colour", 1, "Nothing to imitate."), item("stand", "eye-height", 1, "For long evenings."), item("wear", "mixed", 1, "Films as well.")],
         [("On the screen", "106 of 106 degrees"), ("Target", "normal width"), ("The button", "not used")]),
]
