"""One hall that needs the suitcase, and one that has a cable. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("control-room", "The control room of a power station", "Forty servers that must never be on the internet, and a door with a waiting list.",
         ["Twice a year the station gets a date for the door. Between packing and that date a week may pass, so on most visits three or so of the packages are already old. For firmware "
          "that isn't urgent this does no harm: the next visit brings the rest.",
          "The list is the larger risk. Whoever puts a new server into the hall must bring its name out on the same day. A forgotten kind costs eight packages, and "
          "nobody notices until something fails.",
          "The team packs again on the morning of the visit and keeps the earlier version of the collection in case an update has to be taken back."],
         [item("scope", "by-list", 1, "68 packages and not 4,000."), item("inventory", "ome-list", 1, "It runs inside, and its list is carried out."), item("output", "folder", 1, "For the tool inside the hall."),
          item("refresh", "refresh-before", 1, "No Monday lies in between."), item("proof", "check-signature", 1, "The hall is closed for a reason."),
          item("apart", "psu-firmware", 1, "Once a year, when the plant stands still.")],
         [("Packages carried", "68"), ("Missing if packed that morning", "none"), ("Missing after one Monday", "3")]),
    case("on-line", "Forty servers with a line to the outside", "A firm has the same forty servers in an ordinary computer room.",
         ["These servers can reach the internet through Dell's management program, OpenManage Enterprise. It compares them with Dell's catalog and fetches what is missing. "
          "Nobody has to pack anything, and no Monday lies in between.",
          "A suitcase would only add work here, and a second copy that grows old. The program is free, but the time it takes isn't.",
          "There is one use for it all the same: a fixed collection that was tested on two servers and is then given to the other thirty-eight, so that all of them get the same thing."],
         [item("scope", "by-list", 1, "Only if they want one tested set for all."), item("inventory", "ome-list", 1, "They run it anyway."), item("output", "folder", 1, "Read by the same tool."),
          item("refresh", "refresh-weekly", 1, "On Tuesdays.")],
         [("Carried through a door", "nothing"), ("What to buy", "nothing: use OpenManage Enterprise")]),
]
