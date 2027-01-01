"""Two buyers on either side of the driver. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("sales-team", "A sales team that lives in a browser", "Thirty people, a handful of programs each, all day on the road.",
         ["They use a web browser, Office, video calls and the company's web pages. All of these have versions built for Arm. The second and third piles are close to empty.",
          "One check remains, and it takes a phone call: the program that connects them to the office network. If its maker has an Arm driver, the team can move.",
          "The reason to choose this laptop has to come from elsewhere, such as how people like it on the road. Being able to run their programs is only the entry ticket."],
         [item("processor-kind", "arm-laptop", 30, "Nothing they use needs translating."), item("software-check", "dell-list", 1, "Look up the few programs."),
          item("software-check", "ask-maker", 1, "The one driver that matters."), item("mobile-data", "with-mobile", 30, "They are on the road."),
          item("memory-size", "mem-32", 30, "The build on Dell's page."), item("devices", "arm-driver", 1, "The office printer.")],
         [("Built for Arm", "nearly all"), ("Waiting for a driver", "none, once the VPN is checked")]),
    case("engineering-group", "An engineering group with three old drivers", "A copy-protection key in a USB port, a measuring device and an old VPN.",
         ["Most of their programs would run translated, and they could live with some loss of speed. It does not matter, because three of them bring a driver and none of the three has an Arm version.",
          "Three stuck programs out of 40 are enough. One is from a firm that has closed, so for that one there is no date to wait for. This group should buy an Intel laptop, and ask again when the "
          "measuring device is replaced."],
         [item("processor-kind", "intel-laptop", 12, "Three drivers decide it."), item("software-check", "ask-maker", 3, "Ask for ARM64 drivers and dates."),
          item("devices", "intel-driver", 3, "They stay as they are."), item("software-check", "one-trial", 1, "One Arm laptop, to know next year's answer.")],
         [("Stuck on an Arm laptop", "3 programs"), ("Stuck on an Intel laptop", "none")]),
]
