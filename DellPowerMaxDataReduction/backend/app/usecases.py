"""Two buyers, one with a steady day and one with data that can't be packed. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("bank-year-end", "A bank with a year's end", "A bank keeps 100 TB of accounts. Every day it is this month's payments that count, and once a year it is all of them.",
         ["For most of the year the array guesses right. This month's payments stay open, last year's are packed twice, and 100 TB take 50.",
          "At the year's end the old accounts are read from morning to evening, and they are the ones packed the tightest. The bank should try that day in advance, with a copy and a stopwatch, because Dell gives no figure for the delay. If it is too slow, the year's run "
          "belongs on a night, or the old accounts should be read once some weeks before.",
          "It also has to keep room free. While the old accounts are written anew, the drives are fuller, by 7.5 TB in this story."],
         [item("group-setting", "packing-on", 1, "For everything."), item("busy-part", "shifting-work", 1, "Once a year."), item("quiet-part", "much-quiet", 1, "Last year's accounts."), item("data-kind", "databases", 1, "Shrinks well."),
          item("equal-blocks", "all-different", 1, "Every account is different."), item("model", "pm-2500", 1, "Large enough.")],
         [("Room on an ordinary day", "50 TB"), ("Room at the year's end", "57.5 TB")]),
    case("encrypted-archive", "An archive that is encrypted before it arrives", "A hospital group encrypts all pictures on its servers and stores 100 TB of them.",
         ["Encrypted data looks like noise, and noise can't be packed. 100 TB take 100 TB, whether they are busy or forgotten. Whoever bought half the drives because of a brochure will run out of room at half the data.",
          "This buyer has two ways. The array can do the encryption itself, after the packing, if the rules of the house allow it. Or the drives have to be bought for the full 100 TB, and then a simpler and cheaper store for old pictures is worth a look."],
         [item("group-setting", "packing-off", 1, "Nothing would be gained."), item("busy-part", "steady-work", 1, "This week's pictures."), item("quiet-part", "much-quiet", 1, "It doesn't help here."), item("data-kind", "encrypted-data", 1, "The reason."),
          item("equal-blocks", "all-different", 1, "Every picture is different."), item("model", "pm-2500", 1, "If it has to be this array.")],
         [("Room for 100 TB", "100 TB"), ("Saved by packing", "nothing")]),
]
