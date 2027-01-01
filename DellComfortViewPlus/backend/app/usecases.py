"""Two buyers who read the same stamp. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("print-shop", "A print shop with a purchasing rule", "Its rule asks for monitors with a low blue light certificate, and its people judge colours all day.",
         ["The yellow setting would meet the wish and ruin the work, so it would be turned off within a week. A panel under 35% keeps the page white, and there is nothing to turn off.",
          "The ratio is met by the panel and at the default settings. The shop calibrates its monitors, and that changes the settings. If the rule has to be proved, it should ask Dell whether the certificate still holds then."],
         [item("panel-kind", "category-2", 12, "Under 35% with a white page."), item("stars", "four-stars", 12, "What the P2225H carries."), item("setting", "preset-off", 12, "It isn't in the menu of these monitors anyway."),
          item("light-level", "by-hand", 12, "Set together with the calibration."), item("colour-work", "colour", 12, "Colours are judged here.")],
         [("Ratio", "under 35%"), ("The page", "white")]),
    case("less-light", "Somebody who simply wants less of this light", "A translator has read about the stamp and wants to buy a new monitor because of it.",
         ["The old monitor is an ordinary one that runs at full brightness, with 50 parts in the band. A new one with ComfortView Plus would bring that to 35. Turning the old one down to 60% brings it to 30, today and for nothing.",
          "If less light in the band is the only wish, this buyer doesn't need a new monitor. If one is due anyway, the panel under 35% costs nothing in colours. Whether the wish is worth having is a question that this page can't answer."],
         [item("light-level", "by-hand", 1, "60% brightness: 30 parts in the band."), item("panel-kind", "category-3", 1, "The monitor that is there already."), item("colour-work", "office", 1, "Text all day.")],
         [("New monitor at full brightness", "35 parts"), ("Old monitor at 60%", "30 parts")]),
]
