"""Two companies on either side of the idea. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("leaving-fibre-channel", "Sixty servers leave their storage network", "An insurer gives up its separate storage network and moves the disks to ordinary Ethernet.",
         ["In the old network the switches kept the register, and nobody thought about it. On Ethernet it is gone. Eight systems on sixty servers would be 480 entries, and "
          "each new system would bring sixty more.",
          "With the register nobody types an address on a server. The bill is a licence for 68 names in each network, where the base one covers 48, and two virtual machines.",
          "One habit has to change. In the old network the switch could refuse a server. Here the register only leaves names out, so the insurer checks the guest list on "
          "each storage system as carefully as the groups."],
         [item("joining", "ask-register", 2, "One for each network."), item("groups", "many-groups", 2, "Databases and the rest."), item("networks", "two-networks", 2, "As before the move."),
          item("running", "restart-elsewhere", 2, "Servers start at any hour."), item("licence", "grow", 2, "68 names in each network."), item("storage", "powerstore", 8, "They sign in by themselves.")],
         [("Entries typed", "none on the servers"), ("Names in each network", "68"), ("The lock", "on the storage systems")]),
    case("four-servers", "Four servers and one storage system", "A maker of windows has four servers and one storage system, and expects to keep it that way.",
         ["Four servers and one system make four entries, or sixteen if every server uses four separate connections. That is a few minutes of typing.",
          "The register would add a licence, a virtual machine and one more thing that has to be running when a server starts. This company should type its lines, write them "
          "down, and look again when it buys its tenth server or its third storage system."],
         [item("joining", "type-it", 1, "Sixteen lines at most."), item("groups", "one-group", 1, "Every server may use the one system."), item("networks", "two-networks", 1, "Two small switches are enough.")],
         [("Entries typed", "4 to 16"), ("Better choice", "no register")]),
]
