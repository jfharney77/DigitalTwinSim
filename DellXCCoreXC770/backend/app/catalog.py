"""What there is to choose around an XC770, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("licence", "Licence and help", "The same server is sold in two ways.", "Decides who is asked when something is wrong", ["server-a"],
             option("xc-core", "XC Core", "Nutanix-ready, with a choice in licensing.", "For firms that buy their Nutanix licences themselves."),
             option("xc-plus", "XC Plus", "Nutanix software and licences in the box.", "Dell sells it as one finished appliance.")),
    category("copies", "How many copies", "Every piece is kept more than once.", "Each copy takes its full size", ["shelf-a", "shelf-b", "shelf-c", "shelf-d"],
             option("two-copies", "Two", "One server can fail.", "The count used in this twin. Half the room on the drives is for second copies."),
             option("three-copies", "Three", "Two servers can fail.", "More is at home by chance after a move, and two thirds of the room goes to copies.")),
    category("cluster", "How many servers", "The size of the group.", "A standard cluster starts at three", ["server-a", "server-b", "server-c", "server-d"],
             option("three-nodes", "Three", "The smallest standard cluster.", "Half the data is there by chance after a move."),
             option("four-nodes", "Four", "The size in this twin.", "A third is there by chance."),
             option("many-nodes", "Sixteen", "A large cluster.", "One part in fifteen is there by chance, so almost everything has to be fetched.")),
    category("moving", "Who moves the machines", "A move takes a minute and settling in takes days.", "Every move starts the settling in again", ["slot-a", "slot-b", "slot-c", "slot-d"],
             option("by-hand", "By hand", "For repairs and new servers.", "Machines stay long enough to have their data around them."),
             option("automatic", "By itself, to even out the load", "The cluster decides.", "Worth it when a server is too full. Every move costs some slow hours.")),
    category("network", "Network between them", "What second copies and missing pieces travel on.", "Busiest after a move or a failure", ["network", "port-a", "port-b"],
             option("net-25", "Two ports of 25 Gb/s", "Listed for this machine.", "Enough while machines stay where they are."),
             option("net-100", "Two ports of 100 Gb/s", "Listed for this machine.", "For clusters that move machines often, or write a great deal.")),
    category("store", "Where the data lives", "Drives in the servers or a box beside them.", "The idea of this twin needs drives in the servers", ["shelf-a"],
             option("inside", "On the servers' own drives", "What this twin shows.", "Reads stay inside the server once the data has settled."),
             option("outside", "On a separate storage array", "Nutanix software can also work with some of these.", "Then no server is home to any data, and a move costs nothing.")),
]
