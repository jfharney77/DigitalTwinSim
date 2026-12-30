"""One buyer whom limits help and one whom they only slow down. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("rented-cage", "A rented cage with a waiting list", "A software firm rents one rack with 12,000 W and needs six more servers this quarter.",
         ["The landlord has more power next year at the earliest. The rack holds thirteen servers, planned at 900 W each, and draws 6,500 W on most days.",
          "Held to 600 W, twenty servers would fit. The firm takes nineteen, which promises 11,400 W and leaves 600 W for the moments when a limit is late.",
          "Once a month ten servers want more than they get. The books then close later in the night, and for this firm that is cheaper than a second cage."],
         [item("scope", "whole-group", 1, "One rule for the rack."), item("overlap", "replace-rule", 1, "Old rules are removed, not covered over."),
          item("hours", "always-on", 1, "The fuse needs the limit day and night."), item("trouble", "heat-rule", 1, "The cooling belongs to the landlord."),
          item("licenses", "console-advanced", 1, "Power Manager comes with it."), item("licenses", "idrac-enterprise", 19, "One for each server."),
          item("margin", "promise-less", 1, "11,400 of 12,000 W.")],
         [("Servers", "19, up from 13"), ("Promised", "11,400 W"), ("Price", "slower work at month end")]),
    case("half-empty-hall", "A hall with half its racks empty", "A county office has twenty servers, forty free places and power to spare in all of them.",
         ["Nothing is short here. Spread over two racks, ten servers at 900 W promise 9,000 W of each 12,000 W fuse, and every one of them may run flat out.",
          "A limit would save no server and slow down the work on the days that matter. This office shouldn't buy the program for its limits. It may still want it to "
          "find servers that do nothing, and a trial with one license will show whether there are any."],
         [item("scope", "one-server", 1, "Only to try it out."), item("licenses", "console-advanced", 1, "For the trial."),
          item("margin", "promise-less", 2, "Two racks, a quarter of each fuse free.")],
         [("Servers per rack", "10 at full speed"), ("Promised", "9,000 of 12,000 W"), ("Limits needed", "none")]),
]
