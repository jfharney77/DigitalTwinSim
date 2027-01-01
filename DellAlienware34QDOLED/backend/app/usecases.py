"""Two buyers, one of whom gains nothing from the row of lamps. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("writes-code", "Code by day, games by night", "A programmer has one desk, one monitor and room for no second.",
         ["All day this screen shows small letters. A page of code has a few thousand of them, and on the older panel a letter like E has a coloured line on 52 of its 80 edges even with the "
          "sharpening on. On this one it has none. This buyer is the reason for the change.",
          "The letters get no finer. At 110 pixels to the inch they are as coarse as on an ordinary 27-inch office monitor. Somebody who wants letters like print should look at a 4K monitor, "
          "and take one with its lamps in a row if there is one.",
          "A white page that stands still for hours is also hard on a panel that lights itself. The warranty covers burn-in for three years. Hiding the taskbar costs nothing."],
         [item("lamps", "rgb-row", 1, "Text all day."), item("sharpness", "ppi-110", 1, "Wide enough for two windows side by side."),
          item("sharpening-setting", "cleartype-on", 1, "Now it fits the lamps."), item("use", "text-work", 1, "Eight hours of it."), item("light", "brighter-panel", 1, "The desk is by a window."),
          item("wear", "hide-bars", 1, "Still pictures all day.")],
         [("Coloured edges on one E", "none, in place of 52"), ("Pixels to the inch", "110, as before"), ("Price", "$799.99")]),
    case("only-plays", "Only plays, and has last year's model", "A player with the monitor before this one wonders whether to change.",
         ["The order of the lamps does nothing for a game. The edges in a game are soft and moving, and nobody reads them. In this twin's count the step with the film is the same as the one "
          "before it.",
          "What the new panel offers this buyer is light: 27% more in an ordinary picture by one test, and higher peaks. In a dim room that is hardly worth $799.99. The money is better kept, "
          "or spent on a faster graphics card."],
         [item("lamps", "green-on-top", 1, "What is on the desk already."), item("sharpness", "ppi-110", 1, "The same on both."),
          item("sharpening-setting", "cleartype-on", 1, "Does no harm."), item("use", "films-games", 1, "Every evening."), item("light", "older-panel", 1, "Fine with the curtains drawn."),
          item("wear", "burn-in-cover", 1, "Check how long the present warranty still runs.")],
         [("Gain from the row of lamps", "none"), ("Better use of $799.99", "keep it")]),
]
