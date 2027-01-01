"""Two buyers, one of whom would never touch the joystick. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("two-kinds-of-games", "Story games on Sunday, a ranked shooter on Monday", "A player with one desk was about to buy two monitors.",
         ["On Sunday every dot counts, and 180 pictures a second are plenty. On Monday the player wants to see an opponent as early as possible. The two wishes used to mean two screens. Here they are two seconds apart.",
          "The graphics card has the easier job on Monday: 746 million dots a second in place of 1,493. The processor decides whether the fast mode is worth it. In a game that needs 4 ms for a picture, Monday brings 250 "
          "pictures and not 360. That is still better than 180.",
          "The player should go into the menu once and switch the overclock setting on. Without it the monitor stops at 165 and 330."],
         [item("mode", "sharp-mode", 1, "Sunday."), item("mode", "fast-mode", 1, "Monday."), item("overclocking", "go-highest", 1, "For the full 180 and 360."),
          item("machine", "strong-processor", 1, "The limit in the fast mode."), item("cable", "displayport", 1, "From the PC."), item("sync", "adaptive", 1, "For games between 180 and 360.")],
         [("Monitors on the desk", "1, in place of 2"), ("Drawing in the fast mode", "half"), ("At 4 ms a picture", "250 a second")]),
    case("never-switches", "A designer who never plays", "A designer likes the sharp 27-inch picture and the price.",
         ["In 4K this is a good monitor for work, at 163 dots to the inch and with room for a second computer beside the first. The fast mode would stay unused, and it is part of what the $499.99 pay for.",
          "The designer should look for a 4K monitor whose price goes into the things a designer uses, such as exact colours, or one cable that brings the picture and charges the laptop. Here the USB-C socket is for accessories and gives 15 W. "
          "The second mode is for people who will hold the stick."],
         [item("mode", "sharp-mode", 1, "The only one that would be used."), item("overclocking", "stay-stock", 1, "Nobody designs at 180 Hz."), item("machine", "strong-graphics", 1, "For large files."),
          item("cable", "hdmi", 1, "From the laptop."), item("sync", "fixed", 1, "Makes no difference on still pictures."), item("second-source", "beside", 1, "The one feature that helps here.")],
         [("Use of the fast mode", "none"), ("Better", "a 4K monitor without the second mode")]),
]
