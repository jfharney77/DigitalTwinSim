"""What the System Erase twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Ten full disks of 10 TB: nine with a key of their own, one older disk without. Illustrative.
DISKS, KEYED, DISK_TB = 10, 9, 10
#: What an older disk writes on average over its whole surface.
WRITE_MB_S = 200
#: How long a disk with a key takes to change it, whatever its size. Dell says "seconds"; the twin counts ten.
KEY_SECONDS = 10

_ISE = ("Instant Scramble Erase, Dell Technologies Info Hub", "https://www.dell.com/en-us/infohub/articles/instant-scramble-erase")
_MENU = ("PowerEdge: Securely use Cryptographic Erase for Drives in the Lifecycle Controller, KB 000201526",
         "https://www.dell.com/support/kbdoc/en-us/000201526/secure-cryptographic-erase-drives-in-the-lifecycle-controller")
_COMMAND = ("iDRAC9: How to Use RACADM systemerase to Erase Server Data and Components, KB 000460243",
            "https://www.dell.com/support/kbdoc/en-aw/000460243/power-edge?lang=en")
_BOSS = ("Instructions on how to securely erase M.2 SSDs installed on the BOSS adapter, KB 000206412",
         "https://www.dell.com/support/kbdoc/en-us/000206412/instructions-on-how-to-securely-erase-m-2-ssds-installed-on-the-boss-adapter")
_DRIVE = ("StorageReview, HGST Ultrastar He10 10TB review", "https://www.storagereview.com/review/hgst-ultrastar-he10-10tb-enterprise-hard-drive-review")

FACTS = [
    from_dell("Each such disk has \"a built-in encryption/decryption engine\" that is always on. Its key \"is kept entirely within the drive, with no way of getting to it from the "
              "outside\". To erase, the disk throws the key away for good and makes a new one.", *_ISE, "2026-12-29"),
    from_dell("That takes seconds and \"is independent of the drives' capacity\". A disk without a key \"may require hours\". Afterwards a disk returns "
              "\"meaningless bytes until new data is written\", or zeros like a new one.", *_ISE, "2026-12-29"),
    from_dell("PowerEdge servers are sold with these disks as the default, as SATA, SAS and NVMe. They meet the \"purge\" level of the American guideline NIST SP 800-88.",
              *_ISE, "2026-12-29"),
    from_dell("The way there is the server's own menu: F10, Hardware Configuration, Repurpose or Retire. Several warnings call it \"an unreversible process\". Then the server restarts.",
              *_MENU, "2026-12-29"),
    from_dell("The command racadm systemerase does the same and can also clear settings, stored drivers and the controller's own data. Disks without a key are overwritten, if they are SAS or SATA. "
              "Afterwards the server stays switched off. What was erased is written to the Lifecycle Log.", *_COMMAND, "2026-12-29"),
    from_dell("Where the keys come from a key server, that has to be switched off first, or disks may end up \"permanently locked\".", *_COMMAND, "2026-12-29"),
    from_dell("The small boot disks on a BOSS card are reached too. The \"physical erase\" in the card's own menu is something else: it leaves the data in place.",
              *_BOSS, "2026-12-29"),
    from_other("One 10 TB hard disk is rated at 249 MB/s.", *_DRIVE, "2026-12-29"),
    from_other("A hard disk is slower towards its center. One 10 TB disk reads 249 MB/s at the outer edge and 171 at the inner. The twin uses 200 MB/s for the whole "
               "disk.",
               "Oracle, 10 TB SAS disk specification",
               "https://docs.oracle.com/cd/E86845_01/html/E86846/grtjq.html", "2026-12-30"),
    worked_out("10 TB at 200 MB/s take 50,000 seconds, or 13.9 hours. Ten old disks one after the other take 5.8 days. In five minutes an old disk "
               "writes over 60 GB."),
    illustrative("The server: ten full disks of 10 TB, nine with a key and one without. Both kinds start at the same moment. The ten seconds for a new key stand for Dell's \"seconds\"."),
]

#: What was built differently from product_specs/DellSystemErase.md, and why.
CHANGES = [
    "The act has a sixth step, five minutes after the order. It shows what a call to stop would still save: nearly all of the old disk and nothing of the nine.",
    "The spec has somebody say yes three times. Dell's page speaks of several warnings and doesn't count them, so the twin doesn't either.",
    "The spec asked whether the boot disks on their own card are reached. Dell's page says that they are.",
    "The spec asked what proof the owner gets. Dell writes the erasure to the Lifecycle Log. Whether the option that erases the controller's data also removes "
    "that log isn't said on the page, so the twin advises saving it first.",
    "A server with a key server still switched on: Dell warns, and the real command isn't said to refuse. The panel stops there and calls that its own rule.",
    "The menu isn't drawn as a screen. It is one block, because no picture of it was read.",
]
