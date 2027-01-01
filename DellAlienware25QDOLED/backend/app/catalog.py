"""What there is to choose around this monitor. It is announced and not yet sold."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("shape", "Shape of the picture", "The choice this twin is about.", "What is cut off at the sides doesn't come back by stretching", ["shape", "world", "panel"],
             option("wide", "Wide, 16:9", "106 degrees, normal targets.", "Everything the game will show."),
             option("square-bars", "Almost square, black bars", "90 degrees, normal targets.", "Fewer dots to draw and less to look at. 15% of the professionals play this way."),
             option("square-stretched", "Almost square, stretched", "90 degrees, targets a third wider.", "71% of the professionals play a stretched picture."),
             option("three-two", "3:2, stretched", "97 degrees, targets 19% wider.", "The button's other shape, half way between the two.")),
    category("who", "Who does the stretching", "It can happen in two places.", "Dell hasn't published what the button does that a graphics card can't", ["button", "card"],
             option("by-button", "The monitor's button", "One press, also in the middle of a game.", "Only on this monitor."),
             option("by-card", "The graphics card", "A setting in its software.", "Works on nearly any monitor and costs nothing, but takes longer to change.")),
    category("rate", "Pictures a second", "How often the picture is renewed.", "560 at most, if the computer can draw that many", ["panel", "card"],
             option("rate-560", "All 560", "A new picture every 1.8 thousandths of a second.", "Needs a very strong computer, even at 1280 × 960."),
             option("rate-lower", "Fewer, as many as the computer draws", "What most will see.", "The stretching works the same way.")),
    category("cable", "Cable", "How the picture gets in.", "One DisplayPort 2.1 and two HDMI 2.1", ["card", "panel"],
             option("displayport", "DisplayPort 2.1", "For the computer.", "The faster of the two ways in."),
             option("hdmi", "HDMI 2.1", "For a console or a second computer.", "The highest rate over HDMI was not read for this twin.")),
    category("colour", "Colours", "An unusual choice on a panel like this.", "Paler is a habit, not an improvement", ["panel"],
             option("full-colour", "Full colours", "What the panel can do.", "The reason to pay for a QD-OLED."),
             option("pale-colour", "The pale mode", "Looks like the older screens of the tournaments.", "For players who trained on one.")),
    category("stand", "Stand", "Made for a keyboard and a mouse with much room.", "155 mm up and down, up to 45 degrees of tilt", ["panel"],
             option("low", "Low and tilted back", "Close to the desk, as many professionals sit.", "Marks on the stand help to find the same height again."),
             option("eye-height", "At eye height", "Kinder to the neck.", "The usual advice for long days.")),
    category("wear", "Wear of the panel", "Each dot of such a panel gives its own light and ages with use.", "Dell covers burn-in for 3 years", ["panel"],
             option("one-game", "The same game all day", "Score and map stay in the same place.", "This is what wears a panel unevenly."),
             option("mixed", "Games, films and work", "The picture changes.", "Gentler.")),
]
