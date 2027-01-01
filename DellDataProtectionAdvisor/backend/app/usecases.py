"""Two buyers: one who can't compare by eye any more, and one who still can. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("bank", "Three backup programs and an auditor", "A bank grew by buying two others, and each brought its own backup program.",
         ["Every program reports its own share, and each says nearly 100%. None of them can say how many machines the bank has. The auditor asks exactly that every spring.",
          "The Advisor reads all three programs and VMware, and names the machines that are in none of the three. The inventory comes from the purchasing department once a month.",
          "The work lies in the names. A server called one thing in VMware and another in the backup program looks like a gap and isn't one. The first list will be long, and "
          "most of it will be spelling. Somebody has to go through it once."],
         [item("backup-programs", "dell-backup", 1, "The bank's own."), item("backup-programs", "other-backup", 2, "They came with the two others."),
          item("machine-lists", "all-vmware", 1, "Branches included."), item("stock", "cmdb", 1, "For the machines that aren't virtual."),
          item("reports", "gap-report", 1, "What the auditor wants."), item("alarms", "alert", 1, "New machines appear daily."), item("decision", "leave-it", 1, "In writing, for test machines.")],
         [("Programs compared", "3"), ("The auditor's question", "answered from one list"), ("Work left to people", "matching names, and deciding")]),
    case("small-firm", "Twenty servers and one program", "A small firm with a single backup program and one person who looks after it.",
         ["Twenty names fit on a sheet of paper. The person in charge can print the backup list and VMware's list, lay them side by side and be finished in five minutes. That's "
          "the same comparison.",
          "A program to install, update and learn would cost more time than it saves. This firm shouldn't buy it. It should put the five minutes in the calendar, on the first "
          "of every month."],
         [item("machine-lists", "main-vmware", 1, "The only one there is."), item("stock", "no-inventory", 1, "The person knows every machine."),
          item("reports", "share-report", 1, "Comes with the backup program itself."), item("decision", "add-it", 1, "Room is no problem with twenty.")],
         [("Machines", "20"), ("Comparison by eye", "about five minutes a month"), ("Needs this product", "no")]),
]
