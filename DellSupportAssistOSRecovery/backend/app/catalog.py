"""What there is to choose, most of it before anything goes wrong."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("switch", "Settings in the firmware", "Two switches that have to be on beforehand.", "Look for them under SupportAssist in the BIOS", ["firmware"],
             option("connect-on", "BIOSConnect on", "The firmware may fetch a helper.", "Without it the chip knows the address and doesn't use it."),
             option("connect-off", "BIOSConnect off", "Only the copy on the drive.", "Some companies want it so and repair their PCs in another way."),
             option("firmware-new", "And the firmware up to date", "Older versions trusted too easily.", "Before June 2021 the check of the server's identity was faulty. Every model got an update.")),
    category("source", "Where the helper comes from", "Three places.", "Dell looks on the drive first", ["room", "dell", "stick"],
             option("from-drive", "The small room on the drive", "Quick, and needs no network.", "Fails together with the drive."),
             option("from-dell", "Dell's servers", "Needs a network, not the drive.", "1 to 2 GB."),
             option("from-stick", "A rescue stick", "For places without internet.", "Has to be made beforehand on a PC that works, with at least 24 GB free.")),
    category("line-out", "The way out", "What the firmware can use.", "No network, no download", ["network"],
             option("wifi", "Wi-Fi with a password", "You type it in on a plain screen.", "Try a phone's hotspot if the Wi-Fi asks you to sign in on a web page."),
             option("wired", "A cable", "Found by itself.", "The surest way.")),
    category("repair", "What the helper does", "From gentle to rough.", "The rough ones delete everything", ["helper", "windows"],
             option("mend", "Mend Windows", "Files stay.", "Checks the start files and the health of Windows."),
             option("reset-local", "Reset to how it was sold", "All files are deleted.", "From the copy on the drive."),
             option("reset-cloud", "New Windows from the cloud", "All files are deleted.", "The newest version, and the only way on an empty drive.")),
    category("files", "Your files", "The one thing Dell can't send you.", "Only what was saved elsewhere comes back", ["stick", "windows"],
             option("copied-before", "Kept elsewhere all along", "A reset hurts nobody.", "A company's server or a cloud folder."),
             option("copied-now", "Copied to a stick before the reset", "The helper offers it.", "Only if the drive can still be read."),
             option("not-copied", "Only on this drive", "Gone after a reset.", "The most common case at home.")),
    category("keys", "The key to an encrypted drive", "Many PCs lock their drive without saying much about it.", "48 digits, and no way round them", ["key"],
             option("key-listed", "In a list", "The company keeps it.", "Try one a year to see whether the list is right."),
             option("key-unknown", "Nobody knows", "Then only a reset is left.", "Look in the Microsoft account first.")),
]
