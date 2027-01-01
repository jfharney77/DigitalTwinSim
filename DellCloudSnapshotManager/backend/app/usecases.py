"""Two firms, one whose machines change every hour and one whose machines never do. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("software-firm", "A software firm that starts machines all day", "Sixty programmers, about 400 machines on Amazon's cloud, and some thirty new ones a week.",
         ["With a list, somebody would have to add thirty machines a week and take others off. After three months without that care, as in the twin, a quarter of the machines would have no backup.",
          "The firm goes by the word \"backup\", and nobody types it. The tool that makes the machines puts it on each one. That removes the typing mistakes, and the twenty orange squares with them.",
          "It doesn't remove the other danger. A team may still rename its labels. So the firm orders the report of unprotected machines for every Monday, and allows only two people to change that one label. "
          "Both cost an hour, once."],
         [item("scope", "by-tag", 1, "New machines join by themselves."), item("labels", "by-tool", 1, "Nobody types the word."), item("clouds", "amazon", 1, "Capital letters count here."), item("timing", "nightly", 1, "A day's work at worst."),
          item("copies", "other-region", 1, "Into an account that programmers can't reach."), item("checking", "weekly-report", 1, "Every Monday.")],
         [("New machines without a backup", "none after the first night"), ("Work each week", "reading one report"), ("Still possible", "somebody renames the label")]),
    case("dentists", "Twelve machines that never change", "A group of dental practices has twelve machines in Microsoft's cloud. The last one was added two years ago.",
         ["Here the list is the better plan. Twelve names are ticked in five minutes, and they'll still be right next year. No word can be misspelled, and nobody can rename a machine out of the backup.",
          "The label would solve a problem that this group doesn't have, and bring one that it doesn't have either.",
          "For twelve machines it should also look at what its cloud offers for backup without any extra service. Dell's page names no price, so the group should use the free 90 days and ask for one before they're over."],
         [item("scope", "by-name", 1, "Twelve names, once."), item("labels", "by-hand", 12, "Not needed for the plan."), item("clouds", "microsoft", 1, "One account."), item("timing", "nightly", 1, "Practices are shut at night."),
          item("copies", "other-region", 1, "Patients' records."), item("checking", "weekly-report", 1, "In case a thirteenth machine turns up.")],
         [("Machines on the list", "12 of 12"), ("Better than a label", "yes, as long as nothing changes"), ("To compare with", "the cloud's own backup")]),
]
