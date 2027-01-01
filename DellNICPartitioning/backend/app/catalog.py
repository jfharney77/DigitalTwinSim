"""What there is to decide around a partitioned port, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("limits", "The upper limit", "How much a partition may have when the others are quiet.", "Counts for sending only", ["gate-1", "gate-2", "gate-3", "gate-4"],
             option("limit-open", "100%", "Whatever nobody needs can be used.", "The guaranteed shares still protect the others. The usual choice."),
             option("limit-quarter", "25% each", "Nobody ever gets more than a quarter.", "Predictable, and much of the cable lies unused. One of Dell's older cards comes like this."),
             option("limit-move", "A limit for the move alone", "The pushy one is held, the others aren't.", "It also protects the servers that guests are moved to.")),
    category("shares", "The guaranteed share", "What a partition can be sure of when all want to send.", "At least 1% each, 100% together on the Intel X710", ["gate-1", "gate-2", "gate-3", "gate-4"],
             option("shares-equal", "25% each", "Simple.", "Fine as long as no one kind matters more."),
             option("shares-disks", "More for the disks", "For instance 70, and 10 for each of the others.", "Everything on a server waits for its disks.")),
    category("far-end", "The other end", "The only place for a rule on what comes in.", "Needs the people who run the switch", ["switch-out", "other-server"],
             option("far-none", "No rule", "A guest that comes in takes what it can get.", "Harmless as long as the cable is seldom full."),
             option("far-switch", "A limit at the switch", "One rule for everything that comes to this server.", "The switch has to know which traffic is a move."),
             option("far-sender", "A limit at every sender", "Set on the cards of all servers that may send a guest here.", "No switch needed. One server that was forgotten is enough to spoil it.")),
    category("cables", "Ports and cables", "Partitions share whatever happens to the cable.", "No team from two partitions of one port, and no LACP with the switch", ["road-out", "road-in"],
             option("one-cable", "One port", "Cheap.", "Pull the cable, and all four partitions are gone at once."),
             option("two-cables", "Two ports to two switches", "Each kind of traffic has a partition on both.", "Team a partition of the first port with one of the second."),
             option("four-cards", "A cable for each kind", "Nothing has to be shared in either direction.", "Four ports, four cables and four switch ports for each server.")),
    category("card", "The card", "Not every card can be divided.", "Check before ordering", ["gate-1"],
             option("card-can", "One that can", "The Intel X710, for instance.", "It is switched on in the server's setup menu, and the server has to restart."),
             option("card-cannot", "One that can't", "Dell names the Intel XXV710 and the ConnectX-4 Lx.", "Then the sharing is left to the operating system.")),
    category("faster", "A wider cable", "The other way to make peace.", "Costs a card, a cable and a switch port", ["road-out", "road-in"],
             option("stay-ten", "Stay at 10 Gb/s", "Rules decide who waits.", "The cheapest way."),
             option("go-25", "Go to 25 Gb/s", "Helps in both directions.", "A move takes what it can get here too. It is just over sooner.")),
]
