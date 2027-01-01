"""Two stores: an old one whose owner needs everything locked soon, and a new one that needs none of it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("audit", "An insurer with an audit in spring", "100 TB of old backups, and a promise to the auditors that everything is locked.",
         ["Encryption was turned on in January, and the screen says so. If the auditors only look at the screen, they will be satisfied. If they ask how much of the data is locked, the answer in February is a tenth.",
          "Waiting would take until November. So the second command is given on a Friday. At the speed of Dell's example the cleaning would be through in about 16 hours. This store is smaller and older, so a whole week is set "
          "aside for it, and enough free space is checked first.",
          "The passphrase goes into two safes in two buildings. Before every move somebody tries whether it is still the right one."],
         [item("old-data", "apply", 1, "Before the audit."), item("start", "later", 1, "The store has been in use for years."), item("rotation", "quarterly", 1, "Four new keys a year."),
          item("old-keys", "keep", 4, "Each until its last backup has expired."), item("passphrase", "two-people", 2, "Two safes."), item("key-place", "inside", 1, "One store, no key server.")],
         [("Locked in February, without the command", "10 of 100 TB"), ("By waiting alone", "November"), ("With the command", "after one long cleaning")]),
    case("already-locked", "A lab whose programs lock everything themselves", "A new, empty store, and backups that arrive encrypted.",
         ["The lab's programs encrypt their backups before they send them. Nobody who steals the disks can read them, whatever the store does. Locking them a second time costs about 1% of space and some speed, and it protects from "
          "nothing new.",
          "This lab can leave the function off. What it should think about is another matter: data that arrive encrypted look like noise to the store, so it finds no duplicates in them and needs far more disks.",
          "The better order would be to send the data open over a protected line and let the store lock them after it has taken out the duplicates. The store is empty, so with the function on from the first day there are no old "
          "data to clean."],
         [item("start", "first-day", 1, "If the programs stop encrypting."), item("old-data", "wait", 1, "There are none."), item("rotation", "never", 1, "As long as the programs do it, the store has no key."),
          item("passphrase", "two-people", 1, "From the day the function is on."), item("key-place", "outside", 1, "The lab runs a key server anyway.")],
         [("Open to a thief today", "nothing"), ("What the function would add now", "nothing"), ("Long cleanings needed", "none")]),
]
