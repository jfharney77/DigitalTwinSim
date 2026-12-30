"""What there is to choose around erasing a server, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("disks", "Kind of disk", "Decided years earlier, when the server was bought.", "One old disk decides how long the whole server takes", ["disk-1", "disk-10"],
             option("with-key", "Disk with its own key", "Dell's default. Dell calls it Instant Secure Erase.", "Erased in seconds at any size."),
             option("tcg-disk", "Self-encrypting disk with a lock", "The key can also be locked, so a stolen disk is useless.", "Erased the same way. Look after the lock's own key."),
             option("without-key", "Older disk without a key", "Only an overwrite empties it.", "Hours for each disk. The tool does this for SAS and SATA.")),
    category("order", "How the order is given", "Two ways to the same tool.", "Neither can be taken back", ["menu"],
             option("by-menu", "The server's menu", "F10, then Repurpose or Retire.", "Somebody stands in front of a screen and confirms the warnings."),
             option("by-command", "One command", "racadm systemerase, from anywhere.", "Good for a hundred servers, and just as quick on the wrong one.")),
    category("scope", "What else is cleared", "A server remembers more than its disks do.", "Each part has to be named in the order", ["menu"],
             option("disks-only", "Only the disks", "The server keeps its settings.", "Fine if it stays in the house."),
             option("settings-too", "Settings and stored drivers as well", "It starts up like a new one.", "The next owner has to set it up."),
             option("boot-card", "The boot disks on their own card", "Reached by System Erase too.", "Not by the \"physical erase\" in the card's menu, which leaves the data in place.")),
    category("keyserver", "Where the keys come from", "Usually from the disk itself.", "With a key server, the first step is a different one", ["key-1"],
             option("inside-disk", "From inside the disk", "Nothing to prepare.", "The case on this page."),
             option("key-server", "From a key server", "Switch that off first, with racadm sekm disable.", "Skip this and the disks may stay locked for good.")),
    category("proof", "Proof", "What to show an inspector.", "The proof has to leave the server before the server does", ["clock"],
             option("save-log", "Save the server's log", "Dell writes there what was erased.", "Copy it out first, since the same tool can also clear the controller's data."),
             option("witness", "A signed list", "Serial numbers, date and name.", "Some offices ask for paper in any case.")),
    category("before", "Before the order", "The only protection against a mistake.", "Afterwards there is none", ["reader"],
             option("test-backup", "Restore a file from the backup", "Proves that a copy exists and works.", "An hour that somebody may be very glad of."),
             option("second-person", "A second person reads the serial number", "Most mistakes are the wrong server.", "Two minutes.")),
]
