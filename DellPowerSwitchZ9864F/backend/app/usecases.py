"""Two buyers who land on either side of the limit. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("gpu-cluster", "256 network cards at 200G", "A university wires a cluster whose servers each have fast network cards.",
         ["Every card wants 200 Gb/s and there are 256 of them. Cut all 64 cages in four and it comes out exactly: 256 ports, every cage lit, and 64 ports to spare on "
          "the counter.",
          "All the cages are taken, so the cluster is finished at 256. The next card needs a second switch and links between the two."],
         [item("speeds", "four-200", 64, "256 cards, four to a cage."), item("cables", "copper", 64, "The servers stand in the same rows."),
          item("software", "sonic", 1, "The usual choice."), item("airflow", "io-to-psu", 1, "Cool air at the cages."),
          item("power", "high-line", 2, "Either feed can fail."), item("role", "leaf", 1, "Straight to the servers.")],
         [("Ports used", "256 of 320"), ("Dark cages", "none")]),
    case("older-hall", "A hall of servers at 100G", "A hosting firm has 320 servers with 100G cards and wants them on one switch.",
         ["The arithmetic fits: 320 servers, 320 ports. It also leaves 24 cages empty for good and no port for a cable to anywhere else, so those servers could only "
          "talk to each other.",
          "With 36 cages cut in eight and 28 left whole, 288 servers get in and every cage is used, if the switches above speak 800G. Before paying for 800G cages to "
          "run at 100G, this buyer should price a switch with 400G cages."],
         [item("speeds", "eight-100", 36, "288 servers."), item("speeds", "whole-800", 28, "Links up, one port each."), item("cables", "copper", 36, "Short runs."),
          item("software", "sonic", 1, "Check that eight-way splits are on today's list."), item("airflow", "io-to-psu", 1, "For the 28 optics."),
          item("power", "high-line", 2, "Either feed can fail."), item("role", "leaf", 1, "This is where the limit bites.")],
         [("Ports used", "316 of 320"), ("Servers that fit", "288"), ("Dark cages", "none")]),
]
