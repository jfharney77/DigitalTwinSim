"""What there is to choose around PowerFlex in a cloud, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("spread", "One zone or three", "The choice this twin is about.", "Six servers at least over three zones", ["zone-a", "zone-b", "zone-c"],
             option("three-zones", "Three zones", "A lost zone is ridden out.", "Farther apart, so each read and write takes a little longer, and the cloud charges for traffic between zones."),
             option("one-zone", "One zone", "A lost server is ridden out, a lost zone isn't.", "Quicker and cheaper. Less room has to stay empty.")),
    category("reserve", "Room kept empty", "Set as a share of the whole.", "It has to hold what the largest loss takes away", ["kept"],
             option("zone-worth", "A zone's worth", "A third, or 34% as Dell rounds it.", "Every block gets its second copy back after a lost zone."),
             option("server-worth", "One server's worth", "A sixth, with six servers.", "Enough for a broken server. After a lost zone many blocks stay single.")),
    category("drives", "Drives or rented disks", "What the data lies on.", "Decides what a server remembers after it was switched off", ["server-a1", "server-a2"],
             option("local", "Drives in the server", "Fast. The i3en servers have four of 7.5 TB.", "Everything on them is gone after a shutdown. Never switch off two zones on purpose."),
             option("volumes", "The cloud's own disks", "They outlive the server.", "Billed apart from the server. In Dell's test they rebuilt at less than half the speed.")),
    category("growth", "Adding servers", "All zones grow together.", "Three at a time", ["server-a1", "server-b1", "server-c1"],
             option("plus-three", "Three more", "One for each zone.", "30 TB more data for 90 TB rented."),
             option("stay", "Stay at six", "The smallest over three zones.", "60 TB of data at the most.")),
    category("cloud", "Whose cloud", "The software is Dell's, the computers are not.", "Dell's rebuild speed was measured on AWS", ["program"],
             option("aws", "Amazon Web Services", "The one in this twin.", "Dell's papers describe it most closely."),
             option("azure", "Microsoft Azure", "The same software.", "Other server types. Ask for figures of its own.")),
    category("release", "Which release", "They don't all protect data the same way.", "Two copies here; parity in PowerFlex 5 on premises", ["one-block"],
             option("two-copies", "A release with two copies", "What Dell's cloud papers describe.", "The arithmetic of this page."),
             option("parity", "A release with parity", "Less to rent for the same data.", "Ask Dell what it does when a zone is lost before you count on it.")),
]
