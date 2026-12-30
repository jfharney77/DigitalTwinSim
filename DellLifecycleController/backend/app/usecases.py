"""One shop that is right to leave the options alone, and one that should change them today. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("tested-fleet", "A hospital that tests every version", "Forty servers run one firmware version that was tested with the hospital's programs for a month.",
         ["For this buyer the option as shipped is the right one. A new card with a newer version would be the only one of its kind among forty servers, and nobody has tested it. The Lifecycle Controller puts "
          "the tested version back, and the technician can leave after one restart.",
          "The hospital saves the 24 settings as well, and with them the search for the person who knew them.",
          "It still has a sheet of paper for every RAID controller. Of the 16 settings there, 12 come back by themselves and 4 don't."],
         [item("firmware", "fw-match", 1, "The tested version."), item("settings", "set-always", 1, "Nobody has to type."), item("stock", "stock-on", 1, "Fresh notes."), item("part", "part-network", 1, "The usual repair."),
          item("license", "lic-nine", 1, "Checked for all forty."), item("paper", "paper-yes", 1, "One sheet for each controller.")],
         [("Settings typed after a card swap", "0 of 24"), ("Firmware after a swap", "the tested one"), ("Verdict", "leave it as shipped")]),
    case("repair-shop", "A web shop that swapped the card because of its firmware", "Its network card had a fault that newer firmware repairs, and Dell sent a new card.",
         ["The new card comes with the repaired version, 3.4. The shop puts it in and restarts, and the Lifecycle Controller puts 3.1 back on, fault and all. A week later the same trouble returns, and "
          "nobody understands why.",
          "This shop should set the firmware option to \"only upwards\" today, before anything else breaks. Then a newer card keeps its version and still gets its 24 settings. The price is that the "
          "server runs a version it has never run, so somebody has to watch it for a day.",
          "It should not pick \"only if the firmware matches\" for the settings. With a newer version on the card that would leave all 24 at factory values."],
         [item("firmware", "fw-up", 1, "Keep what is newer."), item("settings", "set-always", 1, "Whatever the version."), item("stock", "stock-on", 1, "Or nothing happens."), item("part", "part-network", 1, "The card in question."),
          item("license", "lic-ten", 1, "In every license."), item("paper", "paper-yes", 1, "For the controller.")],
         [("Firmware after a swap", "3.4 and not 3.1"), ("Settings typed", "0 of 24"), ("Verdict", "change one option today")]),
]
