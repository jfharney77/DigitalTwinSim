"""One company the list is made for, and one that should wait. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("new-company", "A young firm with 300 new PCs", "A firm has bought its first 300 Dell PCs. None has ever had a BIOS password, and all are managed with Intune.",
         ["The rule reaches all 300 at once, since there is no old password in the way. A lost laptop costs the firm one password, and that one is changed after its next use.",
          "What is left to do is small and easy to forget. Once a month somebody exports the passwords, seals the copy and puts it away. The help desk gets the right to open one PC at a time.",
          "Two people are full administrators. Their accounts now guard 300 passwords, so they get the strictest sign-in the firm has."],
         [item("password", "own", 300, "One each."), item("rights", "single-pc", 5, "The help desk."), item("rights", "whole-list", 2, "Two people, strictly guarded."), item("copy-choice", "sealed-copy", 1, "Every month."),
          item("leaving", "clear-first", 1, "Written into the checklist for old PCs."), item("manager", "intune", 1, "In use already.")],
         [("In the list", "300 of 300"), ("One leak opens", "1 PC"), ("Left to chance", "nothing, if the copy is made")]),
    case("three-mergers", "A group on its way out of Intune", "A group of three merged firms has 2,000 PCs, three old common passwords, and a contract for another management program from next summer.",
         ["The three old passwords have to be found and removed first, or the rule will pass by the very PCs that need it. That is weeks of work.",
          "Next summer the list ends with the subscription. By then all 2,000 passwords would have to be cleared again, on PCs that are online and can restart. Any PC that is missed stays locked, and "
          "Dell unlocks them one at a time and against proof.",
          "This buyer should remove the three old passwords now, since they are the real danger, and start with single passwords in the program it will keep."],
         [item("old", "by-script", 3, "Three common passwords, one script for each."), item("password", "no-password", 2000, "Only until the new program takes over."), item("copy-choice", "no-copy", 1, "There is no list to copy."),
          item("manager", "other-manager", 1, "From next summer.")],
         [("PCs to be cleared twice", "none"), ("PCs that one old password still opens", "none"), ("Months without a BIOS password", "until summer, and that is the risk they take")]),
]
