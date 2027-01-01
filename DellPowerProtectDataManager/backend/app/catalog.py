"""What there is to choose around a virtual machine's backup, and what each choice does to the machine."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("ways", "The way a copy is made", "The choice this twin is about.", "The version of vSphere can overrule it", ["policy", "watcher", "detour", "helper"],
             option("way-transparent", "Transparent Snapshots", "The machine is not stopped.", "The default for simple backups of machines."),
             option("way-vmware", "VMware's way", "The machine stops for a moment.", "Works on every version, and is what remains when the other can't be used.")),
    category("floor", "The version of vSphere", "What lies under the machine.", "Chosen by the people who run the servers, often others than those who run the backups", ["vsphere", "host"],
             option("v8", "vSphere 8", "Dell's piece works.", "Nothing to plan."),
             option("v90", "vSphere 9.0", "Dell's piece doesn't work.", "Plan for stops, for a full backup at the change, and for copy helpers."),
             option("v91", "vSphere 9.1", "Dell's piece works again.", "Needs version 20.1 of the software or newer.")),
    category("depth", "What is prepared", "Whether the program inside is told about the backup.", "The default way depends on this", ["machine", "policy"],
             option("machine-only", "The machine as it is", "Like pulling the plug and copying the disk.", "Transparent Snapshots by default. Most programs recover from it."),
             option("sql-ready", "SQL Server prepared first", "The database finishes its work and says so.", "VMware's way by default. Transparent Snapshots can be chosen."),
             ),
    category("load", "How busy the machine is", "Decides how long a stop can get.", "One case in Dell's articles lasted 59 seconds", ["machine", "minute", "hour"],
             option("quiet-night", "Quiet at night", "A stop of about a second.", "Either way will do."),
             option("busy-night", "Busy all night", "The stop can be long enough to cut connections.", "This is what the other way was made for.")),
    category("left-out", "Machines that always go VMware's way", "Some can't be copied the other way.", "Dell's guide has the full list", ["disk", "watcher"],
             option("fault-tolerant", "Machines with fault tolerance", "VMware keeps a twin of them running.", "Always VMware's way."),
             option("raw-disks", "Machines with raw disks", "Their disk is a real one and not a file.", "Always VMware's way.")),
    category("helpers", "Copy helpers", "They read a frozen disk and carry it away.", "Needed in number only for VMware's way", ["helper"],
             option("built-in", "The built-in one", "Part of the software.", "Enough for most uses of Transparent Snapshots."),
             option("more-helpers", "More of them", "Machines of their own.", "For many machines at once. Keep some if vSphere 9.0 is coming.")),
    category("watching", "What you watch", "A green backup says nothing about how it was made.", "Look at the way that was used, after every upgrade", ["store", "policy"],
             option("watch-result", "Whether it succeeded", "The usual report.", "Stays green in the last step of this story."),
             option("watch-way", "Which way was used", "Shown with each job.", "The only sign of the change, apart from the stops themselves. Where it is shown is not on the pages read.")),
]
