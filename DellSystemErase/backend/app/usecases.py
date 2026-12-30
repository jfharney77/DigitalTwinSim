"""One owner whom the quick way suits and one who isn't allowed to use it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("lease-return", "Forty servers go back to the leasing company", "An insurer returns forty servers on Friday. All their disks have a key.",
         ["Each server has ten disks of 10 TB, so there are 4,000 TB to be cleared. Written over, a server would take 13.9 hours even with all ten disks at work at once. "
          "By dropping the keys it takes a restart and a few seconds.",
          "The speed is the danger as well. One command goes to a list of forty addresses, and a wrong line in that list empties a server that is still in use before anybody can lift a phone. So the insurer has two people read "
          "the serial numbers, and restores one file from the backup before the first order."],
         [item("disks", "with-key", 400, "Dell's default when they were bought."), item("order", "by-command", 40, "One for each server."),
          item("scope", "settings-too", 40, "Passwords and addresses go as well."), item("keyserver", "inside-disk", 40, "Nothing to switch off."),
          item("proof", "save-log", 40, "Copied out before the truck comes."), item("before", "test-backup", 1, "One file, restored and opened."),
          item("before", "second-person", 40, "Two people for each serial number.")],
         [("Cleared", "4,000 TB"), ("Time on each server", "a restart and seconds"), ("Chance to stop", "none")]),
    case("rule-says-overwrite", "An office whose rules ask for more", "A public agency must have every disk overwritten or destroyed. Its rules are older than its servers.",
         ["The quick way would be safe. Dell says that it meets the purge level of the national guideline. The agency's own rule still says \"overwritten or destroyed\", and a dropped key is neither.",
          "So this office shouldn't use the quick way alone. It can write over its ten disks of 10 TB in 13.9 hours if all of them work at once, or in 5.8 days one after the other. Or it can keep the disks and have them destroyed.",
          "It would do well to have the rule changed. Until then the quick erase is a sensible first step, because the disks are then harmless while they wait."],
         [item("disks", "without-key", 10, "Treated as if they had none."), item("order", "by-menu", 1, "One server at a time."),
          item("scope", "disks-only", 1, "The server stays."), item("proof", "witness", 10, "The rule asks for a signature."), item("before", "second-person", 1, "The right server.")],
         [("Allowed by the rule", "overwrite or destroy"), ("Time", "13.9 hours to 5.8 days"), ("Better", "a newer rule")]),
]
