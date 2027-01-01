"""What there is to choose between a server and its disks."""

from __future__ import annotations

from twinkit.oneidea import category, option

_CARDS = ["card-a", "card-b", "card-c"]

CATALOG = [
    category("card", "The card", "Who does the thinking.", "Chosen with the server, and changed later only with an empty server", _CARDS,
             option("hba465i", "HBA465i", "Passes 16 SAS or SATA disks through.", "Dell's list of controllers still has it. It wasn't on the order pages looked at for this twin, so ask Dell whether your server can have it."),
             option("h965i", "PERC H965i", "RAID on the card, 8 GB of cache.", "Takes NVMe drives as well. For a server that has to look after itself."),
             option("hba465e", "HBA465e", "The sister with sockets on the outside.", "For shelves of disks and tape drives beside the server.")),
    category("above", "What runs above", "The choice that decides whether the card is right.", "Storage software has a list of cards it accepts, and the card has to be on it", ["view-b", "view-c"],
             option("nothing", "Nothing", "Each disk is used by itself.", "With an HBA this means no protection at all."),
             option("vsan", "VMware vSAN, older form", "Copies on several servers.", "VMware recommends a card that passes the disks through."),
             option("ceph", "Ceph", "Copies on several servers, free of a license.", "Red Hat's guide calls RAID under it a duplication.")),
    category("servers", "How many servers", "Copies need somewhere to go.", "Copies on the same server don't help when the server dies", ["server-2", "server-3"],
             option("one", "One", "No neighbor, no second copy elsewhere.", "Take the RAID controller."),
             option("three", "Three", "The usual smallest number.", "One may be away while the other two hold everything.")),
    category("disks", "The disks", "What the card is plugged into.", "SAS and SATA only on the HBA465i", ["disks-a", "disks-b", "disks-c"],
             option("sas", "SAS", "Up to 22.5 Gb/s to each.", "Two data paths, for servers and storage shelves."),
             option("sata", "SATA", "6 Gb/s.", "Cheaper. Large hard disks for archives."),
             option("nvme", "NVMe", "Joined to the processor directly.", "They don't need an HBA, and the HBA465i doesn't take them.")),
    category("repair", "When the card breaks", "All its disks are gone from sight at once.", "Same type of card for the exchange", _CARDS,
             option("spare-hba", "A new HBA", "Nothing to restore.", "Dell's guide for the older HBA355 says that a new card takes over the old one's settings by itself."),
             option("spare-raid", "A new RAID controller", "It has to recognize the set of disks.", "The set is described on the disks, and somebody confirms that it is to be taken over.")),
]
