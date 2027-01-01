"""What decides how soon deleted space comes back, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("return-way", "Who passes the news on", "The choice this twin is about.", "Either way, only what VMware knows", ["slow-reader", "plug-in"],
             option("by-itself", "VMware, in the background", "Nothing to install and nothing to do.", "25 to 50 MB a second in the standard setting. 4 TB take up to 44 hours."),
             option("by-plug-in", "The plug-in, when you say so", "For a big deletion whose space is needed soon.", "The array works hard while it runs.")),
    category("timing", "When the plug-in does it", "One task for each volume.", "Read in the guide for version 7.4; check it in yours", ["schedule"],
             option("run-now", "Run now", "After a big clear-out.", "Best in the evening."),
             option("weekly", "Every week", "For volumes where something is always being deleted.", "Pick an hour when nobody works."),
             option("monthly", "Every month", "For volumes that hardly change.", "Space can lie idle for weeks in between.")),
    category("volume", "VMware's volume format", "How VMware writes on the array.", "Decides whether VMware does anything by itself", ["vmware-book"],
             option("vmfs-6", "VMFS 6", "The newer format.", "Returns space by itself."),
             option("vmfs-5", "VMFS 5", "The older format, still found on old volumes.", "Returns nothing until somebody starts it, so the plug-in is worth more here.")),
    category("disk", "How a virtual disk is made", "Chosen when the virtual machine is made.", "Decides whether Windows is heard", ["windows-book"],
             option("thin", "Thin", "Takes space only as it is filled.", "Windows passes its deletions on."),
             option("thick", "Thick", "Takes all its space on the first day.", "What is deleted inside stays hidden from VMware, the plug-in and the array.")),
    category("array", "The Dell array below", "What the plug-in talks to.", "Check the support list of your version", ["array-book"],
             option("powerstore", "PowerStore", "The usual new array.", "Dell names the return of space for it since version 10.0."),
             option("powermax", "PowerMax", "For the largest companies.", "Limits for each user are part of its chapter."),
             option("other-array", "PowerFlex, Unity or XtremIO", "Also in the guide.", "Not every task exists for every array.")),
    category("rights", "What the person at VMware may do", "Set by whoever looks after the array.", "Trust is the real price of the plug-in", ["vmware-person", "array-person"],
             option("with-limit", "Allowed, with a limit", "So much space for each user and no more.", "Described for one family of arrays in the older guide."),
             option("ask-first", "Not allowed", "They ask the person at the array each time.", "Safe and slow, and it needs no plug-in.")),
]
