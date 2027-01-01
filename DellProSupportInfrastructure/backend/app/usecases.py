"""Two buyers: one who can buy four hours and mostly needs a gateway, one who can't buy them at all. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospital", "A hospital in a big city", "Servers for the wards, a small night shift, and a Dell location twenty minutes away.",
         ["The hospital already pays for four hours. After a bad night it asks what the dearest contract would have changed. Look at the first bar: an hour to notice and two and a half on the telephone. The van came in time.",
          "Switching on the gateway, which the present contract includes, saves two and a half hours in the example. ProSupport Plus saves another half hour, and only when Dell agrees that the failure is serious enough. The hospital does the first at once and then looks at the price of the second.",
          "It also puts two drives and a power supply in a cupboard, because of the fifth night."],
         [item("contract", "four-hour", 1, "Kept as it is."), item("noticing-way", "gateway-on", 1, "The night shift can't watch servers."), item("call-ready", "logs-sent", 1, "Comes with the gateway."),
          item("distance", "near", 1, "20 minutes away."), item("spares", "own-spares", 1, "Two drives and a supply."), item("second", "two-servers", 1, "For the ward system.")],
         [("Dark, before", "8.5 hours"), ("Dark, with the gateway", "6 hours")]),
    case("factory", "A factory 200 km from the nearest Dell location", "One server runs the production line, and the line runs at night.",
         ["The factory wants four hours and can't have them. At 200 km it is outside the limit, whatever it is ready to pay. With next business day a failure on a Friday evening can last until Monday.",
          "So the contract isn't the answer here. A second server that takes over costs more once and works in minutes. With it the cheaper contract is enough, because then nobody is waiting for the van.",
          "If a second server is out of reach, spare parts on site and a phone number on the wall do more than a dearer contract would."],
         [item("contract", "next-day", 1, "The only one sold here."), item("noticing-way", "gateway-on", 1, "Nobody watches at night."), item("call-ready", "logs-sent", 1, "Comes with the gateway."),
          item("distance", "far", 1, "200 km, and the limit is 160."), item("spares", "own-spares", 1, "For the parts they may change."), item("second", "two-servers", 1, "This is what saves the night.")],
         [("Four hours", "not for sale here"), ("What helps", "a second server")]),
]
