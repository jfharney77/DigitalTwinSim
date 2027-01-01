"""A cluster whose keys belong in a safe, and a single server where much more is at stake. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("vmware-cluster", "Twelve servers with VMware", "A hospital runs its virtual machines on twelve servers with ESXi and a shared storage array.",
         ["Every server has the card, and every one has locked its settings with it, whether anybody noticed or not. A broken board is nothing unusual over the years.",
          "Reading out the keys takes twelve minutes, once. A single new installation takes about four hours in this story. The first broken board pays for the twelve minutes twenty times over.",
          "Even without a key the hospital wouldn't lose a patient's record, because the virtual machines lie on the array. It would lose an afternoon, on a day when a server is already missing."],
         [item("module", "with-card", 12, "One in each server."), item("system", "esxi", 12, "Locks its settings by itself."), item("notes", "in-a-safe", 12, "All twelve, and not eight."),
          item("change", "new-board", 1, "About one a year."), item("repair", "key-from-safe", 1, "The server is dead by then.")],
         [("Time for the keys", "12 minutes, once"), ("Time saved at each broken board", "about 4 hours"), ("Data at risk", "none on the servers")]),
    case("one-windows-server", "One Windows server under a desk", "A law firm has a single server with Windows, and its disks are encrypted with BitLocker.",
         ["Here the card guards the files themselves. Without the key, a new board would leave the firm in front of whole disks that nobody can read. There is no shared storage with a second copy.",
          "So this firm needs the note more than the hospital does. It should print the recovery key today, keep it outside the office, and tell the technician before the work begins, so that BitLocker can be suspended "
          "if the server still runs.",
          "Going without the card would avoid the question. It would also mean that anyone who carries the server out of the door can read the files. For a law firm that isn't a real choice. A backup is needed either way."],
         [item("module", "with-card", 1, "The files are confidential."), item("system", "windows", 1, "Whole disks are locked."), item("notes", "in-a-safe", 1, "On paper, in another building."),
          item("change", "new-board", 1, "Rare, and enough once."), item("repair", "key-first", 1, "If the server still starts.")],
         [("At risk without the key", "all files on the disks"), ("Cost of the note", "a minute and a sheet of paper")]),
]
