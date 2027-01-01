"""What there is to choose around SEKM, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("key-place", "Where the key is kept", "The choice this twin is about.", "The drives have to be of the kind that encrypts itself", ["raid", "key-server"],
             option("key-inside", "In the RAID card", "Dell calls it Local Key Management.", "Covers a stolen drive. Opens for whoever has the whole server."),
             option("key-outside", "On a key server", "This product.", "Covers a stolen server too. Each cold start needs an answer."),
             option("no-key", "No locking at all", "The drives behave like any others.", "A drive that leaves the building can be read.")),
    category("spares", "Spare key servers", "They decide whether an outage matters.", "One main server and up to eight spare addresses", ["spare", "key-server"],
             option("no-spare", "None", "One machine fewer to look after.", "When it is down, a power cut locks your servers."),
             option("spare-same-room", "One in the same room", "Covers a broken machine.", "Goes dark in the same power cut."),
             option("spare-elsewhere", "One in another place", "Covers the machine, the room and the line.", "The way to do it.")),
    category("distance", "Where the key server stands", "The protection is only as good as the distance.", "Any place the iDRAC can reach over the network", ["office", "garage"],
             option("other-building", "In another building", "A thief would need to break in twice.", "The line between the two now matters."),
             option("same-rack", "In the same rack as the servers", "Simple to cable.", "Whoever takes the rack takes the keys as well.")),
    category("controllers", "What holds the drives", "Each controller gets a key of its own.", "Check the support list for your card and its firmware", ["raid", "drives"],
             option("raid-card", "A PERC RAID card", "As drawn here.", "A replaced card gets a new key and locks the drives again with it."),
             option("direct-nvme", "NVMe drives without a card", "Dell's guide asks for drives with TCG Opal 2.0.", "Each stands on its own. Ask how they behave in a warm restart.")),
    category("licence", "Licence", "The server's side of it.", "The key server is bought separately, from another firm", ["idrac"],
             option("bundled", "iDRAC10 Enterprise or Datacenter", "The licence is included.", "Nothing more to buy from Dell."),
             option("separate", "iDRAC10 Core", "The licence is separate.", "Ask for it when you order the server.")),
    category("power-order", "What comes up first after a power cut", "A rule for your building, and nobody sells it.", "Key server and network before everything else", ["start"],
             option("keys-first", "Key server first", "Servers find somebody to ask.", "Write the order down and test it once."),
             option("all-at-once", "Everything at once", "Nothing to plan.", "Servers may ask before the key server is awake. The iDRAC tries again by itself.")),
]
