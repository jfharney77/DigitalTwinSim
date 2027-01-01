"""Two buyers on either side of the cupboard. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("computing-center", "3,000 servers of four kinds", "A computing center has its own technicians in the building day and night, and parts fail every week.",
         ["Four kinds of server share most of their supplies, drives and fans. A short list covers most of what breaks, and every part on it is used up within months. The shelf never has time to grow old.",
          "The technicians are there anyway. With the part in the building, each common fault costs an hour and not five. The center counts the compartments on the first of the month, because somebody "
          "will forget the scanner at three in the morning.",
          "The weak day comes when 800 servers are replaced at once. The new list has to be part of that order. Otherwise a quarter of the shelf is for machines that have left."],
         [item("place", "locked-cupboard", 4, "One in each hall, scanner on the door."), item("stock", "top-kinds", 1, "Four kinds of server, one short list."),
          item("scan", "monthly-count", 1, "Finds the scans that were forgotten."), item("review", "with-refresh", 1, "On the same order as new servers."),
          item("returns", "send-back", 1, "The usual way."), item("without", "both", 1, "The rare parts still come by van.")],
         [("Common repair", "about 1 hour"), ("What waits", "the shelf"), ("Main risk", "a big change of servers")]),
    case("small-office", "Eight servers, all different", "An engineering office has eight servers bought in eight different years, and one person who looks after them.",
         ["Eight kinds of server need eight kinds of supply, and as many drives and fans. A cupboard that covers them would hold more parts than the office will need in ten years, and most of them "
          "would outlive the servers they are for.",
          "This office should not take the service. Two faults a year at five hours each are ten hours. A repair contract with a response in hours costs nothing on a shelf and never needs a new list. "
          "One spare drive in a drawer is all the cupboard it wants."],
         [item("place", "shelf", 1, "One spare drive, in a drawer."), item("stock", "top-kinds", 1, "Only the drive."), item("scan", "scan-each", 1, "Nothing worth a list."),
          item("review", "yearly", 1, "When a server is replaced."), item("returns", "send-back", 1, "Or keep it, if the data must stay."),
          item("without", "four-hour", 1, "The better buy here.")],
         [("Faults a year", "2"), ("Hours by van", "10"), ("Verdict", "take the repair contract")]),
]
