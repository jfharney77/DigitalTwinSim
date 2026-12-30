"""Two buyers, one who cannot change the jobs and one who is about to. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("bank", "A bank whose jobs name tape in ten thousand places", "Nobody dares to touch the night programs, and the tape robot is worn out.",
         ["For this bank the pretending is the whole value. The programs keep asking for tape drives and find them. Nothing is rewritten.",
          "What does change is the arithmetic of space. The night report says that 120 TB of tapes were released, and the free space is the same in the morning. If somebody plans the disks from the "
          "report, they buy too little. The disks have to hold the tapes in use and also those thrown away, up to 85% of what is there.",
          "The bank sets a time to live of thirty days. That is long enough to notice a mistake, and it gives the room back on a day that can be planned for."],
         [item("erasing", "ttl", 1, "The room comes back on a known day."), item("engines", "six-engines", 6, "Every job wants a drive at two in the morning."), item("storage", "data-domain", 1, "The backups repeat."),
          item("tape-type", "t3590", 1, "What the jobs already ask for."), item("copies", "two-sites", 2, "Instead of the van."), item("locked", "worm", 1, "For account records."), item("model", "dlm8700", 1, "Six engines.")],
         [("Programs changed", "none"), ("Room back", "30 days after the list says so")]),
    case("last-jobs", "A firm with forty jobs left", "An insurer is moving off the mainframe and has forty jobs still to rewrite.",
         ["This firm should not buy a tape library, real or pretend. The DLm8700 is worth its money when there are too many programs to change. Forty can be changed.",
          "Each job that is rewritten can write to ordinary files, and then deleting a file frees its room at once. Until the last one is done, the firm can keep its old tapes going or rent "
          "tape space from someone who already has such a library. If it does buy, the smaller model with one engine will do, and only for as long as the move takes."],
         [item("erasing", "at-85", 1, "The default is enough for a short life."), item("engines", "one-engine", 1, "Forty jobs."), item("storage", "powerscale", 1, "Useful after the mainframe has gone."),
          item("tape-type", "t3490", 1, "Old jobs."), item("copies", "one-site", 1, "For the time of the move."), item("locked", "ordinary", 1, "Records are moved first."), item("model", "dlm2700", 1, "If at all.")],
         [("Better answer", "rewrite the forty jobs"), ("Tape drives needed after that", "none")]),
]
