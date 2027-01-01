"""What there is to choose when a drive may one day fail with data on it."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("cover", "What stays with you", "The service, in two sizes.", "Dell products only, and the system needs at least Basic Support", ["contract", "cupboard"],
             option("no-cover", "Nothing", "Broken parts go back.", "Right for drives that encrypt, and for data that anybody may see."),
             option("keep-drive", "Keep Your Hard Drive", "Failed drives stay.", "Covers a range of drives, the fast ones on PCIe and NVMe included."),
             option("keep-component", "Keep Your Component", "Drives and other parts that remember something stay.", "Memory, main boards, boot cards and power supplies are on Dell's list.")),
    category("day", "When it is bought", "The date decides whether it can be bought at all.", "Before the first drive of that system fails", ["contract"],
             option("with-server", "With the server", "One more line on the order.", "The only moment at which nobody can be too late."),
             option("before-failure", "Later, before anything fails", "Through Dell's sales people, while the guarantee runs.", "Every server that waits is a bet on its drives."),
             option("plus-contract", "Inside ProSupport Plus", "Included.", "Look at the support contract first. You may have it already.")),
    category("before-return", "Before a drive goes back", "What Dell asks of you without the service.", "The drive must stay undamaged", ["wiper", "parcel"],
             option("wipe-first", "Wipe it", "Works if the drive still answers.", "Nothing to do with a drive that is silent."),
             option("return-as-is", "Send it as it is", "What happens to silent drives.", "The data travels. Dell takes no liability for it.")),
    category("encryption", "Encryption", "The other way to the same end.", "The keys must not be in the same parcel", ["keys", "drives"],
             option("no-encryption", "Drives that don't encrypt", "Common in older servers.", "Everything on them can be read by whoever has the drive."),
             option("self-encrypting", "Drives that encrypt themselves", "The drive scrambles all it writes.", "A drive without its key is noise, dead or alive.")),
    category("custody", "Looking after the kept drives", "From here on it is your job.", "Nothing in the service does it for you", ["cupboard", "list"],
             option("locked-list", "Locked, listed and counted", "One person, one list, a count each quarter.", "Shows a missing drive while somebody still remembers it."),
             option("a-drawer", "A drawer", "What happens when nobody is named.", "Forty drives with names on them, and no one who knows how many there should be.")),
    category("ending", "The end of the drive", "A kept drive isn't a destroyed one.", "At your cost", ["shredder", "hammer"],
             option("shred-here", "A shredding firm that comes to you", "The drives never leave the yard whole.", "Ask for a paper with the serial numbers."),
             option("shred-self", "Destroy it yourselves", "Cheap for a few drives.", "Drill, crush or shred. Small flash chips need small pieces.")),
]
