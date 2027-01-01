"""What there is to choose when moving to a new PC with Dell Migrate, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("what", "What to move", "The tool finds files and settings and ticks them for you.", "Files and certain settings only", ["old-files", "new-files", "mover"],
             option("move-all", "Everything", "One press.", "Ten years of clutter come along, if the new drive has room."),
             option("pick", "Choose", "Folder by folder.", "Takes an hour, and it is a good moment to leave things behind.")),
    category("programs", "The programs", "They have to be installed again in any case.", "The tool never moves one", ["old-programs", "new-programs", "makers"],
             option("before", "Install them first", "What Dell recommends.", "The files then find their programs waiting."),
             option("later", "Install them afterwards", "One at a time, when needed.", "The one you use once a year is missed after the old PC has gone.")),
    category("keys", "Keys and accounts", "What proves that you paid for a program.", "Nobody collects them for you", ["old-programs", "your-list"],
             option("write-list", "Write a list", "Every program, its account and its key.", "An hour of work before the old PC goes."),
             option("rely-on-mail", "Rely on old mails", "Often enough.", "Fails for programs from a shop, a disc or an address you no longer have.")),
    category("network", "The network at home", "How the files travel.", "Both PCs on the same one", ["home-network"],
             option("by-cable", "By cable", "Dell's guide calls it the fastest.", "Two cables to the same box for an afternoon."),
             option("by-wifi", "By Wi-Fi", "Nothing to plug in.", "Slower. The guide prefers the 5 GHz band to 2.4.")),
    category("failures", "The list of failures", "What to do about things that didn't go across.", "Lists files and settings, not programs", ["failed-list"],
             option("retry", "Try them again", "Close all programs first.", "Works for files that were open."),
             option("by-hand", "Copy them by hand", "With a USB stick.", "Needed if a file is damaged.")),
    category("old-pc", "The old PC afterwards", "The only step that can't be taken back.", "The tool erases only after the two PCs have been connected", ["erase", "old-pc"],
             option("cupboard", "Keep it for a month", "The cheapest insurance there is.", "It takes up a shelf, and you notice what is missing in time."),
             option("wipe", "Wipe it and pass it on", "Safe for your files.", "Do it when every program runs. Dell adds that no erasing is as clean as a new drive.")),
]
