"""Two buyers: one whose lists of people collide, and one who has a single list. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("bought-firm", "A builder that has bought a haulage firm", "600 people here, 400 there, both on Linux machines with their own lists of numbers.",
         ["50 numbers are on both lists. In one zone 100 of the 1,000 people could open a stranger's files, one in ten, and nobody would be told.",
          "The other way out is to give 50 people new numbers and to change the owner of every file they have. That can be done, but one forgotten folder is enough to go wrong. Two zones need no new "
          "number at all, and they use up 2 of the 50 zones.",
          "The common drawings are kept twice, 10 TB more. If they changed every day, this firm would do better to bring its two lists into one and then share a single folder."],
         [item("layout", "zone-each", 2, "One for each firm."), item("lists", "unix-list", 2, "Each firm keeps its own."), item("identity", "native", 1, "The numbers never meet."),
          item("sharing", "two-copies", 1, "10 TB more."), item("admin", "system-only", 1, "Files stay out of it."), item("addresses", "own-names", 2, "A name for each firm.")],
         [("People who can open strangers' files", "0 of 1,000"), ("Numbers changed", "none"), ("Kept twice", "10 TB")]),
    case("one-school", "A school with one directory", "2,000 people in a single Active Directory, and an administrator who has read about zones.",
         ["Everybody is on one list, so no identity is used twice. A wall between teachers and students would keep nobody out who isn't kept out already by the rights on the folders.",
          "This school doesn't need a second zone for safety. One zone for files beside the System zone is enough, and it is less to look after.",
          "If the school later takes in another one with a list of its own, that is the day for a second zone. The files of the first don't have to move for it."],
         [item("layout", "single-zone", 1, "One list, one zone for files."), item("lists", "windows-list", 1, "One domain."), item("identity", "native", 1, "Windows identities on the disk."),
          item("sharing", "no-sharing", 1, "Rights on folders do the job."), item("admin", "system-only", 1, "Kept free of files."), item("addresses", "own-names", 1, "One name for all.")],
         [("Identities used twice", "none"), ("Zones needed for files", "1"), ("Time for a second one", "when a second list arrives")]),
]
