"""What there is to choose around a Virtual Edge Platform 1400, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("box", "Size of the box", "How many cores and how much memory.", "The cores can't be added to later", ["cores"],
             option("vep1420n", "VEP1420N", "4 cores, 8 GB, four sockets, no fan.", "Silent. Room for one program."),
             option("vep1425", "VEP1425", "4 cores, 8 GB, eight sockets.", "One program, and faster sockets."),
             option("vep1445", "VEP1445", "8 cores, 16 GB.", "Two modest programs."),
             option("vep1485", "VEP1485", "16 cores, 32 GB.", "Three programs, with two cores to spare in this story.")),
    category("router", "Program for the way", "Finds the way to head office.", "Each has its own licence", ["way"],
             option("versa", "Versa FlexVNF", "On the box when it arrives.", "The licence comes from Versa."),
             option("other-router", "Another maker's", "Loaded in its place.", "Check that it was tested on this box.")),
    category("guard", "Firewall program", "Keeps strangers out.", "Its needs grow with the attack", ["firewall"],
             option("in-router", "The one inside the routing program", "One program for both jobs.", "Fewer cores, fewer choices."),
             option("own-firewall", "A program of its own", "From the maker the company already uses.", "Wants cores of its own, and a licence.")),
    category("sharing", "Sharing the cores", "What happens when there are too few.", "Somebody always gets less", ["layer", "cores"],
             option("by-need", "By need", "Nothing lies idle.", "In an attack the neighbours get slower."),
             option("fixed-shares", "Fixed shares", "Nobody can take from a neighbour.", "Free cores can't help the one in trouble.")),
    category("layer-kind", "The program beneath", "It hands out the cores.", "It needs a little of the processor itself", ["layer"],
             option("vsphere", "VMware vSphere", "Tested on the box and on Dell's price list.", "Known to many administrators, with a licence."),
             option("adtran", "Adtran Ensemble Connector", "Also tested and on the list.", "Made for boxes in branch offices."),
             option("kvm", "KVM", "Free, part of Linux.", "Somebody has to look after it.")),
    category("visits", "Changing something", "How a new job gets into the shop.", "A broken box still needs a visit", ["trips", "office"],
             option("over-the-line", "Over the line", "Minutes, from a desk.", "Works while the line works."),
             option("technician", "A technician", "For the first plug, and when the hardware fails.", "One box for three jobs means that all three stop until then.")),
]
