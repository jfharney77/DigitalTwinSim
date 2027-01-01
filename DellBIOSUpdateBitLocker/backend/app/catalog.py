"""What there is to choose around a BIOS update on a locked laptop, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("channel", "Who brings the update", "The choice this twin is about.", "The file is the same either way", ["dell-tool", "windows-update"],
             option("by-dell-tool", "Dell's own tool", "Tells the lock first.", "Dell Command Update, Dell Update or SupportAssist has to be on the laptop."),
             option("by-windows-update", "Windows Update", "Comes by itself.", "Didn't tell the lock in the case Dell describes. That BIOS is no longer offered there."),
             option("by-hand", "Downloaded from Dell.com", "For one laptop.", "Dell's article for this model says that the problem doesn't arise. Dell's general advice is still to suspend the lock first.")),
    category("lock-state", "The lock during the update", "Told or not told.", "Suspending doesn't unscramble the disk", ["chip", "disk"],
             option("suspended", "Suspended for the update", "The next start goes through.", "Until the restart the disk opens without the chip having to agree. So restart soon."),
             option("left-on", "Left as it is", "The chip sees a changed machine.", "The laptop asks for the number, and goes on asking at each start."),
             option("no-lock", "No lock at all", "Nothing ever asks.", "A stolen laptop can be read by anybody. That is no cure.")),
    category("escrow", "Where the numbers are", "To be settled before anything happens.", "Nobody, Dell included, can make one up later", ["numbers"],
             option("company-account", "In the company's account", "Kept without anybody's help.", "Check that every laptop is really in it. The gaps are what hurts."),
             option("personal-account", "In a Microsoft account", "Usual for private laptops.", "It may be the account of somebody who has left."),
             option("on-paper", "On paper or a USB stick", "Works without a network.", "Not in the same bag as the laptop.")),
    category("rollout", "How many at once", "All of them, or a few first.", "The first morning shows which way it goes", ["fleet"],
             option("five-first", "Five laptops first", "Five calls if it goes wrong.", "Costs a day or two."),
             option("all-at-once", "All 200 in one night", "Finished by the morning.", "Or 200 calls.")),
    category("recovery", "When it asks anyway", "What can still be done.", "The first eight digits of the key's ID show which number belongs", ["screen", "help-desk"],
             option("type-key", "Type the number", "The disk opens, and nothing is lost.", "Then suspend and resume the lock once, or it asks again at the next start."),
             option("reinstall", "Install Windows anew", "The laptop works again.", "Everything that was only on it is gone.")),
    category("files", "Where the files are", "What an empty laptop costs.", "An update is a bad day to find out", ["disk"],
             option("files-elsewhere", "On a server or in a backup", "A new Windows costs an afternoon.", "The habit that makes the number less important."),
             option("files-only-here", "Only on the laptop", "Works until the first lost key.", "Or the first stolen bag.")),
]
