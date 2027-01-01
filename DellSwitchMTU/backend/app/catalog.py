"""What there is to choose around the size of a packet, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("packet", "The size of a packet", "The choice that starts it all.", "It has to be allowed at every place on the way", ["server", "packets"],
             option("packet-1500", "1,500 bytes", "Works everywhere.", "6.1 times as many packets for the same file."),
             option("packet-9000", "9,000 bytes", "Fewer packets, less work at both ends.", "One forgotten place is enough to lose them.")),
    category("switch", "What the switch allows", "The height of the bridge.", "The lowest place on the way counts", ["switch-1", "switch-2"],
             option("switch-set", "Set to 9,216 by hand", "Right on every release.", "It is part of the saved settings, so a replacement gets it if they are copied over."),
             option("switch-default", "Left as it is", "9,216 since release 10.5.4.4, and 1,532 before.", "Two switches can differ without anybody having touched them.")),
    category("vlan", "The VLAN", "A network inside the network, often one just for storage.", "It takes the smallest figure among its ports", ["switch-1", "switch-2"],
             option("vlan-own", "One of its own for storage", "Few ports, and all can be set alike.", "Easy to check as a whole."),
             option("vlan-shared", "Shared with everything else", "Saves work at the start.", "One port with a small figure pulls the whole VLAN down.")),
    category("array", "The storage box", "The other end has a setting too.", "It has to match the server", ["array"],
             option("array-checks", "One that tests its own networks", "PowerStore does, with a small and a large ping.", "Between its own addresses. It doesn't test the server's way."),
             option("array-plain", "One that leaves it to you", "Then the large ping is your job.", "From every server, over every way.")),
    category("test", "The test", "What somebody does when nothing works.", "A test has to be as large as what it stands for", ["small-ping", "large-ping"],
             option("test-small", "An ordinary ping", "Says that the other side is there.", "Says nothing about large packets."),
             option("test-large", "A ping of 8,972 that must not be cut", "Says whether 9,000 gets through.", "Send it over each way separately, since half can work.")),
    category("moment", "When to check", "The setting is forgotten at certain moments.", "Each of them has happened to somebody", ["switch-1", "switch-2", "large-ping"],
             option("moment-new", "Before the first file", "While nobody depends on it.", "Two minutes."),
             option("moment-swap", "After each replacement", "The moment in this story.", "A spare from the shelf may run an older release."),
             option("moment-update", "After an update", "Ports that were never set take the new figure.", "From 1,532 to 9,216, so it gets better and not worse.")),
]
