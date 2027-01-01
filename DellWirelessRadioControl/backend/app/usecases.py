"""Two laptops: one for which the rule is made, and one whose owner is better off without it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("law-firm", "A law firm above a café", "80 laptops on docks, and an open Wi-Fi one floor below.",
         ["The laptops once joined the café's Wi-Fi at lunch, and they remember it. Without the rule each of them stands in the firm's network by cable and in the café's by radio for six hours a day. For 80 laptops that makes 480 hours a day in "
          "which a path leads from one to the other.",
          "With the rule on, there are none. The firm sets it for all 80 at once, brings the BIOS up to date and then checks a few laptops after they have slept.",
          "One sentence goes to everybody: if you have no network and a cable is in, pull it out."],
         [item("setting", "rule-on", 80, "On every laptop."), item("radios", "both-radios", 80, "No way in by air at the desk."), item("dock-choice", "through-dock", 80, "One plug for everything."),
          item("bios", "new-bios", 80, "Before the rule is relied on."), item("who-decides", "by-company", 1, "For all at once."), item("no-network", "pull-it", 1, "One sentence to everybody.")],
         [("Hours a day in two networks, without the rule", "480"), ("With it", "none"), ("What the users have to do", "nothing")]),
    case("technician", "A technician who visits other people's rooms", "One laptop, and cables that often lead to machines and not to a network.",
         ["The technician plugs a cable into a machine in order to set it up, and reads the manual over Wi-Fi at the same time. That is being in two networks on purpose. With the rule on, the manual disappears as soon as the cable is in.",
          "On this laptop the setting should be off. The technician turns the Wi-Fi off by hand when it isn't needed.",
          "The price is that nobody stands watch in the background. If the same laptop hangs on the company's cable in the evening, its owner has to remember the radio."],
         [item("setting", "rule-off", 1, "Two networks are wanted here."), item("radios", "wifi-only", 1, "Turned off by hand when not needed."), item("dock-choice", "direct", 1, "Straight into the machine."),
          item("bios", "new-bios", 1, "For other reasons."), item("who-decides", "by-hand", 1, "An exception for one laptop."), item("no-network", "turn-rule-off", 1, "Done once.")],
         [("Cable and Wi-Fi together", "needed each day"), ("With the rule on", "no manual while the cable is in"), ("Who watches the radio", "the technician")]),
]
