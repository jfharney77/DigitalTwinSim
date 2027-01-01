"""Two buyers: one for whom the plug-in saves a phone call, one who has no call to make. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospital", "Two teams and one array", "In a hospital one team runs VMware and another looks after the storage.",
         ["The VMware team replaces a patient system and deletes 4 TB of old machines on a Friday. The database team has been waiting for that space and is to get it on Saturday morning. VMware's own reader would be through about a third of it by then.",
          "With the plug-in the VMware team starts the return at seven in the evening, and nobody has to call the storage team. In return the storage team has to allow it, which they do, with a limit for each user.",
          "They also find forty older Windows machines with thick disks. What was deleted inside those stays hidden, plug-in or not. Changing them to thin disks is a project of its own."],
         [item("return-way", "by-plug-in", 1, "The space is wanted the next morning."), item("timing", "run-now", 1, "After the clear-out."), item("timing", "weekly", 1, "For the test machines."),
          item("volume", "vmfs-6", 1, "The current format."), item("disk", "thin", 1, "For every new machine."), item("array", "powermax", 1, "The hospital's array."), item("rights", "with-limit", 1, "The storage team insists on it.")],
         [("4 TB back", "the same evening"), ("Calls to the storage team", "none"), ("Still hidden", "what Windows deleted on thick disks")]),
    case("school", "One person for everything", "A school has one administrator, a small array and a few dozen virtual machines.",
         ["This person has VMware open in one window and the array in the next. They delete perhaps 200 GB in a month, and VMware's own reader returns that in a little over two hours.",
          "The plug-in would be one more small machine to keep up to date, and Dell published security updates for it twice in the second half of 2026. For the return of space alone the school doesn't need it. Checking that the volumes are VMFS 6 and the disks thin does more."],
         [item("return-way", "by-itself", 1, "200 GB in a little over two hours."), item("volume", "vmfs-6", 1, "So that it happens by itself."), item("disk", "thin", 1, "So that Windows is heard too."),
          item("array", "powerstore", 1, "A small one."), item("rights", "ask-first", 1, "There is nobody to ask, it is the same person.")],
         [("Plug-in needed", "no"), ("200 GB back in", "about 2 hours")]),
]
