"""Two buyers who land on either side of the trade. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("dentist", "A dentist with a cabinet in the hallway", "A practice keeps X-rays and its appointment book on one server in a wall cabinet of 600 mm.",
         ["Their old server left 37 mm for the cables, and the cabinet door has been tied shut with string. The R260 with small drives takes 461 mm. The cables get their 75, 64 are left, and the door "
          "closes and locks.",
          "They choose small drives, so that a failed one is changed between two patients. X-rays for one practice fit in a few terabytes, so the higher price per terabyte costs little here.",
          "Dell's own rails are 622 mm deep and do not go into this cabinet. The server stands on a shelf, and that goes on the shopping list."],
         [item("bays", "small-six", 1, "A failed drive is changed while the practice is open."), item("supply", "sliding-700", 1, "There is a 240 V outlet at the cabinet, which it needs."),
          item("mounting", "shelf", 1, "The cabinet is too shallow for rails."), item("cover", "no-cover", 1, "The cabinet has a lock."),
          item("cards", "boot-card", 1, "Keeps the bays for X-rays."), item("compute", "small-chip", 1, "One program and some files.")],
         [("Left behind the cables", "64 mm"), ("Door", "closes"), ("To change a drive", "no stop")]),
    case("camera-shop", "A camera shop with a lot of pictures", "A shop wants cheap space for customers' photographs, and it wants large disks.",
         ["The R260 with two large disks would fit with 98 mm to spare. If the two mirror each other, a failed disk loses nothing. It does close the photo counter while the server is on the "
          "workbench with its lid off.",
          "This shop has a full-size rack in its store room, 900 mm deep. The short case gains it nothing there. It should look at a longer server with large disks that slide out, and "
          "leave the R260 to people with a shallow cabinet.",
          "If it buys the R260 anyway, it should have a spare disk in the drawer and plan the change for an evening."],
         [item("bays", "large-two", 1, "The cheapest space, with the hardest repair."), item("supply", "fixed-450", 1, "Any outlet will do."),
          item("mounting", "dell-rails", 1, "The rack is deep enough."), item("cover", "with-cover", 1, "Customers walk past the store room."),
          item("cards", "network-card", 1, "Large pictures over the network."), item("compute", "small-chip", 1, "It only stores files.")],
         [("Better choice", "a longer server with sliding disks"), ("To change a disk here", "server off")]),
]
