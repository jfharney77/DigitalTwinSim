"""Two buyers: one for whom large packets pay, and one who should leave them alone. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("backup-window", "A backup that fills the night", "A newspaper archive that copies 20 TB to a storage box every night, over two switches of its own.",
         ["20 TB are 2.2 billion packets of 9,000 bytes, or 13.7 billion of 1,500. That is work for the processors at both ends, all night, and here it is worth saving.",
          "The two switches carry nothing but storage, and one person looks after the server, the switches and the box. So there are four places to set, and one person who knows all of them. The large ping is sent over each way, before the first "
          "backup and after every replacement, and it is on the same sheet of paper as the phone number of the service."],
         [item("packet", "packet-9000", 1, "20 TB a night."), item("switch", "switch-set", 2, "By hand, also on a newer release."), item("vlan", "vlan-own", 1, "Only storage."), item("array", "array-plain", 1, "So the ping is theirs to send."),
          item("test", "test-large", 2, "Once over each way."), item("moment", "moment-swap", 1, "On the sheet for replacements.")],
         [("Packets a night", "2.2 billion, not 13.7"), ("Places to set", "4"), ("Places that may be forgotten", "none")]),
    case("branch-office", "Files over other people's network", "An office whose server and storage stand in different rooms of a building, with switches that the landlord runs.",
         ["Between the server and the box there are switches that this office has never seen. Nobody can say what each of them allows, and nobody would tell them about a replacement.",
          "They should stay at 1,500. It costs 6.1 times as many packets, and for a few gigabytes a day nobody will notice. With 9,000 they would save a little work and take on a fault that appears on some day when a stranger replaces a switch, "
          "and that every ordinary test denies."],
         [item("packet", "packet-1500", 1, "Works under every bridge."), item("switch", "switch-default", 1, "Out of their hands."), item("vlan", "vlan-shared", 1, "As the landlord gives it."), item("array", "array-plain", 1, "Set to 1,500 as well."),
          item("test", "test-small", 1, "Enough here, since nothing large is ever sent."), item("moment", "moment-new", 1, "Once.")],
         [("Packets", "6.1 times as many"), ("Lost when a switch is replaced", "nothing"), ("Large packets", "not for them")]),
]
