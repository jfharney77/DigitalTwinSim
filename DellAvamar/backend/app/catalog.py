"""What there is to decide around Avamar, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("where", "Where the store stands", "The choice that a restore depends on.", "A restore is as fast as the line it comes over", ["store", "wire"],
             option("central", "At headquarters only", "One store to look after.", "Backups are quick. A whole server takes a day to come back over a thin line."),
             option("branch-store", "A small store in the branch", "Restores stay in the building.", "A second store to buy and look after in every branch. It sends its own copy to headquarters."),
             option("ship-it", "Restore at headquarters and send the server", "The files come back in a van.", "Dell suggests it for branches without anybody for computers.")),
    category("first-copy", "The first copy", "The only night on which much travels.", "700 GB take 17.5 hours on this line", ["wire", "sender"],
             option("over-line", "Over the line", "Nothing to carry.", "May need several nights."),
             option("by-disk", "On a portable disk", "Copied at headquarters.", "After that the branch sends only what is new.")),
    category("form", "What Avamar runs on", "The store needs a machine.", "Dell's own box is no longer sold", ["store"],
             option("virtual-edition", "Virtual Edition", "Software on servers you own.", "The form that is left for a new store."),
             option("data-store", "A Data Store box you have", "Gen5A was the last one.", "Support ends on January 31, 2029, according to endoflife.ai.")),
    category("clients", "What is saved", "The program for each kind of machine.", "The lists take some memory on the machine", ["server", "sender", "file-list", "piece-list"],
             option("file-server", "File servers", "What this twin shows.", "0 to 3% of the files change in a day, says Dell."),
             option("virtual-machines", "Virtual machines", "Saved from outside, as whole disks.", "Works with other lists than the ones drawn here."),
             option("databases", "Databases", "Need a part of their own.", "One big file changes every day, so the first list helps little.")),
    category("line-speed", "The line", "What a restore has to fit through.", "40 GB an hour in this story", ["wire"],
             option("thin", "40 GB an hour", "About 90 Mb/s.", "Good for every night, bad for the one day."),
             option("thick", "400 GB an hour", "About 1 Gb/s.", "Everything comes back in 2.5 hours.")),
    category("successor", "Avamar or something newer", "Dell's web pages lead to another product.", "Ask Dell which one it still sells to you", ["store"],
             option("keep-avamar", "Stay with Avamar", "Version 19.12 is current.", "Reasonable for those who run it already."),
             option("data-manager", "PowerProtect Data Manager", "What Dell shows first today.", "The place to begin for anybody new.")),
]
