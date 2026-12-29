"""Two firms with meeting rooms. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("forty-rooms", "Forty rooms, all the same", "A company fits out forty meeting rooms and wants each to look and behave like the next.",
         ["In the usual room seven leads are in the open. Over forty rooms that is 280 leads, and 80 of the leads are mains leads. With the computers in the holders, 120 leads are behind the screens and 40 mains leads are left.",
          "The three hidden leads are joined once, on a bench, before the screen is hung. After that nobody in the room can unplug them by accident.",
          "Two things have to be settled first. Every wall mount needs room for the holder to slide out, and the one mains socket in each room should be covered or marked, because it now stops the computer as well."],
         [item("computer", "micro", 40, "The holder is made for it."), item("inputs", "usb-c-lead", 40, "One lead for every guest."), item("remote", "networked", 40, "Forty screens are looked after from one desk."),
          item("mounting", "wall-mount", 40, "With room to slide the holder out."), item("lock", "locked", 40, "Rooms are open all day."), item("mains-safety", "covered-socket", 40, "One lead carries the room.")],
         [("Leads out of sight", "120 of 280"), ("Mains leads at the wall", "40 instead of 80"), ("Leads that one pull can stop", "all of a room's")]),
    case("big-computer", "A room with a tower in it", "A design office runs its meeting room from a full-size workstation tower.",
         ["The tower does not fit in the holder. It stays beside the table with its own mains lead, and the count stays where it was: seven leads in the open and two of them mains leads.",
          "This buyer pays for a holder and an outlet and gets nothing from either. A 55-inch screen without them does the same work. The P5525QC is worth its price here only if a visitor's USB-C lead with 90 W is wanted, or if the tower will be replaced by a small desktop soon.",
          "There is one thing the tower does better. When somebody pulls the screen's lead, the tower runs on, and the drawing on it is not lost."],
         [item("computer", "tower", 1, "Too large for the holder."), item("inputs", "hdmi-lead", 1, "The tower's picture."), item("remote", "unmanaged", 1, "One room, down the hall."),
          item("mounting", "cart", 1, "Rolls to the workshop."), item("lock", "unlocked", 1, "Nothing in the holder.")],
         [("Leads out of sight", "none"), ("Mains leads at the wall", "2"), ("What the holder adds", "nothing")]),
]
