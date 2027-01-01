"""Two people with a new PC, one with files and one with programs. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("photo-family", "A family with ten years of photos", "Two hundred gigabytes of pictures and five programs, all with an account.",
         ["This is the move the tool was made for. The pictures go across in an afternoon while nobody watches, and the list at the end shows what to try again.",
          "Five programs are a matter of an hour, and each of them opens with a password the family knows. Nothing on the old PC is there and nowhere else, so it can be wiped "
          "and passed on the same week."],
         [item("what", "move-all", 1, "They want all the pictures."), item("programs", "before", 5, "One hour."), item("keys", "rely-on-mail", 5, "Every one has an account."),
          item("network", "by-cable", 2, "A lot of data."), item("failures", "retry", 1, "Films that were open."), item("old-pc", "wipe", 1, "Goes to a nephew.")],
         [("Files moved", "all"), ("Programs lost", "none")]),
    case("bookkeeper", "A bookkeeper with a program from 2012", "Few files and forty programs, one of them from a firm that no longer exists.",
         ["The files are across in minutes, and that is the smaller part of the job. Forty programs have to be found again, and the bookkeeping one came on a disc with a key on a "
          "sleeve that was thrown away long ago.",
          "This buyer should not count on the tool. The useful hour is the one spent on a list of programs and keys while the old PC still runs. It should then stay in a cupboard "
          "until a whole tax year has been closed on the new one."],
         [item("what", "pick", 1, "A few folders."), item("programs", "before", 40, "Find out at once which ones can't be had any more."), item("keys", "write-list", 40, "The hour that matters."),
          item("network", "by-wifi", 1, "Little to carry."), item("failures", "by-hand", 1, "A USB stick is enough."), item("old-pc", "cupboard", 1, "It may be the only PC that runs the old program.")],
         [("Files moved", "all, in minutes"), ("Programs at risk", "1, as long as the old PC exists")]),
]
