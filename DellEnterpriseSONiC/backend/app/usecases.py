"""Two buyers, one with 200 switches and one with two. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hosting-firm", "A hosting firm with 200 switches", "A hosting firm runs 200 switches. A fault is found in the part that answers the monitoring systems.",
         ["In a block of software this would mean 200 restarts of whole switches, each one announced to customers and done at night. Here the part called snmp is replaced on one switch after another, on a Tuesday at noon. The packets don't notice, because the table in the chip stays as it is.",
          "The firm should still try it on one switch first, and it should know its three exceptions. A fault in swss, syncd or the database means a stop, and for that the servers need a second switch. The firm should also ask Dell in writing which parts may be restarted under traffic, because the pages "
          "read for this twin don't say."],
         [item("repair", "one-part", 200, "Snmp, one switch after another."), item("neighbours", "wait", 200, "For the day when it is the part for routes."), item("restart", "warm", 200, "For new versions of the whole."),
          item("edition", "dell-edition", 200, "Somebody has to answer for it."), item("bundle", "cloud", 200, "Run by programs."), item("second-way", "two-switches", 1, "For the three exceptions.")],
         [("Parts away on each switch", "1 of 10"), ("Traffic stopped", "none"), ("Announced to customers", "nothing")]),
    case("shop", "A shop with two switches", "A furniture shop has two switches, a hall that is empty at night, and one person who looks after everything.",
         ["This person restarts a switch perhaps twice a year, at eleven in the evening. Whether the traffic stops for 30 seconds or for five minutes is of no interest to anybody then. A restart of the whole switch is one command and is easy to explain.",
          "The separate parts bring this shop little, and they ask for somebody who knows Linux and ten names. A simpler switch with one block of software would serve it as well. If the shop has SONiC anyway, the useful thing to know is that the part for fans and heat can be restarted at any hour."],
         [item("repair", "whole-switch", 2, "Late in the evening."), item("restart", "cold", 2, "Nobody is there."), item("neighbours", "no-wait", 2, "There are hardly any."), item("bundle", "edge", 2, "Small switches."),
          item("second-way", "single", 1, "A stop at night costs nothing.")],
         [("Restarts in a year", "about 2"), ("Traffic stopped", "some minutes, at night"), ("Better buy", "a simpler switch")]),
]
