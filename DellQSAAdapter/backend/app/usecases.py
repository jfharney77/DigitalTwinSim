"""One buyer for whom a sleeve is right, and one who should buy something else. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("line-to-the-annex", "One line to the building across the road", "A school's new switch has 32 large ports and must reach an annex 3 kilometers away.",
         ["The annex needs one line of 10 or 25 gigabits over a glass fiber that is already in the ground. No split cable is that long. A small long-distance module in a sleeve does it.",
          "The sleeve blocks three lanes of one port. The school uses 20 of its 32 ports, so it loses nothing it would miss. The sleeve costs $265, and the module comes on top.",
          "One thing has to be settled first. Dell sells the sleeve \"for select optics only\", and the page doesn't say which. The school should have Dell confirm the exact module in writing."],
         [item("way", "qsa", 1, "One far device."), item("module", "long-optic", 1, "The fiber is 3 kilometers long."), item("speed", "speed-10", 1, "Enough for the annex."),
          item("port-setting", "alone", 1, "No neighbor is lost."), item("role", "many-ports", 1, "Twelve ports are free.")],
         [("Ports used", "1"), ("Lanes blocked", "3"), ("Sleeves", "$265")]),
    case("four-old-servers", "Four old servers in one rack", "A clinic has a small switch with four ports left and four servers with small plugs.",
         ["Four sleeves would fit and cost $1,060. They would also fill the switch. The next device, whatever it is, would need a new switch.",
          "The servers stand in the same rack as the switch and all run at 25 gigabits. One split cable for $459 connects the four of them to one port, and three ports stay free. This buyer "
          "should not buy sleeves.",
          "The cable has a price of its own. Four servers then hang on one plug, and when that is pulled, all four are cut off together."],
         [item("way", "split-cable", 1, "Four devices on one port."), item("speed", "speed-25", 4, "All ends must run at one speed."),
          item("port-setting", "alone", 1, "Check this for the switch in question."), item("role", "few-ports", 1, "Only four ports are left.")],
         [("Ports used", "1 instead of 4"), ("Lanes blocked", "none"), ("Saved", "$601")]),
]
