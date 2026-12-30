"""Two travellers with the same screen. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("consultant", "A thin laptop and four cities a month", "A consultant carries a 14-inch laptop with a 65 W charger and wants a second screen in hotel rooms.",
         ["Plugged into the screen, the 65 W charger gives the laptop up to 45 W. For office work at 8 W that leaves 37 W for the battery, so it fills, only later than usual.",
          "If the laptop has two sockets, put the charger into the laptop and give the screen its own cable: 58 W, and nothing to buy. If it has one, a 90 W charger in the screen gives the laptop the 65 W it is used to.",
          "On the train there is nothing to share. At normal brightness the example laptop's 6.9 hours become 4.1, so the screen stays in the bag for short trips."],
         [item("charger-size", "charger-90", 1, "The laptop gets its usual 65 W through the screen."), item("where", "into-screen", 1, "One cable in a small hotel room."),
          item("host", "thin-laptop", 1, "Charges at 65 W."), item("cable", "own-cable", 1, "Between screen and laptop."), item("model", "p1425", 1, "400 nits, for a seat by the window."),
          item("mount", "own-stand", 1, "It travels.")],
         [("Laptop gets, 65 W charger in the screen", "45 W"), ("Laptop gets, 90 W charger in the screen", "65 W"), ("Hours on the train with the screen", "4.1 instead of 6.9")]),
    case("engineer", "A workstation that needs 90 W or more", "An engineer runs simulations on a heavy laptop and hopes for one cable to everything.",
         ["This buyer should not look for one cable here. The screen passes on 65 W at most, whatever the charger. A laptop that uses 90 W would lose 25 W from its battery with the charger plugged in.",
          "Dell's guide says so itself: a computer that needs 90 W or more has to have its own charger. Then the screen takes its 7 W from the laptop, and it works well.",
          "Someone who wants one cable for a workstation at a fixed desk is better off with a dock that brings a large power supply of its own."],
         [item("charger-size", "charger-90", 1, "The laptop's own charger, or a larger one."), item("where", "into-laptop", 1, "The only way to feed it properly."),
          item("host", "workstation", 1, "More than the screen can pass on."), item("cable", "own-cable", 1, "Picture out, 7 W out."), item("mount", "vesa", 1, "On an arm beside the main screen.")],
         [("Most the screen passes on", "65 W"), ("Short of a 90 W load", "25 W"), ("The way to connect it", "charger into the laptop")]),
]
